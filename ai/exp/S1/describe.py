"""Run independent furniture descriptions; model workers receive images only."""
import io
import json
import os
import time
from pathlib import Path

from PIL import Image

ROOT = Path.home() / "MemoryRoom/experiments/S1"
SEEDS = (42, 43, 44)
PARTS = ("top", "leg", "frame", "drawer", "mattress", "headboard", "seat", "back", "base")


def prompt(kind, n):
    return (
        f"Inspect these {n} numbered views of the same {kind}, in order. Describe the target furniture only. "
        "Return one strict JSON object, no markdown or explanation. "
        'Keys: "parts" maps every visible structural part type to its total count '
        '(integer or "unknown"); omit absent part types. Allowed part types: '+", ".join(PARTS)+
        '. "leg_cross_section" is square, round, mixed, none or unknown. '
        '"leg_profile" is straight, tapered, curved, mixed, none or unknown. '
        '"top_surface" is flat, curved, none or unknown. "top_outline" is rectangular, other, none or unknown. '
        'For a bed describe the mattress surface; for a chair describe the seat. '
        '"symmetry" is bilateral, asymmetric or unknown. "hidden" is a list with one array per view in image order. '
        'Each array names part types known to exist but completely hidden in that view, or [] if none. '
        'Use unknown when the photos do not establish a property. If different legs have distinct shapes, '
        'add "leg_groups" with a count, cross_section and profile per group.'
    )


def load_model(model_id, quant):
    import torch
    from transformers import AutoProcessor, BitsAndBytesConfig, Qwen3VLForConditionalGeneration
    opts = dict(device_map={"":"cuda:0"}, torch_dtype=torch.float16)
    if quant:
        opts["quantization_config"] = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                                                        bnb_4bit_use_double_quant=True,
                                                        bnb_4bit_compute_dtype=torch.float16)
    return (Qwen3VLForConditionalGeneration.from_pretrained(model_id, **opts).eval(),
            AutoProcessor.from_pretrained(model_id))


def answer(model, processor, pictures, question, seed):
    import torch
    from transformers import set_seed
    content = []
    for data in pictures:
        im = Image.open(io.BytesIO(data)).convert("RGB")
        im.thumbnail((448,448))
        content.append({"type":"image","image":im})
    content.append({"type":"text","text":question})
    inputs = processor.apply_chat_template([dict(role="user",content=content)], tokenize=True,
                    add_generation_prompt=True, return_dict=True, return_tensors="pt").to(model.device)
    set_seed(seed)
    t = time.monotonic()
    with torch.inference_mode():
        ids = model.generate(**inputs, do_sample=True, temperature=0.35, top_p=0.9, max_new_tokens=480)
    raw = processor.batch_decode(ids[:, inputs.input_ids.shape[1]:], skip_special_tokens=True)[0].strip()
    return dict(raw=raw, seconds=time.monotonic()-t, seed=seed)


def jobs(tag):
    manifest = json.loads((ROOT/"crops.json").read_text())
    dest = ROOT/"outputs"/tag
    dest.mkdir(parents=True, exist_ok=True)
    for group in sorted({k.rsplit("-",1)[0] for k in manifest}):
        keys = sorted(k for k in manifest if k.startswith(group+"-"))
        photos = [(ROOT/"crops"/(k+".jpg")).read_bytes() for k in keys]
        for seed in SEEDS:
            path = dest/f"{group}-{seed}.json"
            if not path.exists():
                yield path,photos,prompt(group.split("-")[1],len(keys)),seed


def save(path, result):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)
    print(path.name, flush=True)


if __name__ == "__main__":
    import msvcrt
    from datetime import datetime
    lock = ROOT.parent/"GPU.lock"
    owner = f"S S1 {datetime.now().isoformat(timespec='seconds')} pid={os.getpid()}"
    with lock.open("a+b") as f:
        f.seek(0)
        msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        try:
            f.seek(0)
            if f.read().strip():
                raise SystemExit("Shared GPU is occupied")
            f.write(owner.encode())
            f.flush()
        finally:
            f.seek(0)
            msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
    try:
        model,proc = load_model("Qwen/Qwen3-VL-4B-Instruct", True)
        for path,photos,question,seed in jobs("4b"):
            save(path,answer(model,proc,photos,question,seed))
    finally:
        if lock.read_text() == owner:
            lock.write_bytes(b"")
