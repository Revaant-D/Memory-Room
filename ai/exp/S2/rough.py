"""Display pre-silhouette geometry proposals in the same views as the raw desk."""
import json

import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont

from exp.S2.current import ROOT, panel, sampled_cloud
from exp.S2.evaluate import fit, projected
from exp.S2.priors import apply


def main():
    work = ROOT / "training"
    mesh = trimesh.load_mesh(work / "baseline.ply", process=False)
    points, _ = sampled_cloud(work / "thing-fused.ply")
    height = json.loads((ROOT / "scores.json").read_text())["cleaning"]["h_top"]
    _, _, sigma, _, tests, supports = fit(mesh, points, height)
    vote = json.loads((ROOT.parent / "S1/votes-8b.json").read_text())["nov-desk"]
    guided = apply(vote, tests, supports, sigma)
    sheet = Image.new("RGB", (1500, 4*404+65), "white")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("arial.ttf", 20)
    draw.text((12, 3), "Rough visual comparison | training geometry before silhouette acceptance", font=font, fill="black")
    seen = np.load(ROOT / "training-none-faces.npz")["seen"]
    for column, (title, decisions, sources) in enumerate([
        ("Raw desk", {}, {}), ("Category proposals", tests, supports),
        ("Description-guided proposals", *guided)
    ]):
        candidate = mesh.copy()
        for name, decision in decisions.items():
            if decision["geometry_pass"]:
                mask, vertices = projected(mesh, sources[name], sigma)
                candidate.vertices[mask] = vertices
        path = work / f"rough-{column}.jpg"
        panel(path, candidate, np.tile([176, 160, 142], (len(mesh.faces), 1)), seen)
        draw.text((500*column+12, 35), title, font=font, fill="black")
        with Image.open(path) as tile:
            for view in range(4):
                x, y = view % 2 * 500, view // 2 * 404
                sheet.paste(tile.crop((x, y, x+500, y+404)), (500*column, 65+view*404))
    sheet.save(ROOT / "rough-fit-comparison.jpg", quality=93)


if __name__ == "__main__":
    main()
