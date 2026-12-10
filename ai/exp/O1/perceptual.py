"""Cache CPU LPIPS on completed held-out render pairs."""
import json
from pathlib import Path

import lpips
import numpy as np
import torch
from PIL import Image


def main():
    root = Path.home()/"MemoryRoom/experiments/O1"
    torch.set_num_threads(3)
    metric = lpips.LPIPS(net="alex",verbose=False).cpu().eval()
    for folder in sorted(root.glob("*/views.json")):
        dest = folder.parent
        target = dest/"lpips.json"
        scores = json.loads(target.read_text()) if target.exists() else {}
        for ref in sorted(dest.glob("*-ref.png")):
            key = ref.name.removesuffix("-ref.png")
            if key in scores:
                continue
            pair = []
            for path in (ref,dest/(key+"-pred.png")):
                data = np.asarray(Image.open(path).convert("RGB"),dtype=np.float32)/127.5-1
                pair.append(torch.from_numpy(data).permute(2,0,1).unsqueeze(0))
            with torch.inference_mode():
                scores[key] = metric(*pair).item()
        target.write_text(json.dumps(scores,indent=2))


if __name__=="__main__":
    main()
