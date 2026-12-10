"""Build the blinded preference sheet separately from its decoding key."""
import csv
import html
import json
import random
from PIL import Image,ImageDraw,ImageFont
from exp.V1.align import OUT


def build():
    targets={
        "bed":"Bed underside","dresser":"Dresser back","desk":"Desk hidden faces",
        "bed-floor":"Floor beneath bed","dresser-floor":"Floor beneath dresser",
        "bed-wall":"Wall behind bed","dresser-wall":"Wall behind dresser"}
    design={
        "bed":["ab","ce","de","bd"],"dresser":["ac","be","cd","ae"],"desk":["ad","bc","ce","de"],
        "bed-floor":["ac","bd"],"bed-wall":["ad","bc"],"dresser-floor":["ab","cd"],"dresser-wall":["ac","bd"]}
    rows=[(target,*pair) for target,pairs in design.items() for pair in pairs]
    rng=random.Random(42)
    rng.shuffle(rows)
    font=ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",19)
    pages=[]
    key=[]
    for i,(target,a,b) in enumerate(rows):
        if rng.getrandbits(1):
            a,b=b,a
        if i%4==0:
            page=Image.new("RGB",(900,4*334+75),"white")
            pages.append(page)
            draw=ImageDraw.Draw(page)
            draw.text((16,8),"Which treatment would you prefer to see in the room?",font=font,fill="black")
            draw.text((16,36),"For each pair choose left, right, or no preference.",font=font,fill="black")
        y=72+i%4*334
        draw.text((16,y),f"{i+1}. {targets[target]}",font=font,fill="black")
        for col,arm in enumerate((a,b)):
            img=Image.open(OUT/"renders"/f"{target}-{arm}.jpg")
            img.thumbnail((438,300))
            page.paste(img,(10+col*450,y+30))
        key.append(dict(pair=i+1,target=target,left=a,right=b))
    for i,page in enumerate(pages,1):
        page.save(OUT/f"blind-page-{i}.jpg",quality=92)
    pages[0].save(OUT/"blind-20-pairs.pdf",save_all=True,append_images=pages[1:],resolution=110)
    (OUT/"lead-key.json").write_text(json.dumps(key,indent=2))
    with (OUT/"response-template.csv").open("w",newline="") as f:
        writer=csv.writer(f);writer.writerow(["pair","left_right_or_no_preference"])
        writer.writerows([[i,""] for i in range(1,21)])
    names=list(targets)
    cards="".join(f'<section><h2>{html.escape(targets[n])}</h2><img data-name="{n}" src="renders/{n}-c.jpg" alt="{targets[n]}"></section>' for n in names)
    (OUT/"neutral-toggle.html").write_text(
        '<!doctype html><html lang="en"><meta charset="utf-8"><title>Neutral completion</title>'
        '<style>body{font:16px system-ui;margin:2rem;background:#faf9f6;color:#242321}main{display:grid;'
        'grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:16px}img{width:100%}h2{font-size:1rem}</style>'
        '<h1>Neutral completion</h1><label><input type="checkbox" id="toggle"> Show what was guessed</label>'
        '<main>'+cards+'</main><script>document.querySelector("#toggle").onchange=e=>{for(const im of document.images)'
        'im.src="renders/"+im.dataset.name+(e.target.checked?"-c-on.jpg":"-c.jpg")}</script></html>')


if __name__=="__main__":
    build()
