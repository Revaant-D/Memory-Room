"""Run independent greedy outline requests with a shared, read-only model."""

import io
import time


def answers(model_id, prompt, image_bytes=None, quantized=False):
    import torch
    from PIL import Image
    from transformers import (
        AutoModelForCausalLM,
        AutoModelForImageTextToText,
        AutoProcessor,
        AutoTokenizer,
        BitsAndBytesConfig,
    )

    options = {"device_map": {"": 0}, "dtype": torch.float16}
    if quantized:
        options["quantization_config"] = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=torch.float16,
        )
    if image_bytes:
        processor = AutoProcessor.from_pretrained(model_id)
        model = AutoModelForImageTextToText.from_pretrained(model_id, **options).eval()
        photo = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        content = [{"type": "image", "image": photo}, {"type": "text", "text": prompt}]
    else:
        processor = AutoTokenizer.from_pretrained(model_id)
        model = AutoModelForCausalLM.from_pretrained(model_id, **options).eval()
        content = prompt
    outputs = []
    for _ in range(3):
        started = time.perf_counter()
        inputs = processor.apply_chat_template(
            [{"role": "user", "content": content}],
            add_generation_prompt=True,
            enable_thinking=False,
            return_tensors="pt",
            return_dict=True,
            tokenize=True,
        ).to(model.device)
        with torch.inference_mode():
            generated = model.generate(**inputs, do_sample=False, max_new_tokens=384)
        answer = processor.decode(
            generated[0, inputs.input_ids.shape[1] :], skip_special_tokens=True
        )
        outputs.append({"answer": answer, "seconds": time.perf_counter() - started})
    return outputs


if __name__ == "__main__":
    import json
    import sys
    from pathlib import Path

    folder = Path(sys.argv[1])
    runs = answers(
        "Qwen/Qwen3-VL-4B-Instruct",
        (folder / "prompt.txt").read_text(),
        (folder / "candidates.jpg").read_bytes(),
        True,
    )
    (folder / "4b.json").write_text(json.dumps(runs, indent=2))
