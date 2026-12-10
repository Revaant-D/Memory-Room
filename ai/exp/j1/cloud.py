import json
from pathlib import Path

import modal

app = modal.App("room-patch-judge")
image = (
    modal.Image.debian_slim(python_version="3.12")
    .pip_install("torch", "torchvision", "transformers==5.27.0", "accelerate", "pillow")
    .env({"DISABLE_KERNEL_MAPPING": "1"})
    .add_local_file(Path(__file__).with_name("labels.py"), "/root/labels.py")
)


@app.function(
    image=image,
    gpu="L4",
    timeout=3600,
    volumes={
        "/root/.cache/huggingface": modal.Volume.from_name("room-outline-model-cache")
    },
)
def remote(pairs):
    from labels import judge

    return list(judge(pairs, False))


@app.local_entrypoint()
def main(dataset: str = ""):
    import sys

    sys.path.insert(0, str(Path(__file__).parent))
    from labels import inputs

    root = Path.home() / "MemoryRoom/experiments/J1" / dataset
    pairs = inputs(root)
    rows = []
    for start in range(0, len(pairs), 100):
        rows.extend(remote.remote(pairs[start : start + 100]))
    (root / "gemma.jsonl").write_text(
        "".join(json.dumps(row) + "\n" for row in rows), encoding="utf8"
    )
