"""Recover licensed catalog metadata from the published Objaverse snapshot."""
import concurrent.futures
import gzip
import json
from collections import defaultdict
from exp.O1.library import ROOT,fetch


def main():
    folder = ROOT/"library"
    paths = json.load(gzip.open(folder/"paths.json.gz"))
    shards = defaultdict(set)
    for path in ROOT.glob("*/library-candidates.json"):
        if (path.parent/"asset.json").exists():
            continue
        for uid in json.loads(path.read_text())["access"]:
            if not (folder/f"{uid}.json").exists():
                shards[paths[uid].split("/")[1]].add(uid)

    def cache(item):
        shard,uids = item
        url = f"https://huggingface.co/datasets/allenai/objaverse/resolve/main/metadata/{shard}.json.gz"
        records = json.loads(gzip.decompress(fetch(url)))
        for uid in uids:
            row = records[uid]
            license = row["license"]
            if isinstance(license,str):
                license = dict(slug=license,source=url)
            user = row["user"]
            creator = user.get("displayName",user.get("username")) if isinstance(user,dict) else user
            record = dict(uid=uid,title=row["name"],creator=creator,source=row["viewerUrl"],
                          license=license,metadata_source=url,thumbnails=row["thumbnails"]["images"])
            (folder/f"{uid}.json").write_text(json.dumps(record))
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(cache,shards.items()))


if __name__=="__main__":
    main()
