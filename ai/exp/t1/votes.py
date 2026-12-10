"""Collect independent per-view, per-seed furniture votes."""
import io
import json
import time
from pathlib import Path

import modal
from PIL import Image
from exp.S1.cloud import image
from exp.S1.describe import load_model

app=modal.App("memory-room-t1-votes")
QUESTION = ('Identify the object filling the yellow rectangle. Classify that object only. '
            'A desk, bed, dresser, chair, shelf or freestanding wardrobe is furniture. '
            'A built-in closet is part of the room. For a freestanding wardrobe use dresser. '
            'Return only strict JSON with kind (bed, desk, dresser, chair, shelf, clothes, bag, box, other), '
            'is_furniture (boolean), on_legs (boolean), confidence (number 0 to 1).')


@app.cls(image=image,gpu="L40S",timeout=1800,max_containers=2)
class Judge:
    @modal.enter()
    def setup(self):
        self.net,self.proc=load_model("Qwen/Qwen3-VL-8B-Instruct",False)
        self.proc.tokenizer.padding_side="left"

    @modal.method()
    def vote(self,batch):
        import torch
        from transformers import set_seed
        msgs=[]
        for name,im in batch:
            msgs.append([dict(role="user",content=[dict(type="image",image=Image.open(io.BytesIO(im)).convert("RGB")),dict(type="text",text=QUESTION)])])
        x=self.proc.apply_chat_template(msgs,tokenize=True,add_generation_prompt=True,
                                        padding=True,return_dict=True,return_tensors="pt").to(self.net.device)
        out={n:[] for n,_ in batch}
        for seed in (42,43,44):
            set_seed(seed)
            with torch.inference_mode():
                ids=self.net.generate(**x,max_new_tokens=100,do_sample=True,temperature=.35,top_p=.9)
            texts=self.proc.batch_decode(ids[:,x.input_ids.shape[1]:],skip_special_tokens=True)
            for (n,_),s in zip(batch,texts):
                out[n].append(s)
        return out


@app.local_entrypoint()
def run(tag:str):
    root=Path.home()/"MemoryRoom/experiments/T1"/tag
    rows=json.loads((root/"candidates.json").read_text())
    files=[root/n for r in rows if len(r.get("crops",[]))>=3 for n in r["crops"]]
    t=time.monotonic()
    dest=root/"votes"
    dest.mkdir(exist_ok=True)
    files=[f for f in files if not (dest/(f.stem+".json")).exists()]
    tasks=[[(f.stem,f.read_bytes()) for f in files[i:i+6]] for i in range(0,len(files),6)]
    for result in Judge().vote.map(tasks,order_outputs=False):
        for name,raw in result.items():
            (dest/(name+".json")).write_text(json.dumps(raw))
    print(tag,len(files),time.monotonic()-t)
