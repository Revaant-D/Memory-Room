"""Figures for the technology guide, drawn from the builder's own room and stage 1's real records.

Run with the AI venv (numpy, matplotlib, Pillow):
    "%TEMP%\\ai-venv\\Scripts\\python.exe" docs/design/tech-guide-src/figures/make_figures.py

Reads  ~/MemoryRoom/step1/prepared/capture/*.jpg and ~/MemoryRoom/step1/records/photos-60/*
Writes ~/MemoryRoom/tech-guide/images/*.png|jpg  (outside the repository: they show the inside of the
builder's room, which never goes into git without asking).

Every number printed here is computed from the records, so the guide can quote it as measured.
"""

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw

HOME = Path.home() / "MemoryRoom"
PHOTOS = HOME / "step1" / "prepared" / "capture"
REC = HOME / "step1" / "records" / "photos-60"
OUT = HOME / "tech-guide" / "images"
OUT.mkdir(parents=True, exist_ok=True)

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / "ai"))
from roomgeom.fit import apply_fit, umeyama  # noqa: E402  (used for the frame change only)
from roomgeom.level import points_to_room  # noqa: E402

plt.rcParams.update({"font.family": "Segoe UI", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
INK, BLUE, RED, GREEN, AMBER = "#1d1f23", "#2457a6", "#c0392b", "#2f7d4f", "#a26200"

res = json.load(open(REC / "resolve-resolve.json"))
names = res["names"]
C2W = np.array(res["cam2world"])
K = np.array(res["K"])
K1 = float(res["k1"])
F, CX, CY = K[0, 0], K[0, 2], K[1, 2]
tracks = np.load(REC / "resolve-tracks.npz")
facts = {}


def photo(i):
    return Image.open(PHOTOS / names[i]).convert("RGB")


def project(i, X):
    """SIMPLE_RADIAL projection of world points X (N,3) into photo i, as COLMAP does it."""
    w2c = np.linalg.inv(C2W[i])
    Xc = X @ w2c[:3, :3].T + w2c[:3, 3]
    x, y = Xc[:, 0] / Xc[:, 2], Xc[:, 1] / Xc[:, 2]
    r2 = x * x + y * y
    d = 1 + K1 * r2
    return np.stack([F * x * d + CX, F * y * d + CY], 1), Xc[:, 2]


# ---------- reprojection errors over every kept observation (checks the solve's own figure) ----------
errs = []
for i in range(len(names)):
    xyz, uv = tracks[f"xyz{i}"], tracks[f"uv{i}"]
    if len(xyz) == 0:
        continue
    p, z = project(i, xyz)
    errs.append(np.linalg.norm(p - uv, axis=1))
errs = np.concatenate(errs)
facts["reproj_median_px"] = float(np.median(errs))
facts["reproj_mean_px"] = float(errs.mean())
facts["observations"] = int(len(errs))
facts["solve_reported_median"] = res["stats"]["median_error_px_after"]
facts["solve_reported_mean_before"] = res["stats"]["mean_error_px_before"]
facts["tracks"] = res["stats"]["tracks"]
facts["focal_px"] = F
facts["focal_px_start"] = res["stats"]["focal_px_start"]
facts["k1"] = K1

fig, ax = plt.subplots(figsize=(6.2, 2.4))
ax.hist(np.clip(errs, 0, 4), bins=80, color=BLUE, alpha=0.85)
ax.axvline(np.median(errs), color=RED, lw=1.5)
ax.text(np.median(errs) + 0.05, ax.get_ylim()[1] * 0.85, f"median {np.median(errs):.2f} px", color=RED)
ax.set_xlabel("distance between where a point was seen and where the solved camera puts it (pixels; 4+ shown at 4)")
ax.set_ylabel("observations")
fig.tight_layout()
fig.savefig(OUT / "reprojection-histogram.png", dpi=200)
plt.close(fig)

# ---------- one point seen in several photos (triangulation, for real) ----------
# idx{i} holds keypoint indices within photo i, not track ids; one 3D point (track) is shared by every
# photo that sees it, so observations are grouped by their identical 3D coordinates.
def key(x):
    return np.asarray(x, np.float64).tobytes()


seen = {}
for i in range(len(names)):
    for k, x in enumerate(tracks[f"xyz{i}"]):
        seen.setdefault(key(x), []).append((i, k))
centres = C2W[:, :3, 3]
err_of = {}
for i in range(len(names)):
    if len(tracks[f"xyz{i}"]):
        p_, _ = project(i, tracks[f"xyz{i}"])
        for k, e in enumerate(np.linalg.norm(p_ - tracks[f"uv{i}"], axis=1)):
            err_of[(i, k)] = float(e)


def patch(i, k, h=12):
    u, v = (int(round(x)) for x in tracks[f"uv{i}"][k])
    a = np.asarray(photo_cache(i).convert("L"), float)[v - h:v + h, u - h:u + h]
    return (a - a.mean()) / (a.std() + 1e-6)


_cache = {}


def photo_cache(i):
    if i not in _cache:
        _cache[i] = photo(i)
    return _cache[i]


# a teaching example: seen in 4-8 photos, every observation within 1 px, cameras 0.5-2 units apart,
# and the patches around it alike in every photo (so it is visibly the same spot)
best, best_score = None, -1
for t, obs in seen.items():
    if not (4 <= len(obs) <= 8):
        continue
    if any(err_of[o] > 1.0 for o in obs):
        continue
    if not all(150 < tracks[f"uv{i}"][k][0] < 1386 and 200 < tracks[f"uv{i}"][k][1] < 1848 for i, k in obs):
        continue
    cs = centres[[o[0] for o in obs]]
    spread = np.linalg.norm(cs.max(0) - cs.min(0))
    if not (0.5 < spread < 2.0):
        continue
    ps = [patch(i, k) for i, k in obs]
    sim = min(float((ps[0] * q).mean()) for q in ps[1:])
    if sim > best_score:
        best, best_score, best_spread = t, sim, spread
obs = seen[best][:4]
facts["track_example_photos"] = [names[i] for i, _ in obs]
facts["track_example_baseline_model_units"] = float(best_spread)
facts["track_example_patch_similarity"] = best_score
facts["track_example_errors_px"] = [err_of[o] for o in obs]
fig, axs = plt.subplots(1, 4, figsize=(7.2, 2.3))
for ax, (i, k) in zip(axs, obs):
    u, v = tracks[f"uv{i}"][k]
    im = photo(i)
    half = 110
    crop = im.crop((int(u) - half, int(v) - half, int(u) + half, int(v) + half))
    ax.imshow(crop)
    ax.plot([half], [half], marker="o", ms=11, mfc="none", mec=RED, mew=1.8)
    ax.set_title(f"photo {i}", fontsize=8)
    ax.axis("off")
fig.suptitle("The same 3D point, found in four of your photos (crops around it)", fontsize=9)
fig.tight_layout()
fig.savefig(OUT / "one-point-four-photos.png", dpi=200)
plt.close(fig)

# ---------- matches between two photos ----------
a, b = 20, 22
ta = {key(x): k for k, x in enumerate(tracks[f"xyz{a}"])}
common = [(ta[key(x)], k) for k, x in enumerate(tracks[f"xyz{b}"]) if key(x) in ta]
facts["matches_example"] = {"photos": [a, b], "shared_tracks": len(common)}
rng = np.random.default_rng(3)
pick = rng.choice(len(common), size=min(70, len(common)), replace=False)
ia, ib = photo(a), photo(b)
W, H = ia.size
canvas = Image.new("RGB", (2 * W + 40, H), "white")
canvas.paste(ia, (0, 0))
canvas.paste(ib, (W + 40, 0))
dr = ImageDraw.Draw(canvas)
for j in pick:
    ka, kb = common[j]
    (u1, v1), (u2, v2) = tracks[f"uv{a}"][ka], tracks[f"uv{b}"][kb]
    col = tuple(int(c) for c in rng.integers(40, 230, 3))
    dr.line([(u1, v1), (u2 + W + 40, v2)], fill=col, width=4)
    for (x, y) in ((u1, v1), (u2 + W + 40, v2)):
        dr.ellipse([x - 9, y - 9, x + 9, y + 9], outline=col, width=4)
canvas.thumbnail((2200, 2200))
canvas.save(OUT / "matches-two-photos.jpg", quality=85)

# ---------- the room from above, as the solve sees it: cameras and triangulated points ----------
walls = json.load(open(REC / "fixed" / "level_walls-walls.json"))
rec = walls["record"]
s2 = walls["sim3_pass2"]
p2 = json.load(open(REC / "pass2-cameras.json"))
idx = [names.index(n) for n in p2["names"]]
C2 = np.array(p2["cam2world"])
# the re-solve's frame -> the second pass's frame (fitted on the camera centres), then -> the levelled room
s, R, t = umeyama(centres[idx], C2[:, :3, 3])


def to_room(X):
    X = apply_fit(s, R, t, X)
    X = apply_fit(s2["s"], np.array(s2["R"]), np.array(s2["t"]), X)
    return points_to_room(X, np.array(rec["R"]), float(rec["floor_h"]), np.array(rec["origin_xy"]))


allxyz = np.unique(np.concatenate([tracks[f"xyz{i}"] for i in range(len(names)) if len(tracks[f"xyz{i}"])]), axis=0)
room_pts = to_room(allxyz)
cam_room = to_room(centres)
look = to_room(centres + C2W[:, :3, 2] * 0.3) - cam_room
facts["track_points"] = int(len(allxyz))
fig, ax = plt.subplots(figsize=(6.0, 5.0))
band = (room_pts[:, 2] > 0.2) & (room_pts[:, 2] < 2.3)
ax.scatter(room_pts[band, 0], room_pts[band, 1], s=0.3, c="#888", lw=0)
for c, d in zip(cam_room, look):
    ax.annotate("", xy=(c[0] + d[0], c[1] + d[1]), xytext=(c[0], c[1]),
                arrowprops=dict(arrowstyle="-|>", color=BLUE, lw=0.8, mutation_scale=6))
ax.scatter(cam_room[:, 0], cam_room[:, 1], s=6, c=BLUE, zorder=3)
ax.set_aspect("equal")
ax.set_xlim(-1.6, 3.9)
ax.set_ylim(-3.1, 1.5)
ax.set_xlabel("x (model units, about metres)")
ax.set_ylabel("y")
ax.set_title("Your room from above: the 71 cameras (blue, with the way each faced) and triangulated points", fontsize=8.5)
fig.tight_layout()
fig.savefig(OUT / "room-from-above-cameras-points.png", dpi=200)
plt.close(fig)

# ---------- doubled walls: one wall, each photo's own depth points vs the triangulated points ----------
dense = np.load(REC / "pass2-dense.npz")
wall = next(w for w in walls["walls"] if w["id"] == 2)
n = np.array(wall["normal_xy"])
tang = np.array([-n[1], n[0]])
off = wall["offset"]
lo, hi = wall["extent"]


def near(P, band_m=0.35):
    d = P[:, :2] @ n - off
    tt = P[:, :2] @ tang
    keep = (np.abs(d) < band_m) & (P[:, 2] > 1.0) & (P[:, 2] < 2.0) & (tt > lo + 0.3) & (tt < hi - 0.3)
    return tt[keep], d[keep]


fig, axs = plt.subplots(1, 2, figsize=(7.2, 3.0), gridspec_kw={"width_ratios": [2.2, 1]})
cmap = plt.get_cmap("tab20")
meds = []
shown = 0
for v in range(dense["points"].shape[0]):
    m = dense["mask"][v]
    P = dense["points"][v][m].reshape(-1, 3)
    if len(P) == 0:
        continue
    P = points_to_room(apply_fit(s2["s"], np.array(s2["R"]), np.array(s2["t"]), P.astype(float)),
                       np.array(rec["R"]), float(rec["floor_h"]), np.array(rec["origin_xy"]))
    tt, dd = near(P)
    if len(dd) < 300:
        continue
    meds.append(float(np.median(dd)))
    if shown < 12:
        sel = np.random.default_rng(v).choice(len(dd), size=min(1500, len(dd)), replace=False)
        axs[0].scatter(tt[sel], dd[sel] * 100, s=0.4, color=cmap(shown % 20), lw=0)
        shown += 1
tt_t, dd_t = near(room_pts)
axs[0].scatter(tt_t, dd_t * 100, s=3, c="black", lw=0, zorder=4)
axs[0].set_ylim(-35, 35)
axs[0].set_xlabel("along the wall (model units)")
axs[0].set_ylabel("distance from the wall line (cm)")
axs[0].set_title("Colours: 12 photos' own depth points. Black: triangulated points", fontsize=8)
axs[1].hist(np.array(meds) * 100, bins=15, color=AMBER, orientation="horizontal")
axs[1].set_ylim(-35, 35)
axs[1].set_xlabel("photos")
axs[1].set_title("where each photo puts the wall", fontsize=8)
fig.tight_layout()
fig.savefig(OUT / "doubled-wall-layers.png", dpi=200)
plt.close(fig)
facts["wall2_photos"] = len(meds)
facts["wall2_photo_offset_p10_p90_cm"] = [float(np.percentile(meds, 10) * 100), float(np.percentile(meds, 90) * 100)]
facts["wall2_triangulated_points"] = int(len(dd_t))
facts["wall2_triangulated_spread_p10_p90_cm"] = ([float(np.percentile(dd_t, 10) * 100), float(np.percentile(dd_t, 90) * 100)]
                                                 if len(dd_t) else None)

# ---------- what a photo is: pixels ----------
im = photo(61)
cx, cy = 1000, 1180
big = im.crop((cx - 300, cy - 300, cx + 300, cy + 300))
tiny = im.crop((cx - 8, cy - 8, cx + 8, cy + 8)).resize((480, 480), Image.NEAREST)
fig, axs = plt.subplots(1, 3, figsize=(7.2, 2.6), gridspec_kw={"width_ratios": [0.75, 1, 1]})
small = im.copy()
small.thumbnail((400, 400))
axs[0].imshow(small)
sc = small.size[0] / im.size[0]
axs[0].add_patch(plt.Rectangle(((cx - 300) * sc, (cy - 300) * sc), 600 * sc, 600 * sc, fill=False, ec=RED, lw=1.2))
axs[0].set_title("photo 61 (1536 × 2048 pixels)", fontsize=8)
axs[1].imshow(big)
axs[1].add_patch(plt.Rectangle((292, 292), 16, 16, fill=False, ec=RED, lw=1.2))
axs[1].set_title("a 600 × 600 crop", fontsize=8)
axs[2].imshow(tiny)
arr = np.array(im.crop((cx - 8, cy - 8, cx + 8, cy + 8)))
for (r, c) in ((3, 3), (8, 11), (13, 6)):
    axs[2].text(c * 30 + 15, r * 30 + 15, f"{arr[r, c][0]},{arr[r, c][1]},{arr[r, c][2]}", ha="center", va="center",
                fontsize=5.5, color="white", bbox=dict(fc="black", alpha=0.55, lw=0, pad=0.6))
axs[2].set_title("16 × 16 pixels: each is three numbers (R, G, B)", fontsize=8)
for ax in axs:
    ax.axis("off")
fig.tight_layout()
fig.savefig(OUT / "what-a-photo-is.png", dpi=200)
plt.close(fig)

# ---------- the poster against a real photo (part 0) ----------
real = photo(70)
real.thumbnail((1200, 1600))
real.save(OUT / "real-photo-70.jpg", quality=85)
poster = Image.open(HOME / "poster" / "renders" / "poster" / "4-inside.png").convert("RGB")
poster.thumbnail((1800, 1800))
poster.save(OUT / "poster-inside.jpg", quality=85)

json.dump(facts, open(OUT / "facts.json", "w"), indent=2)
print(json.dumps(facts, indent=2))

# ---------- thickness of the triangulated wall where nothing stands in front (for the caption) ----------
sel = (tt_t > -1.5) & (tt_t < -0.4) & (dd_t > -0.13) & (dd_t < -0.02)
core = dd_t[sel]
mad = float(np.median(np.abs(core - np.median(core))))
facts["wall2_triangulated_core"] = {"points": int(sel.sum()), "median_cm": float(np.median(core) * 100),
                                    "p10_p90_cm": [float(np.percentile(core, 10) * 100), float(np.percentile(core, 90) * 100)],
                                    "mad_cm": mad * 100}
json.dump(facts, open(OUT / "facts.json", "w"), indent=2)
print(facts["wall2_triangulated_core"])

# ---------- pictures reused as they are (parts 4 and 6) ----------
for src, dst, size in ((HOME / "step1" / "pictures" / "b6-photos-60-walls-green.png", "b6-walls-green.png", 1600),
                       (HOME / "poster" / "renders" / "poster" / "1-main-white.png", "poster-cutaway.jpg", 1500)):
    im = Image.open(src).convert("RGB")
    im.thumbnail((size, size))
    im.save(OUT / dst, quality=88)
