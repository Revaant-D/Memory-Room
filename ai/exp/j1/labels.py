"""Judge the fixed patch pairs twice, each in a fresh multimodal conversation."""

import io
import json
from itertools import batched
from pathlib import Path

LABELS = (
    "missing object",
    "wrong position",
    "smeared paint",
    "wrong colour",
    "lighting change",
    "fine",
)


def inputs(root):
    pairs = []
    for photo in sorted((root / "views").iterdir()):
        for rank in range(1, 11):
            pairs.append(
                (
                    photo.name,
                    rank,
                    *[
                        (photo / f"{rank:02d}-{name}.png").read_bytes()
                        for name in ("real", "render")
                    ],
                )
            )
    return pairs


def judge(pairs, local, batch_size=1, model_id=None, revision=None):
    import torch
    from transformers import (
        AutoModelForImageTextToText,
        AutoProcessor,
        BitsAndBytesConfig,
    )

    model_id = model_id or (
        "Qwen/Qwen3-VL-4B-Instruct" if local else "google/gemma-4-E4B-it"
    )
    processor = AutoProcessor.from_pretrained(model_id, revision=revision)
    options = {
        "device_map": {"": 0},
        "dtype": torch.float16 if local else torch.bfloat16,
    }
    if local:
        options["quantization_config"] = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=torch.float16,
        )
    model = AutoModelForImageTextToText.from_pretrained(
        model_id, revision=revision, **options
    ).eval()
    processor.tokenizer.padding_side = "left"
    for group in batched(dialogues(pairs), batch_size):
        keys, conversations = zip(*group)
        batch = processor.apply_chat_template(
            list(conversations),
            add_generation_prompt=True,
            enable_thinking=False,
            tokenize=True,
            padding=True,
            return_tensors="pt",
            return_dict=True,
        ).to(model.device)
        with torch.inference_mode():
            generated = model.generate(**batch, do_sample=False, max_new_tokens=64)
        answers = processor.batch_decode(
            generated[:, batch.input_ids.shape[1] :], skip_special_tokens=True
        )
        for (photo, rank, swap), answer in zip(keys, answers):
            yield {"photo": photo, "rank": rank, "swap": swap, "answer": answer}


def dialogues(pairs):
    from PIL import Image

    for photo, rank, real, render in pairs:
        for swap in (False, True):
            images = [
                Image.open(io.BytesIO(b)).convert("RGB")
                for b in ((render, real) if swap else (real, render))
            ]
            panel = Image.new("RGB", (336, 224))
            for i, image in enumerate(images):
                panel.paste(image.resize((168, 224)), (168 * i, 0))
            layout = (
                "Left is the render, right is the real photo."
                if swap
                else "Left is the real photo, right is the render."
            )
            prompt = (
                layout
                + " Classify the main error in the render. Choose exactly one of "
                + ", ".join(LABELS)
                + '. Return only JSON {"label":"...","subject":"short name of visible object or surface"}.'
            )
            content = [
                {"type": "image", "image": panel},
                {"type": "text", "text": prompt},
            ]
            yield (photo, rank, swap), [{"role": "user", "content": content}]


if __name__ == "__main__":
    import sys

    root = Path(sys.argv[1])
    path = root / "qwen.jsonl"
    previous = (
        [json.loads(line) for line in path.read_text(encoding="utf8").splitlines()]
        if path.exists()
        else []
    )
    completed = {(r["photo"], r["rank"], r["swap"]) for r in previous}
    pending = [
        p
        for p in inputs(root)
        if not all((p[0], p[1], swap) in completed for swap in (False, True))
    ]
    with path.open("a", encoding="utf8") as output:
        for row in judge(pending, True, int(sys.argv[2]) if len(sys.argv) > 2 else 1):
            if (row["photo"], row["rank"], row["swap"]) in completed:
                continue
            output.write(json.dumps(row) + "\n")
            output.flush()
