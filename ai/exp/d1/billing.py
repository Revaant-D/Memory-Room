"""Record posted new-workspace spending and identify individual experiment runs."""

import csv
import json
import re
import sys
from collections import defaultdict
from pathlib import Path


def summarize(root, snapshot):
    data = snapshot.read_text(encoding="utf8", errors="replace")
    rows = json.loads(data[data.index("\n[") + 1 :])
    totals = defaultdict(float)
    for row in rows:
        totals[row["object_id"]] += float(row["cost"])
    by_app = {}
    for path in root.glob("*.log"):
        log = path.read_text(encoding="utf8", errors="replace")
        for app in re.findall(
            r"https://modal.com/apps/[^/]+/[^/]+/(ap-[a-zA-Z0-9]+)", log
        ):
            by_app[app] = path.name
    with (root / "billing.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["run", "app", "billed_usd"])
        for app, name in sorted(by_app.items(), key=lambda row: row[1]):
            writer.writerow([name, app, totals.get(app, "pending")])
    print(
        f"Workspace USD {sum(totals.values()):.6f}; posted experiment USD {sum(totals.get(a, 0) for a in by_app):.6f}"
    )


if __name__ == "__main__":
    snapshot = Path(sys.argv[1])
    summarize(snapshot.parent, snapshot)
