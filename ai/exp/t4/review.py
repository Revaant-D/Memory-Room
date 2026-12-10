"""Join all four independent replies and draw reproducible blind review sheets."""

import csv
import json
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw

from exp.j1.labels import inputs

# The J1 consensus script also runs directly as a file in the original workflow.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "j1"))
from consensus import parse


def read_rows(path):
    labels = {}
    for line in path.read_text(encoding="utf8").splitlines():
        row = json.loads(line)
        key = (row["photo"], row["rank"], row["swap"])
        if key in labels:
            raise ValueError(f"Duplicate result in {path.name}: {key}")
        labels[key] = parse(row["answer"])[0]
    return labels


def sheets(root, source, keys, prefix):
    keys = sorted(keys)
    selected = (
        random.Random(42).sample(keys, min(30, len(keys)))
        if prefix == "blind"
        else keys[:30]
    )
    for start in range(0, len(selected), 6):
        panel = Image.new("RGB", (3 * 340, 2 * 208), "white")
        pen = ImageDraw.Draw(panel)
        for i, (photo, rank) in enumerate(selected[start : start + 6]):
            x = i % 3 * 340
            y = i // 3 * 208
            pen.text(
                (x + 2, y + 2),
                f"{start + i + 1}   {photo} / {rank}   photo | render",
                fill="black",
            )
            for j, kind in enumerate(("real", "render")):
                crop = Image.open(
                    source / "views" / photo / f"{rank:02d}-{kind}.png"
                ).convert("RGB")
                crop.thumbnail((165, 182))
                panel.paste(crop, (x + 168 * j, y + 20))
        panel.save(root / f"{prefix}-{start // 6 + 1}.jpg", quality=95)
    return selected


def main():
    root = Path.home() / "MemoryRoom/experiments/T4"
    source = root.parent / "J1/p1-folds"
    root.mkdir(exist_ok=True)
    keys = [(photo, rank) for photo, rank, _, _ in inputs(source)]
    sets = {"blind": keys}
    if (root / "32b.jsonl").exists():
        models = {
            n: read_rows(path)
            for n, path in {
                "32b": root / "32b.jsonl",
                "8b": root / "8b.jsonl",
                "gemma": source / "gemma.jsonl",
                "4b": source / "qwen.jsonl",
            }.items()
            if path.exists()
        }
        expected = {(p, r, s) for p, r in keys for s in (False, True)}
        if any(set(values) != expected for values in models.values()):
            raise ValueError("Model reply keys differ from the frozen input pairs")
        rows = []
        for p, r in sorted(keys):
            row = {"photo": p, "rank": r}
            for n, values in models.items():
                for s in (False, True):
                    row[n + ("-swapped" if s else "-normal")] = values[p, r, s]
            for a, b in (("32b", "gemma"), ("32b", "8b"), ("4b", "gemma")):
                if b not in models:
                    continue
                values = [models[n][p, r, s] for n in (a, b) for s in (False, True)]
                row[a + "-" + b] = (
                    values[0] if values[0] and len(set(values)) == 1 else ""
                )
            rows.append(row)
        with (root / "labels.csv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        for pairing in ("32b-gemma", "32b-8b"):
            if pairing in rows[0]:
                sets[pairing] = [(r["photo"], r["rank"]) for r in rows if r[pairing]]
    for name, items in sets.items():
        selected = sheets(root, source, items, name)
        (root / (name + "-keys.json")).write_text(json.dumps(selected))
        print(name, len(items), len(selected))


if __name__ == "__main__":
    main()
