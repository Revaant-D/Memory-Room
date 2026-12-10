"""Measure single-photo furniture inference in the shared laptop environment."""

import argparse
import json
from pathlib import Path
from time import perf_counter

import torch
from PIL import Image
from transformers import AutoModelForImageTextToText, AutoProcessor, BitsAndBytesConfig


def run(photo, model_id):
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is unavailable")
    started = perf_counter()
    processor = AutoProcessor.from_pretrained(model_id)
    model = AutoModelForImageTextToText.from_pretrained(
        model_id,
        device_map={"": 0},
        dtype=torch.float16,
        quantization_config=BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.float16,
            bnb_4bit_use_double_quant=True,
        ),
    ).eval()
    torch.cuda.synchronize()
    loaded = perf_counter()
    with Image.open(photo) as source:
        image = source.convert("RGB")
    image.thumbnail((896, 896))
    messages = [
        {
            "role": "user",
            "content": [
                {"type": "image", "image": image},
                {
                    "type": "text",
                    "text": "List the large furniture in this photo as JSON.",
                },
            ],
        }
    ]
    inputs = processor.apply_chat_template(
        messages,
        add_generation_prompt=True,
        tokenize=True,
        return_dict=True,
        return_tensors="pt",
    ).to(model.device)
    with torch.inference_mode():
        output = model.generate(**inputs, do_sample=False, max_new_tokens=160)
    torch.cuda.synchronize()
    answer = processor.decode(
        output[0, inputs.input_ids.shape[1] :], skip_special_tokens=True
    )
    return {
        "photo": photo.name,
        "model": model_id,
        "cuda_available": True,
        "gpu": torch.cuda.get_device_name(),
        "cuda": torch.version.cuda,
        "load_seconds": loaded - started,
        "answer_seconds": perf_counter() - loaded,
        "peak_allocated_mib": torch.cuda.max_memory_allocated() / 2**20,
        "peak_reserved_mib": torch.cuda.max_memory_reserved() / 2**20,
        "answer": answer,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("photo", type=Path)
    parser.add_argument("--model", default="Qwen/Qwen3-VL-4B-Instruct")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = json.dumps(run(args.photo, args.model), indent=2)
    args.out.write_text(result, encoding="utf8")
    print(result)
