"""Export build cameras and localize withheld images against frozen sparse points."""
import json
import shutil
from pathlib import Path

from exp.S2.rebuild import RUN
from exp.S2.split import split
from roompack import closeup_clean as clean
from roompack.closeup_geom import colmap_c2w, similarity_from_photos

app = clean.app


def camera_table(folder):
    table = {}
    for line in (folder / "cameras.txt").read_text().splitlines():
        if line and not line.startswith("#"):
            cid, model, w, h, *params = line.split()
            table[cid] = dict(model=model, width=int(w), height=int(h), params=list(map(float, params)))
    matrices = colmap_c2w(folder / "images.txt")
    views = {}
    for line in (folder / "images.txt").read_text().splitlines():
        fields = line.split()
        if len(fields) == 10 and fields[-1] in matrices:
            views[fields[-1]] = dict(camera=table[fields[-2]], c2w=matrices[fields[-1]].tolist())
    return views


@app.function(image=clean.image.add_local_python_source("exp.S2"), cpu=16,
              memory=16384, volumes={"/work": clean.work}, timeout=3600)
def export(run: str, localize: bool, retry_names=()):
    clean.work.reload()
    base = clean.ROOT / run
    model = max((p for p in base.glob("txt-*") if p.is_dir()),
                key=lambda p: len(colmap_c2w(p / "images.txt")))
    transform, report = similarity_from_photos(base, model.name.removeprefix("txt-"))
    if transform is None:
        raise ValueError(report)
    result = dict(package_from_sparse=transform.tolist(), training=camera_table(model), report=report)
    if not localize:
        return result
    # Only this disposable database and the separate output model receive evaluation images.
    temp = Path("/tmp/desk-localization")
    temp.mkdir(exist_ok=False)
    db = temp / "db.db"
    shutil.copyfile(base / "db.db", db)
    source = clean.ROOT / "desk-4k-1/images"
    train, held = split(source)
    names = [p.relative_to(source).as_posix() for p in held]
    if retry_names:
        if not set(retry_names) <= set(names):
            raise ValueError("Unexpected evaluation filename")
        names = list(retry_names)
    (temp / "query.txt").write_text("\n".join(names))
    build = [p.relative_to(source).as_posix() for p in train]
    pairs = []
    for name in names:
        if name.startswith("photos/") or retry_names:
            matches = build
        else:
            idx = int(Path(name).stem[1:])
            matches = [n for n in build if n.startswith("photos/") or abs(int(Path(n).stem[1:]) - idx) <= 16]
        pairs.extend(f"{name} {match}" for match in matches)
    (temp / "pairs.txt").write_text("\n".join(pairs))
    clean.sh(["colmap","feature_extractor","--database_path",str(db),"--image_path",str(source),
              "--image_list_path",str(temp/"query.txt"),"--ImageReader.camera_model","OPENCV",
              "--ImageReader.single_camera_per_folder","1","--FeatureExtraction.use_gpu","0",
              "--FeatureExtraction.max_image_size","3200","--SiftExtraction.max_num_features","16384"])
    clean.sh(["colmap","matches_importer","--database_path",str(db),"--match_list_path",str(temp/"pairs.txt"),
              "--match_type","pairs","--FeatureMatching.use_gpu","0"])
    raw = temp / "registered"
    raw.mkdir()
    clean.sh(["colmap","image_registrator","--database_path",str(db),"--input_path",
              str(base/"sparse"/model.name.removeprefix("txt-")),"--output_path",str(raw)])
    clean.sh(["colmap","model_converter","--input_path",str(raw),"--output_path",str(raw),"--output_type","TXT"])
    views = camera_table(raw)
    result["held"] = {k: views[k] for k in names if k in views}
    result["unplaced"] = sorted(set(names) - views.keys())
    return result


@app.local_entrypoint()
def get(current: bool = False, retry: bool = False):
    run = "desk-clean-3" if current else RUN
    dest = Path.home() / "MemoryRoom/experiments/S2" / (run + "-cameras.json")
    if retry:
        original = json.loads(dest.read_text())
        if not original["unplaced"]:
            return
        extra = export.remote(run, True, original["unplaced"])
        # The frozen training model defines both sets of camera coordinates.
        original["held"].update(extra["held"])
        original["first_pass_unplaced"] = original["unplaced"]
        original["unplaced"] = extra["unplaced"]
        result = original
    else:
        result = export.remote(run, not current)
    dest.write_text(json.dumps(result))
    print(dest, len(result["training"]), result.get("unplaced", []))
