import * as THREE from "three";
import { clamp, fillLegend, levelLabel } from "./roommath.js";
import { describe } from "./viewer-dom.js";
import { builtThingLabel, captureRequestFor, closeupLink } from "./thing-matching.js";

function captureCameras(cameras) {
    const positions = [];
    for (const camera of cameras) {
        if (camera.role !== "capture") continue;
        const pose = camera.world_from_cam_gl;
        positions.push(pose[3], pose[7], pose[11]);
    }
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
    const disk = document.createElement("canvas");
    disk.width = disk.height = 16;
    const ctx = disk.getContext("2d");
    ctx.fillStyle = "#fff";
    ctx.beginPath();
    ctx.arc(8, 8, 7, 0, 2 * Math.PI);
    ctx.fill();
    const material = new THREE.PointsMaterial({ map: new THREE.CanvasTexture(disk), color: 0x80adcc,
        transparent: true, opacity: 0.46, depthWrite: false, size: 4, sizeAttenuation: false });
    return new THREE.Points(geometry, material);
}

export function roomAnnotations(root, { room, model, builtThings }, caption) {
    const overlay = describe(root, "div", "rv-annotations");
    const divider = describe(overlay, "div", "rv-pane-divider");
    divider.hidden = true;
    const info = describe(overlay, "div", "rv-pane-info");
    const version = describe(info, "strong", "rv-pane-version", room.version.label);
    version.hidden = true;
    describe(info, "p", "rv-level", levelLabel(room.shell.level, room.cameras, room.shell.note));
    if (room.shell.note?.toLowerCase().includes("assumed unchanged")) {
        describe(info, "p", "rv-shell-note", room.shell.note);
    }
    const furniture = Array.isArray(room.notes) && room.notes.find(note =>
        typeof note === "string" && /^Furniture:/i.test(note));
    if (furniture) describe(info, "p", "rv-shell-note rv-furniture-note", furniture);
    if (room.surfaces.some(surface => surface.status === "guessed")) {
        describe(info, "p", "rv-guessed-legend", "Guessed surface");
    }
    const filled = fillLegend(room.surfaces);
    if (filled) describe(info, "p", "rv-filled-legend", filled);
    const standIns = [];
    for (const thing of room.things) {
        if (thing.status !== "stand_in") continue;
        const request = captureRequestFor(thing, room.capture_requests);
        const name = (thing.label || "Object") + " · Stand-in" + (thing.needs_closeup ? " · needs a close-up" : "");
        const label = describe(overlay, "span", "rv-stand-in", name);
        if (request || !thing.box) {
            label.classList.add("rv-static-stand-in");
            info.append(label);
            if (request?.reason) describe(label, "span", "rv-closeup-reason", request.reason);
            const href = closeupLink(request?.add_url, document.baseURI);
            if (href) describe(label, "a", "rv-add-closeups", "Add close-ups").href = href;
        }
        if (!thing.box) continue;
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
        standIns.push({ outline, label: request ? undefined : label,
            anchor: new THREE.Vector3(center[0], center[1] + size[1] / 2 + 0.06, center[2]) });
    }
    const builtLabels = Array.from(builtThings.values(), ({ thing }) =>
        describe(caption ?? info, "p", "rv-built-thing", (thing.label || "Object") + " · " + builtThingLabel(thing)));
    const projected = new THREE.Vector3();
    const hits = [];
    const ray = new THREE.Raycaster();
    const shell = model.children[0];
    const cameras = captureCameras(room.cameras);
    model.add(cameras);

    function prepare(stepped) {
        for (const { outline } of standIns) outline.visible = !stepped;
        cameras.visible = !stepped;
    }

    function draw(camera, pane, { compared, second, stacked, stepped } = {}) {
        const { x, y, width, height } = pane;
        Object.assign(overlay.style, { left: x + "px", top: y + "px", width: width + "px", height: height + "px" });
        const labelParent = compared ? info : caption ?? info;
        for (const label of builtLabels) {
            if (label.parentElement !== labelParent) labelParent.append(label);
        }
        version.hidden = !compared;
        divider.hidden = !second;
        divider.classList.toggle("rv-pane-divider-stacked", Boolean(stacked));
        for (const { label, anchor } of standIns) {
            if (!label) continue;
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
    return { prepare, draw, dispose() {
        for (const label of builtLabels) label.remove();
        overlay.remove();
    } };
}
