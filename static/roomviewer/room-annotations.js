import * as THREE from "three";
import { clamp, levelLabel } from "./roommath.js";
import { describe } from "./viewer-dom.js";

export function roomAnnotations(root, { room, model }) {
    const overlay = describe(root, "div", "rv-annotations");
    const divider = describe(overlay, "div", "rv-pane-divider");
    divider.hidden = true;
    const info = describe(overlay, "div", "rv-pane-info");
    const version = describe(info, "strong", "rv-pane-version", room.version.label);
    version.hidden = true;
    describe(info, "p", "rv-level", levelLabel(room.shell.level, room.cameras));
    if (room.surfaces.some(surface => surface.status === "guessed")) {
        describe(info, "p", "rv-guessed-legend", "Guessed surface");
    }
    const standIns = [];
    for (const thing of room.things) {
        if (thing.status !== "stand_in") continue;
        const name = (thing.label || "Object") + " · Stand-in · needs a close-up";
        const label = describe(overlay, "span", "rv-stand-in", name);
        if (!thing.box) {
            label.classList.add("rv-static-stand-in");
            info.append(label);
            continue;
        }
        const { center, size, yaw_deg } = thing.box;
        const shape = new THREE.BoxGeometry(...size);
        const edges = new THREE.EdgesGeometry(shape);
        shape.dispose();
        const material = new THREE.LineDashedMaterial({ color: 0xa5671b, dashSize: 0.11, gapSize: 0.075 });
        const outline = new THREE.LineSegments(edges, material);
        outline.computeLineDistances();
        outline.position.fromArray(center);
        outline.rotation.y = THREE.MathUtils.degToRad(yaw_deg);
        model.add(outline);
        standIns.push({ outline, label, anchor: new THREE.Vector3(center[0], center[1] + size[1] / 2 + 0.06, center[2]) });
    }
    const projected = new THREE.Vector3();
    const hits = [];
    const ray = new THREE.Raycaster();
    const shell = model.children[0];

    function prepare(stepped) {
        for (const { outline } of standIns) outline.visible = !stepped;
    }

    function draw(camera, pane, { compared, second, stacked, stepped } = {}) {
        const { x, y, width, height } = pane;
        Object.assign(overlay.style, { left: x + "px", top: y + "px", width: width + "px", height: height + "px" });
        version.hidden = !compared;
        divider.hidden = !second;
        divider.classList.toggle("rv-pane-divider-stacked", Boolean(stacked));
        for (const { label, anchor } of standIns) {
            projected.copy(anchor).project(camera);
            let visible = !stepped && projected.z > -1 && projected.z < 1
                && Math.abs(projected.x) < 0.99 && Math.abs(projected.y) < 0.99;
            if (visible) {
                ray.setFromCamera(projected, camera);
                ray.far = camera.position.distanceTo(anchor) - 0.05;
                hits.length = 0;
                ray.intersectObject(shell, true, hits);
                visible = !hits.some(({ object }) => object.visible && object.material.depthWrite !== false);
            }
            label.hidden = !visible;
            const gutter = Math.min(width / 2, 90);
            label.style.left = clamp((projected.x + 1) * width / 2, gutter, width - gutter) + "px";
            label.style.top = Math.max(40, (1 - projected.y) * height / 2) + "px";
        }
    }
    return { prepare, draw, dispose: () => overlay.remove() };
}
