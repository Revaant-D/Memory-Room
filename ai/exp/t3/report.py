"""Verify protocol equivalence and summarize the two ceiling comparisons."""
import json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

ROOT=Path.home()/"MemoryRoom/experiments/T3"


def main():
    rows=[]
    for tag,old in (("nov","scores-round4"),("dec","scores-1210a-v2c-dng-r4")):
        dest=ROOT/tag
        r=json.loads((dest/f"scores-{tag}.json").read_text())
        ref=json.loads((ROOT.parent/"P1"/f"{old}.json").read_text())["table"]["j"]["ceiling"]
        baseline=r["table"]["j"]["ceiling"]
        assert r["folds"]==5 and baseline["n_texels"]==ref["n_texels"]
        delta=max(abs(a-b) for a,b in zip(baseline["brightness_median_p90"],ref["brightness_median_p90"]))
        assert delta<.001,(tag,delta)
        pair=Image.new("RGB",(1200,600),"white")
        draw=ImageDraw.Draw(pair)
        font=ImageFont.truetype("arial.ttf",20)
        for i,arm in enumerate(("j","seam")):
            row=r["table"][arm]
            b,p=row["ceiling"]["brightness_median_p90"]
            rows.append(f'| {tag} | {arm} | {100*b:.2f}% | {100*p:.2f}% | {row["patchiness_ceiling"]:.5f} | {row["ceiling"]["n_texels"]:,} |')
            im=Image.open(dest/f"flat-ceiling-{arm}.jpg")
            im.thumbnail((595,545))
            pair.paste(im,(i*600+(600-im.width)//2,42))
            draw.text((i*600+12,10),f"{tag}  |  "+("P1 wide fade" if i==0 else "T3 single-photo regions"),font=font,fill="black")
        pair.save(dest/"comparison.jpg",quality=94)
    path=ROOT/"RESULTS.md"
    intro=path.read_text(encoding="utf-8-sig").split("## Measured results")[0]
    path.write_text(intro.rstrip()+"\n\n## Measured results\n\n| Capture | Painter | Median brightness error | P90 | Patchiness | Samples |\n|---|---|---:|---:|---:|---:|\n"+"\n".join(rows)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
