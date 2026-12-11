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

// "dresser (box from its close-up walk)" -> the name to show over the room, and the detail for hover.
export function thingName(label) {
    const text = String(label || "Object").trim();
    const match = /^(.+?)\s*\((.+)\)\s*$/.exec(text);
    return match ? { name: match[1], detail: match[2] } : { name: text, detail: "" };
}

function keyHelp(info, room, { guessed, filled, standIns, built }) {
    const details = describe(info, "details", "rv-key-help");
    describe(details, "summary", "", "What these mean");
    const list = describe(details, "dl", "");
    const term = (title, words) => {
        describe(list, "dt", "", title);
        describe(list, "dd", "", words);
    };
    if (room.shell.level === "painted") {
        term("Painted (rough preview)", "Walls, floor and ceiling are coloured from the photos. It is a quick first pass,"
            + " not the finished look.");
    }
    if (guessed) term("Guessed surface", "No photo showed this surface well enough. The AI guessed where it is and"
        + " tinted it so it isn't mistaken for a seen one.");
    if (filled) term("Flat colour (filled)", "Parts no photo saw. They are filled with the surface's own average"
        + " colour so there are no holes; no detail is made up.");
    if (standIns) term("Stand-in (dashed box)", "A plain box where a piece of furniture is. The AI builds the real piece"
        + " once it has close-ups of it.");
    if (built) term("Built from close-ups", "This piece was built in 3D from a short close-up video of it.");
    term("Blue dots", "Where the phone was for each photo the room was built from.");
    term("Glowing spots", "Where one of your photos was taken. Click one, or open Memories, to step into it.");
    return details;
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
    const guessed = room.surfaces.some(surface => surface.status === "guessed");
    if (guessed) describe(info, "p", "rv-guessed-legend", "Guessed surface");
    const filled = fillLegend(room.surfaces);
    if (filled) describe(info, "p", "rv-filled-legend", filled);
    const anyStandIn = room.things.some(thing => thing.status === "stand_in" && thing.box);
    if (anyStandIn) describe(info, "p", "rv-stand-in-legend", "Stand-in: not built yet");
    if (room.cameras.some(camera => camera.role === "capture")) {
        describe(info, "p", "rv-cameras-legend", "Photo positions");
    }
    const standIns = [];
    for (const thing of room.things) {
        if (thing.status !== "stand_in") continue;
        const request = captureRequestFor(thing, room.capture_requests);
        const { name, detail } = thingName(thing.label);
        const label = describe(overlay, "span", "rv-stand-in", "");
        label.title = (thing.label || "Object") + " · Stand-in" + (thing.needs_closeup ? " · needs a close-up" : "");
        describe(label, "span", "rv-stand-in-name", name);
        describe(label, "span", "rv-stand-in-kind", "Stand-in" + (thing.needs_closeup ? " · needs a close-up" : ""));
        if (detail) describe(label, "span", "rv-stand-in-more", "(" + detail + ")");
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
        describe(info, "p", "rv-built-thing", (thing.label || "Object") + " · " + builtThingLabel(thing)));
    keyHelp(info, room, { guessed, filled, standIns: room.things.some(thing => thing.status === "stand_in"),
        built: builtLabels.length > 0 });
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
        // One room on screen: its key sits under the room. Two rooms: each pane carries its own key.
        const infoParent = compared ? overlay : caption ?? overlay;
        if (info.parentElement !== infoParent) infoParent.append(info);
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
        separateLabels(standIns);
    }

    // Two tags that would overlap: lift the lower one's neighbour above it, so both stay readable.
    function separateLabels(entries) {
        const placed = [];
        const shown = entries.filter(({ label }) => label && !label.hidden)
            .map(({ label }) => ({ label, left: parseFloat(label.style.left), top: parseFloat(label.style.top),
                width: label.offsetWidth, height: label.offsetHeight }))
            .sort((a, b) => b.top - a.top);
        for (const tag of shown) {
            for (const other of placed) {
                const apart = Math.abs(tag.left - other.left) >= (tag.width + other.width) / 2 + 4;
                if (!apart && tag.top > other.top - other.height - 4) tag.top = other.top - other.height - 4;
            }
            tag.label.style.top = Math.max(tag.height + 4, tag.top) + "px";
            placed.push(tag);
        }
    }
    return { prepare, draw, dispose() {
        info.remove();
        overlay.remove();
    } };
}
