"""Two L4 experiments using only the prepared W2 inputs."""

import json
from pathlib import Path

import modal

app = modal.App("room-outline-comparison")
image = (
    modal.Image.debian_slim(python_version="3.12")
    .pip_install(
        "torch==2.8.0",
        "torchvision==0.23.0",
        "transformers==4.57.3",
        "accelerate",
        "pillow",
    )
    .add_local_file(Path(__file__).with_name("inference.py"), "/root/inference.py")
)
cache = modal.Volume.from_name("room-outline-model-cache", create_if_missing=True)


@app.function(
    image=image, gpu="L4", volumes={"/root/.cache/huggingface": cache}, timeout=2700
)
def compare(model_id, prompt, photo):
    from inference import answers

    return answers(model_id, prompt, photo)


@app.local_entrypoint()
def main(arm: str):
    folder = Path.home() / "MemoryRoom/experiments/W2"
    prompt = (folder / "prompt.txt").read_text()
    if arm == "vision":
        model, photo = (
            "Qwen/Qwen3-VL-8B-Instruct",
            (folder / "candidates.jpg").read_bytes(),
        )
    elif arm == "text":
        model, photo = "Qwen/Qwen3-8B", None
        prompt += "\n" + (folder / "candidates.json").read_text()
    else:
        raise ValueError(arm)
    result = compare.remote(model, prompt, photo)
    (folder / f"{arm}.json").write_text(json.dumps(result, indent=2))
