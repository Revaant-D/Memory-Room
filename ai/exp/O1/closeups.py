"""Place evaluation-only close-ups from masked train-view feature correspondences."""
import json

import cv2
import numpy as np
from PIL import Image, ImageOps
from scipy.spatial import cKDTree

from exp.O1.views import ROOT,read_view
from exp.O1.evaluate import camera


def references(folder):
    directory = ROOT/"validation"/folder.name
    video = next(directory.glob("*.mp4"))
    cap = cv2.VideoCapture(str(video))
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    for j in range(3):
        idx = int(n*(j+.5)/3)
        cap.set(cv2.CAP_PROP_POS_FRAMES,idx)
        ok,frame = cap.read()
        if ok:
            cv2.imwrite(str(directory/f"video-{idx:06}.jpg"),frame)
    cap.release()
    for path in sorted(directory.glob("*.jpg")):
        im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
        im.thumbnail((768,768))
        yield path.name,np.asarray(im)


def main():
    sift = cv2.SIFT_create()
    cv2.setRNGSeed(42)
    for kind in ("Bag","Shoe"):
        folder = ROOT/kind
        xyz = np.load(folder/"points.npz")["xyz"]
        views = json.loads((folder/"views.json").read_text())
        train = []
        for name,v in views.items():
            if v["held"]:
                continue
            mask,photo = read_view(folder,name,ROOT/"december/photos")
            K,D,R,c = camera(v,mask.shape)
            pc = (xyz-c)@R
            ids = np.flatnonzero(pc[:,2]>0)
            uv = cv2.projectPoints(pc[ids],np.zeros(3),np.zeros(3),K,D)[0][:,0]
            kps,desc = sift.detectAndCompute(cv2.cvtColor(photo,cv2.COLOR_RGB2GRAY),mask.astype("uint8")*255)
            if desc is None or not len(ids):
                continue
            dist,near = cKDTree(uv).query([kp.pt for kp in kps])
            if (dist<=2).sum()>=2:
                train.append((desc[dist<=2],xyz[ids[near[dist<=2]]]))
        audit = {}
        for name,photo in references(folder):
            h,w = photo.shape[:2]
            key,desc = sift.detectAndCompute(cv2.cvtColor(photo,cv2.COLOR_RGB2GRAY),None)
            pairs = {}
            for source,points in train:
                if desc is None or len(desc)<2:
                    continue
                for a,b in cv2.BFMatcher().knnMatch(source,desc,k=2):
                    if a.distance<.75*b.distance and (a.trainIdx not in pairs or pairs[a.trainIdx][0]>a.distance):
                        pairs[a.trainIdx] = a.distance,points[a.queryIdx]
            rec = dict(matches=len(pairs),accepted=False)
            audit[name] = rec
            if len(pairs)<12:
                continue
            p3 = np.array([x[1] for x in pairs.values()])
            p2 = np.array([key[i].pt for i in pairs])
            focal = float(v["K"][0][0])*max(w,h)/max(v["photo_wh"])
            K = np.array([[focal,0,w/2],[0,focal,h/2],[0,0,1.]])
            D = np.array([v["k1"],0,0,0])
            ok,r,t,ids = cv2.solvePnPRansac(p3,p2,K,D,iterationsCount=1000,reprojectionError=4.,flags=cv2.SOLVEPNP_EPNP)
            if ok:
                R = cv2.Rodrigues(r)[0]
                positive = ((p3[ids[:,0]]@R.T+t.T)[:,2]>0).all()
                rec.update(inliers=len(ids),accepted=bool(len(ids)>=12 and len(ids)>=.4*len(p3) and positive))
                if rec["accepted"]:
                    pose = np.eye(4)
                    pose[:3,:3],pose[:3,3] = R.T,(-R.T@t)[:,0]
                    rec["view"] = dict(K=K.tolist(),pose=pose.tolist(),k1=v["k1"],photo_wh=[w,h])
        (folder/"closeup-poses.json").write_text(json.dumps(audit,indent=2))
        print(kind,[(k,v["matches"],v["accepted"]) for k,v in audit.items()])


if __name__=="__main__":
    main()
