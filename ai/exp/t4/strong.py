"""Repeat the frozen patch-pair judge on larger model checkpoints."""

import json
import tempfile
import zipfile
from pathlib import Path

import modal

from exp.j1.cloud import image
from exp.j1.labels import inputs

app = modal.App("room-december-strong-judge")
volume = modal.Volume.from_name("room-december-judge-data", create_if_missing=True)
cache = modal.Volume.from_name("room-outline-model-cache")
revisions = {
    "32b": "0cfaf48183f594c314753d30a4c4974bc75f3ccb",
    "8b": "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b",
}


@app.function(
    image=image,
    gpu="A100-80GB",
    cpu=8,
    memory=98_304,
    timeout=1800,
    volumes={"/data": volume, "/root/.cache/huggingface": cache},
)
def evaluate(size, batch_size):
    from labels import inputs, judge

    data = Path("/data")
    checkpoint = data / (size + ".jsonl")
    previous = (
        [json.loads(l) for l in checkpoint.read_text().splitlines()]
        if checkpoint.exists()
        else []
    )
    completed = {(r["photo"], r["rank"], r["swap"]) for r in previous}
    with tempfile.TemporaryDirectory() as tmp:
        with zipfile.ZipFile(data / "pairs.zip") as archive:
            archive.extractall(tmp)
        pairs = [
            p
            for p in inputs(Path(tmp))
            if any((p[0], p[1], s) not in completed for s in (False, True))
        ]
        model = "Qwen/Qwen3-VL-" + size.upper() + "-Instruct"
        for row in judge(pairs, False, batch_size, model, revisions[size]):
            key = (row["photo"], row["rank"], row["swap"])
            if key in completed:
                continue
            with checkpoint.open("a") as file:
                file.write(json.dumps(row) + "\n")
            completed.add(key)
            if len(completed) % 96 == 0:
                volume.commit()
                print(size, len(completed), flush=True)
    volume.commit()
    if len(completed) != 1400:
        raise ValueError(f"Expected 1400 independent replies, got {len(completed)}")
    return len(completed)


@app.local_entrypoint()
def launch(size: str, batch_size: int = 12):
    if size not in revisions:
        raise ValueError(size)
    root = Path.home() / "MemoryRoom/experiments"
    out = root / "T4"
    out.mkdir(exist_ok=True)
    source = root / "J1/p1-folds"
    archive = out / "pairs.zip"
    with zipfile.ZipFile(archive, "w") as dest:
        pairs = inputs(source)
        if len(pairs) != 700:
            raise ValueError("Incomplete J1 panel set")
        for photo, rank, a, b in pairs:
            for role, data in (("real", a), ("render", b)):
                dest.writestr(f"views/{photo}/{rank:02d}-{role}.png", data)
    with volume.batch_upload(force=True) as upload:
        upload.put_file(archive, "/pairs.zip")
    call = evaluate.spawn(size, batch_size)
    (out / (size + "-call.txt")).write_text(call.object_id)
    print(call.get(), flush=True)
    with (out / (size + ".jsonl")).open("wb") as file:
        volume.read_file_into_fileobj("/" + size + ".jsonl", file)
