"""Run paired folds in separate CPU containers with the P1 volume as input."""
from pathlib import Path
import modal
from exp.p1.modal_run import image,VOL,M,JOBS

app=modal.App("memory-room-t3-seams")


@app.function(image=image,volumes={M:VOL},cpu=8,memory=32768,timeout=3600)
def score(tag):
    import os,sys
    sys.path.insert(0,"/root/ai")
    from exp.p1 import experiment as E
    orig=E.WORK
    out=Path("/tmp/t3")/tag
    E.WORK=out/"work"
    E.WORK.mkdir(parents=True,exist_ok=True)
    E.EXP=out
    E.PICS=out/"pictures"
    job="scores-"+tag
    other=JOBS["v2c-dng-r4"]["other"] if tag=="dec" else None
    source=orig/("cache-scores-1210a-v2c-dng-r4.pkl" if other else "cache.pkl")
    if source.exists():
        (E.WORK/(f"cache-{job}.pkl" if other else "cache.pkl")).symlink_to(source)
    E.run(5,True,("j","seam"),job,other)
    return {p.name:p.read_bytes() for p in [out/(job+".json"),*E.PICS.glob("flat-ceiling-*.jpg")]}


@app.local_entrypoint()
def run():
    for tag,result in zip(("nov","dec"),list(score.map(("nov","dec"))),strict=True):
        dest=Path.home()/"MemoryRoom/experiments/T3"/tag
        dest.mkdir(exist_ok=True)
        for name,blob in result.items():
            (dest/name).write_bytes(blob)
