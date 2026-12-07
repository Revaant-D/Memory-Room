import * as THREE from "three";
import { fovTangent, projectCameraPoint } from "./roommath.js";
import { button, describe } from "./viewer-dom.js";

export function canStepInto(memory) {
    return memory.kind !== "video" && Boolean(memory.image)
        && ["placed", "pinned"].includes(memory.placement?.status);
}

function roomEdges(surfaces) {
    const segments = new Map();
    for (const { kind, polygon } of surfaces) {
        if (kind !== "wall") continue;
        const bottom = Math.min(...polygon.map(point => point[1]));
        for (let index = 0; index < polygon.length; index++) {
            const a = polygon[index];
            const b = polygon[(index + 1) % polygon.length];
            const vertical = Math.hypot(a[0] - b[0], a[2] - b[2]) < 0.01;
            if (!vertical && Math.max(a[1], b[1]) > bottom + 0.01) continue;
            const key = [a.join(","), b.join(",")].sort().join("/");
            segments.set(key, [new THREE.Vector3(...a), new THREE.Vector3(...b)]);
        }
    }
    return [...segments.values()];
}

export function memoryView(root, toolbar, listen, { open, close }) {
    const markers = describe(root, "div", "rv-markers");
    const listToggle = button(toolbar, "", "Memories");
    listToggle.hidden = true;
    listToggle.setAttribute("aria-expanded", "false");
    const list = describe(root, "aside", "rv-memory-list");
    list.setAttribute("aria-label", "Memories");
    list.hidden = true;

    const dim = describe(root, "div", "rv-memory-dim");
    const photo = describe(root, "img", "rv-memory-photo");
    const edgeCanvas = describe(root, "canvas", "rv-memory-edges");
    edgeCanvas.setAttribute("aria-hidden", "true");
    const edgeContext = edgeCanvas.getContext("2d");
    const panel = describe(root, "section", "rv-memory-panel");
    panel.setAttribute("aria-label", "Memory");
    const title = describe(panel, "strong", "rv-memory-title");
    const status = describe(panel, "p", "rv-memory-status");
    status.setAttribute("role", "status");
    const actions = describe(panel, "div", "rv-memory-actions");
    const back = button(actions, "", "Back to room");
    const prev = button(actions, "", "Previous frame");
    const next = button(actions, "", "Next frame");
    const hold = button(actions, "", "Hold: today's room (shape only)");
    hold.setAttribute("aria-pressed", "false");
    const label = describe(actions, "label", "rv-opacity", "Photo opacity");
    const opacity = describe(label, "input", "", "");
    Object.assign(opacity, { type: "range", min: "0", max: "100", value: "100" });

    const controls = [dim, photo, edgeCanvas, panel];
    const world = new THREE.Vector3();
    const first = new THREE.Vector3();
    const second = new THREE.Vector3();
    let memories = [];
    let entries = [];
    let edges = [];
    let base;
    let memory;
    let held = false;
    let loaded = false;
    let reopenList = false;

    function positionList() {
        if (!list.hidden) list.style.top = toolbar.offsetTop + toolbar.offsetHeight + 6 + "px";
    }

    function setList(visible) {
        list.hidden = !visible;
        listToggle.setAttribute("aria-expanded", String(visible));
        positionList();
    }
    listen(listToggle, "click", () => setList(list.hidden));
    function closeListOnEscape(event) {
        if (event.key !== "Escape" || list.hidden) return;
        event.preventDefault();
        setList(false);
        listToggle.focus();
    }
    listen(list, "keydown", closeListOnEscape);
    listen(listToggle, "keydown", closeListOnEscape);
    listen(back, "click", close);

    function clipFrames() {
        return memory?.clip ? memories.filter(item => canStepInto(item) && item.clip?.id === memory.clip.id)
            .sort((a, b) => a.clip.index - b.clip.index) : [];
    }

    function moveFrame(offset) {
        const frames = clipFrames();
        const index = frames.indexOf(memory) + offset;
        if (frames[index]) open(frames[index].id);
    }
    listen(prev, "click", () => moveFrame(-1));
    listen(next, "click", () => moveFrame(1));

    function updateOpacity() {
        const alpha = loaded && !held ? Number(opacity.value) / 100 : 0;
        photo.style.opacity = String(alpha);
        edgeCanvas.style.opacity = String(alpha);
        dim.style.opacity = String(alpha * 0.6);
        hold.setAttribute("aria-pressed", String(held));
    }

    function release() {
        held = false;
        updateOpacity();
    }

    listen(hold, "pointerdown", event => {
        if (event.button !== 0) return;
        hold.setPointerCapture(event.pointerId);
        held = true;
        updateOpacity();
    });
    for (const event of ["pointerup", "pointercancel", "lostpointercapture", "keyup", "blur"]) {
        listen(hold, event, release);
    }
    listen(window, "blur", release);
    listen(hold, "keydown", event => {
        if (event.key !== " " && event.key !== "Enter") return;
        event.preventDefault();
        held = true;
        updateOpacity();
    });
    listen(opacity, "input", updateOpacity);

    function thumbnail(parent, item) {
        if (!item.thumb) return;
        const img = describe(parent, "img", "rv-thumbnail");
        img.alt = "";
        img.loading = "lazy";
        img.src = new URL(item.thumb, base).href;
    }

    function setPackage(room, packageBaseUrl) {
        memories = room.memories;
        base = packageBaseUrl;
        edges = roomEdges(room.surfaces);
        setList(false);
        list.replaceChildren();
        markers.replaceChildren();
        entries = [];
        const placed = describe(list, "section", "rv-list-group");
        const unplaced = describe(list, "section", "rv-list-group");
        describe(placed, "h2", "", "In the room");
        describe(unplaced, "h2", "", "Unplaced memories and videos");
        for (const item of memories) {
            const name = item.title || (item.kind === "video" ? "Video" : "Memory photo");
            if (canStepInto(item)) {
                const pinned = item.placement.status === "pinned";
                const action = button(placed, "rv-list-entry", "");
                action.dataset.memoryId = item.id;
                action.setAttribute("aria-label", "Step into " + name + (pinned ? " (approximate placement)" : ""));
                thumbnail(action, item);
                const info = describe(action, "span", "");
                describe(info, "strong", "", name);
                if (pinned) describe(info, "small", "", "Approximate placement");
                action.onclick = () => open(item.id);
                const marker = button(markers, "rv-marker", "");
                marker.dataset.memoryId = item.id;
                marker.classList.toggle("rv-marker-pinned", pinned);
                marker.setAttribute("aria-label", "Step into " + name + (pinned ? " (approximate placement)" : ""));
                const card = describe(marker, "span", "rv-marker-card");
                thumbnail(card, item);
                describe(card, "span", "", name);
                if (pinned) describe(card, "small", "", "Approximate placement");
                marker.onclick = () => open(item.id);
                const pose = item.placement.world_from_cam_gl;
                entries.push({ marker, position: new THREE.Vector3(pose[3], pose[7], pose[11]) });
            } else {
                const row = describe(unplaced, "div", "rv-list-entry");
                thumbnail(row, item);
                const info = describe(row, "div", "");
                describe(info, "strong", "", name);
                describe(info, "small", "", item.kind === "video" ? "Video · listed only" : "Could not place this memory");
            }
        }
        placed.hidden = placed.children.length === 1;
        unplaced.hidden = unplaced.children.length === 1;
        listToggle.hidden = !memories.length;
    }

    function hide() {
        memory = null;
        loaded = false;
        release();
        for (const control of controls) control.hidden = true;
        markers.hidden = false;
        setList(reopenList);
        reopenList = false;
        if (photo.hasAttribute("src")) photo.removeAttribute("src");
    }
    hide();

    function begin(item) {
        if (!memory) reopenList = !list.hidden;
        memory = item;
        loaded = false;
        opacity.value = "100";
        release();
        setList(false);
        markers.hidden = true;
        for (const control of controls) control.hidden = true;
    }

    async function show(item, layout, focus, preview = false) {
        if (memory !== item) return false;
        for (const control of controls) control.hidden = false;
        panel.hidden = preview;
        sizePhoto(layout);
        title.textContent = item.title || "Memory photo";
        const pinned = item.placement.status === "pinned";
        status.textContent = pinned ? "Approximate placement"
            : "Photo pose lined up to within a few pixels. Room edges are approximate.";
        const frames = clipFrames();
        prev.hidden = next.hidden = frames.length < 2;
        prev.disabled = frames[0] === item;
        next.disabled = frames.at(-1) === item;
        if (focus) back.focus({ preventScroll: true });
        const url = new URL(item.image, base).href;
        photo.alt = title.textContent;
        photo.src = url;
        try {
            await photo.decode();
        } catch {
            if (memory === item && photo.src === url) status.textContent = "This memory photo could not be loaded.";
            return false;
        }
        if (memory === item && photo.src === url) {
            loaded = true;
            updateOpacity();
            return true;
        }
        return false;
    }

    function sizePhoto({ left, top, width, height }) {
        Object.assign(photo.style, { left: left + "px", top: top + "px", width: width + "px", height: height + "px" });
    }

    function drawEdges(camera, width, height) {
        if (edgeCanvas.hidden || !edgeContext) return;
        const scale = Math.min(window.devicePixelRatio || 1, 2);
        const pixelWidth = Math.max(1, Math.round(width * scale));
        const pixelHeight = Math.max(1, Math.round(height * scale));
        if (edgeCanvas.width !== pixelWidth) edgeCanvas.width = pixelWidth;
        if (edgeCanvas.height !== pixelHeight) edgeCanvas.height = pixelHeight;
        const ctx = edgeContext;
        ctx.setTransform(scale, 0, 0, scale, 0, 0);
        ctx.clearRect(0, 0, width, height);
        const focal = height / (2 * fovTangent(camera.fov));
        const clipZ = -camera.near;
        ctx.beginPath();
        for (const [a, b] of edges) {
            first.copy(a).applyMatrix4(camera.matrixWorldInverse);
            second.copy(b).applyMatrix4(camera.matrixWorldInverse);
            if (first.z > clipZ && second.z > clipZ) continue;
            if (first.z > clipZ) first.lerp(second, (clipZ - first.z) / (second.z - first.z));
            if (second.z > clipZ) second.lerp(first, (clipZ - second.z) / (first.z - second.z));
            ctx.moveTo(...projectCameraPoint(first.toArray(), width, height, focal));
            ctx.lineTo(...projectCameraPoint(second.toArray(), width, height, focal));
        }
        ctx.strokeStyle = "#10202fbb";
        ctx.lineWidth = 3;
        ctx.stroke();
        ctx.strokeStyle = "#b2edff";
        ctx.lineWidth = 1;
        ctx.stroke();
    }

    function draw(camera, width, height) {
        if (memory) {
            drawEdges(camera, width, height);
            return;
        }
        for (const { marker, position } of entries) {
            world.copy(position).project(camera);
            marker.hidden = world.z < -1 || world.z > 1 || Math.abs(world.x) > 0.98 || Math.abs(world.y) > 0.98;
            marker.style.left = (world.x + 1) * width / 2 + "px";
            marker.style.top = (1 - world.y) * height / 2 + "px";
        }
    }

    return { setPackage, begin, show, hide, sizePhoto, draw, positionList,
        hideMarkers: hidden => { markers.hidden = hidden; } };
}
