"""Join independent judgments and generate requests only from unanimous labels."""

import csv
import json
import re
import sys
from pathlib import Path

from labels import LABELS

TEMPLATES = {
    "missing object": "Take three overlapping photos of {subject}, including one wider view that shows where it belongs.",
    "wrong position": "Photograph {subject} from two sides with the adjoining wall or floor in both views.",
    "smeared paint": "Take a steady close photo of {subject} and a wider overlapping photo from the same side.",
    "wrong colour": "Retake {subject} with the room lighting unchanged and white balance locked.",
    "lighting change": "Take overlapping views of {subject} with the same lights and exposure settings.",
}


def parse(raw):
    match = re.fullmatch(
        r"\s*(?:```(?:json)?\s*)?(\{.*\})(?:\s*```)?\s*", raw, re.DOTALL
    )
    if match:
        try:
            reply = json.loads(match[1])
            if reply.get("label") in LABELS:
                return reply["label"], str(reply.get("subject", "")).strip()
        except (ValueError, AttributeError):
            pass
    return "", ""


def combine(root):
    by_model = {}
    for model in ("qwen", "gemma"):
        rows = [
            json.loads(line)
            for line in (root / f"{model}.jsonl")
            .read_text(encoding="utf8")
            .splitlines()
        ]
        by_model[model] = {
            (r["photo"], int(r["rank"]), r["swap"]): parse(r["answer"]) for r in rows
        }
    audit = {}
    if (root / "visual-audit.csv").is_file():
        with (root / "visual-audit.csv").open() as f:
            audit = {
                (r["photo"], int(r["rank"])): r["visual_primary_label"]
                for r in csv.DictReader(f)
            }
    table = []
    requests = []
    with (root / "patches.csv").open() as f:
        pairs = [
            (r["photo"], int(r["rank"]))
            for r in csv.DictReader(f)
            if int(r["rank"]) <= 10
        ]
    for photo, rank in sorted(pairs):
        truth = audit.get((photo, rank), "")
        row = {"photo": photo, "rank": rank, "visual": truth}
        answers = []
        for model in by_model:
            for swap in (False, True):
                label, subject = by_model[model][photo, rank, swap]
                row[f"{model}_{'swapped' if swap else 'normal'}"] = label
                answers.append((label, subject))
        label = answers[0][0]
        agreed = label if label and all(x[0] == label for x in answers) else ""
        row.update(agreed=agreed, correct=(truth == agreed) if agreed and truth else "")
        table.append(row)
        if agreed in TEMPLATES:
            subject = next((x[1] for x in answers if x[1]), "this area")
            requests.append(
                {
                    "photo": photo,
                    "rank": rank,
                    "category": agreed,
                    "request": TEMPLATES[agreed].format(subject=subject),
                }
            )
    for filename, rows, fields in [
        ("labels.csv", table, list(table[0])),
        ("requests.csv", requests, ["photo", "rank", "category", "request"]),
    ]:
        with (root / filename).open("w", newline="", encoding="utf8") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
    print(
        "pairs",
        len(table),
        "agreed",
        sum(bool(r["agreed"]) for r in table),
        "correct agreed",
        sum(r["correct"] is True for r in table),
        "requests",
        len(requests),
    )


if __name__ == "__main__":
    combine(Path(sys.argv[1]))
