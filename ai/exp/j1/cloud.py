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
def remote(pairs, batch_size):
    from labels import judge

    return list(judge(pairs, False, batch_size))


@app.local_entrypoint()
def main(dataset: str = "", batch_size: int = 1):
    import sys

    sys.path.insert(0, str(Path(__file__).parent))
    from labels import inputs

    root = Path.home() / "MemoryRoom/experiments/J1" / dataset
    pairs = inputs(root)
    checkpoint = root / "gemma.jsonl"
    rows = (
        [
            json.loads(line)
            for line in checkpoint.read_text(encoding="utf8").splitlines()
        ]
        if checkpoint.exists()
        else []
    )
    completed = {(r["photo"], r["rank"], r["swap"]) for r in rows}
    pairs = [
        p
        for p in pairs
        if not all((p[0], p[1], swap) in completed for swap in (False, True))
    ]
    for start in range(0, len(pairs), 100):
        rows.extend(remote.remote(pairs[start : start + 100], batch_size))
        tmp = checkpoint.with_suffix(".tmp")
        tmp.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf8")
        tmp.replace(checkpoint)
