"""Majority predictions from strict JSON, then comparison with sealed truth."""
from collections import Counter
import hashlib
import json

from exp.S1.describe import PARTS, ROOT, SEEDS

FIELDS = {
    "leg_cross_section":{"square","round","mixed","none","unknown"},
    "leg_profile":{"straight","tapered","curved","mixed","none","unknown"},
    "top_surface":{"flat","curved","none","unknown"},
    "top_outline":{"rectangular","other","none","unknown"},
    "symmetry":{"bilateral","asymmetric","unknown"},
}


def parse(raw, n):
    try:
        p = json.loads(raw)
        if not isinstance(p,dict) or any(p.get(k) not in v for k,v in FIELDS.items()):
            return None
        parts = p["parts"]
        if not isinstance(parts,dict) or not set(parts)<=set(PARTS):
            return None
        if any(v != "unknown" and (type(v) != int or v<0) for v in parts.values()):
            return None
        hidden = p["hidden"]
        if not isinstance(hidden,list) or len(hidden)!=n or any(
            not isinstance(row,list) or not set(row)<=set(PARTS) for row in hidden):
            return None
        return p
    except (KeyError,TypeError,ValueError):
        return None


def majority(values):
    common = Counter(values).most_common(1)
    return common[0][0] if common and common[0][1]>=2 else None


def predict(tag):
    groups = Counter(k.rsplit("-",1)[0] for k in json.loads((ROOT/"crops.json").read_text()))
    votes = {}
    for group,n in groups.items():
        parsed = []
        for seed in SEEDS:
            raw = json.loads((ROOT/"outputs"/tag/f"{group}-{seed}.json").read_text(encoding="utf-8"))
            obj = parse(raw["raw"],n)
            if obj is not None:
                parsed.append(obj)
        vote = {k:majority(p[k] for p in parsed) for k in FIELDS}
        vote["n_valid"] = len(parsed)
        vote["counts"] = {k:majority(p["parts"].get(k,0) for p in parsed) for k in PARTS}
        vote["present"] = {k:majority(p["parts"].get(k,0)!=0 for p in parsed) for k in PARTS}
        vote["hidden"] = [{k:majority(k in p["hidden"][i] for p in parsed) for k in PARTS} for i in range(n)]
        votes[group] = vote
    (ROOT/f"votes-{tag}.json").write_text(json.dumps(votes, indent=2))
    return votes


def score(tag):
    votes = predict(tag)
    truth_file = ROOT/"truth.json"
    assert hashlib.sha256(truth_file.read_bytes()).hexdigest() == (ROOT/"truth.sha256").read_text().strip().lower()
    truth = json.loads(truth_file.read_text(encoding="utf-8"))
    rows = []
    for group,entry in truth.items():
        p = votes[group]
        def add(attr, key, gold, pred):
            rows.append(dict(group=group, attribute=attr, item=key, truth=gold, prediction=pred,
                             correct=None if gold=="unknown" else pred==gold))
        for k in FIELDS:
            add(k,k,entry[k],p[k])
        for kind,n in entry["parts"].items():
            add("part_presence",kind,n!=0,p["present"][kind])
            add("part_count",kind,n,p["counts"][kind])
        for i,row in enumerate(entry["hidden_checks"]):
            for kind,b in row.items():
                add("hidden_in_view",f"{i+1}:{kind}",b,p["hidden"][i][kind])
    summary = {}
    for attr in sorted({r["attribute"] for r in rows}):
        outcomes = [r["correct"] for r in rows if r["attribute"]==attr]
        summary[attr] = dict(correct=outcomes.count(True),known=len(outcomes)-outcomes.count(None),
                             unknown=outcomes.count(None))
    (ROOT/f"scores-{tag}.json").write_text(json.dumps(dict(summary=summary,rows=rows),indent=2))
    return summary


if __name__=="__main__":
    import sys
    print(json.dumps(score(sys.argv[1]),indent=2))
