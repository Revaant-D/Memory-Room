"""Select and fit primitives from a multi-view majority description."""
import numpy as np
from scipy.optimize import least_squares

from exp.S2.parts import gates


def profiled_leg(points, axes, mid, half, section, profile, sigma):
    local = points @ axes
    low, high = mid[1]-half[1], mid[1]+half[1]
    def surface(p, q):
        u = ((p[:,1]-low)/(high-low)).clip(0,1)[:,None]
        width = q[2:4]*(1-u) + (q[4:6] if profile=="tapered" else q[2:4])*u
        offset = p[:,[0,2]]-q[:2]
        if section=="round":
            radii = width.mean(axis=1)
            norm = np.linalg.norm(offset,axis=1)
            signed = norm-radii
            side = offset*(radii/norm.clip(1e-9))[:,None]
        else:
            delta = abs(offset)-width
            signed = np.linalg.norm(delta.clip(0),axis=1)+np.minimum(delta.max(1),0)
            side = np.clip(offset,-width,width)
            inside = np.flatnonzero(signed<0)
            axis = delta[inside].argmax(1)
            side[inside,axis] = np.where(offset[inside,axis]>=0,1,-1)*width[inside,axis]
        end_dist = np.maximum(low-p[:,1],p[:,1]-high)
        use_end = end_dist>signed
        snapped=p.copy()
        snapped[:,[0,2]]=np.where(use_end[:,None] & (signed<=0)[:,None],offset,side)+q[:2]
        snapped[:,1] = np.where(use_end,np.where(p[:,1]>mid[1],high,low),p[:,1].clip(low,high))
        signed_dist = np.linalg.norm(p-snapped,axis=1)*np.where((end_dist<0)&(signed<0),-1,1)
        return snapped,signed_dist
    start = np.r_[mid[[0,2]],half[[0,2]],half[[0,2]]]
    params = least_squares(lambda q:surface(local[::max(1,len(local)//4000)],q)[1], start,
                           bounds=(np.r_[start[:2]-half[[0,2]], np.full(4,0.0005)],
                                   np.r_[start[:2]+half[[0,2]],start[2:]*3]),
                           loss="soft_l1",f_scale=sigma).x
    _,dist=surface(local,params)
    test=gates(points,dist,sigma)
    test.update(model=f"{profile}-{section}", parameters=params.tolist(),height_limits=[low,high],
                axes=axes.tolist())
    return test,(points,lambda v:surface(v@axes,params)[0]@axes.T)


def apply(vote, tests, supports, sigma):
    selected, fitted = {}, {}
    leg_limit=vote["counts"].get("leg")
    legs=sorted((k for k in tests if k.startswith("support-")),key=lambda k:-tests[k]["samples"])
    if type(leg_limit)==int:
        legs=legs[:leg_limit]
    for name, report in tests.items():
        if name=="top":
            if vote["top_surface"]!="flat" or vote["present"]["top"] is not True:
                continue
        elif name.startswith("frame-"):
            if vote["present"]["frame"] is not True:
                continue
        else:
            section,profile=vote["leg_cross_section"],vote["leg_profile"]
            if name not in legs or vote["present"]["leg"] is not True:
                continue
            if section not in ("round","square") or profile not in ("straight","tapered"):
                continue
            if (section,profile)!=("square","straight"):
                selected[name],fitted[name]=profiled_leg(supports[name][0],np.array(report["axes"]),
                    np.array(report["center_local"]),np.array(report["half_extent_m"]),section,profile,sigma)
                continue
        selected[name],fitted[name]=report.copy(),supports[name]
    return selected,fitted
