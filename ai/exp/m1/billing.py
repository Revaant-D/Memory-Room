"""Reconcile the two workspace reports against this experiment's launch IDs."""

import csv
import json
import re
from collections import defaultdict
from pathlib import Path


def extract(path, delimiter):
    text = path.read_text(encoding="utf8", errors="replace")
    return json.loads(text[text.index("\n" + delimiter) + 1 :])


def reconcile(root):
    apps = defaultdict(set)
    for log in root.rglob("*.log"):
        if "src" in log.relative_to(root).parts or log.stat().st_size > 8_000_000:
            continue
        text = log.read_bytes().decode("utf8", errors="replace")
        for identifier in re.findall(
            r"https://modal.com/apps/[^/\s]+/[^/\s]+/(ap-[a-zA-Z0-9]+)", text
        ):
            apps[identifier].add(log.relative_to(root).as_posix())
    rates = extract(root / "billing-rates.log", "{")
    report = []
    for workspace in ("new", "revaantd"):
        usage = defaultdict(lambda: defaultdict(float))
        for row in extract(root / f"billing-resources-{workspace}.log", "["):
            if row["object_id"] in apps:
                usage[row["object_id"]][row["resource"]] += float(row["cost"])
        for app, costs in usage.items():
            logs = sorted(apps[app])
            minutes = sum(
                costs[gpu] * 60 / float(rates["gpu_hour_cost_" + gpu.lower()])
                for gpu in ("L40S", "L4")
                if gpu in costs
            )
            report.append(
                dict(
                    workspace=workspace,
                    app=app,
                    usd=sum(costs.values()),
                    billed_gpu_minutes=minutes,
                    logs=" | ".join(logs),
                )
            )
    with (root / "billing-by-app.csv").open("w", newline="") as file:
        writer = csv.DictWriter(
            file, fieldnames=["workspace", "app", "usd", "billed_gpu_minutes", "logs"]
        )
        writer.writeheader()
        writer.writerows(report)
    missing = sorted(set(apps) - {row["app"] for row in report})
    (root / "billing-unreported.json").write_text(
        json.dumps({k: sorted(apps[k]) for k in missing}, indent=2)
    )
    return len(report), sum(row["usd"] for row in report), len(missing)


if __name__ == "__main__":
    print(reconcile(Path.home() / "MemoryRoom/experiments/M1"))
