import * as THREE from "three";
import { fovTangent, projectCameraPoint } from "./roommath.js";
import { button, describe } from "./viewer-dom.js";

const approximatePhoto = "Approximate placement · The photo proportions differ from the estimated camera view.";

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

export function memoryView(root, toolbar, listen, { open, close, toggleClip }) {
    const markers = describe(root, "div", "rv-markers");
    const listToggle = button(toolbar, "", "Memories");
    listToggle.hidden = true;
    listToggle.setAttribute("aria-expanded", "false");
    const list = describe(root, "aside", "rv-memory-list");
    list.setAttribute("aria-label", "Memories");
    list.hidden = true;

    const dim = describe(root, "div", "rv-memory-dim");
    const pictures = describe(root, "div", "rv-memory-pictures");
    const photo = describe(pictures, "img", "rv-memory-photo");
    const crossfade = describe(pictures, "img", "rv-memory-crossfade");
    crossfade.alt = "";
    const video = describe(pictures, "video", "rv-memory-video");
    video.playsInline = true;
    video.preload = "none";
    video.hidden = true;
    const edgeCanvas = describe(root, "canvas", "rv-memory-edges");
    edgeCanvas.setAttribute("aria-hidden", "true");
    const edgeContext = edgeCanvas.getContext("2d");
    const panel = describe(root, "section", "rv-memory-panel");
    panel.setAttribute("aria-label", "Memory");
    const title = describe(panel, "strong", "rv-memory-title");
    const status = describe(panel, "p", "rv-memory-status");
    status.setAttribute("role", "status");
    const clipStatus = describe(panel, "p", "rv-memory-status");
    const actions = describe(panel, "div", "rv-memory-actions");
    const back = button(actions, "", "Back to room");
    const prev = button(actions, "", "Previous frame");
    const next = button(actions, "", "Next frame");
    const play = button(actions, "", "Play clip");
    const hold = button(actions, "", "Hold: today's room (shape only)");
    hold.setAttribute("aria-pressed", "false");
    const label = describe(actions, "label", "rv-opacity", "Photo opacity");
    const opacity = describe(label, "input", "", "");
    Object.assign(opacity, { type: "range", min: "0", max: "100", value: "100" });

    const controls = [dim, pictures, edgeCanvas, panel];
    const world = new THREE.Vector3();
    const first = new THREE.Vector3();
    const second = new THREE.Vector3();
    const imageSources = new Map();
    let memories = [];
    let entries = [];
    let edges = [];
    let base;
    let memory;
    let held = false;
    let loaded = false;
    let clipActive = false;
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
    listen(play, "click", toggleClip);

    function updateOpacity() {
        const alpha = (loaded || clipActive) && !held ? Number(opacity.value) / 100 : 0;
        pictures.style.opacity = clipActive ? String(alpha) : "1";
        if (!clipActive) photo.style.opacity = String(alpha);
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
        const url = new URL(item.thumb, base).href;
        // The app can fall back to the original URL when a thumbnail is missing.
        if (item.image && url === new URL(item.image, base).href) return;
        const img = describe(parent, "img", "rv-thumbnail");
        img.alt = "";
        img.loading = "lazy";
        img.src = url;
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
        resetPictures();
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
        resetPictures();
    }

    async function show(item, layout, focus, preview, timeline) {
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
        clipStatus.hidden = !timeline?.total;
        clipStatus.textContent = timeline ? `${timeline.frames.length} of ${timeline.total} frames placed` : "";
        play.hidden = !timeline || timeline.frames.length < 2;
        setClipPlaying(false);
        if (focus) back.focus({ preventScroll: true });
        const url = new URL(item.image, base).href;
        photo.alt = title.textContent;
        const decoded = await setPictureSource(photo, url, item);
        if (!decoded) {
            if (!clipActive && memory === item && sourceUrl(photo) === url) {
                status.textContent = "This memory photo could not be loaded.";
            }
            return false;
        }
        if (!clipActive && memory === item && sourceUrl(photo) === url) {
            if (imageSources.get(photo).approximate) status.textContent = approximatePhoto;
            loaded = true;
            updateOpacity();
            return true;
        }
        return false;
    }

    function sourceUrl(image) {
        return imageSources.get(image)?.url;
    }

    function clearPicture(image) {
        const source = imageSources.get(image);
        if (!source) return;
        imageSources.delete(image);
        image.removeAttribute("src");
        source.request?.abort();
        if (source.objectUrl) URL.revokeObjectURL(source.objectUrl);
    }

    function setPictureSource(image, url, item) {
        const existing = imageSources.get(image);
        if (existing?.url === url) return existing.decoded;
        clearPicture(image);
        const source = { url };
        imageSources.set(image, source);
        source.decoded = decodePicture(image, source, item);
        return source.decoded;
    }

    async function decodePicture(image, source, item) {
        try {
            let url = source.url;
            if (new URL(url).origin === location.origin) {
                // Keep the decoded image tied to a URL we can release on step-out.
                source.request = new AbortController();
                const response = await fetch(url, { signal: source.request.signal });
                if (!response.ok) return false;
                const bytes = await response.blob();
                if (imageSources.get(image) !== source) return false;
                source.objectUrl = url = URL.createObjectURL(bytes);
            }
            image.src = url;
            await image.decode();
            if (imageSources.get(image) !== source) return false;
            const aspect = image.naturalWidth / image.naturalHeight;
            source.approximate = Math.abs(aspect / item.placement.aspect - 1) > 0.01;
            if (source.approximate) console.warn("Memory photo proportions differ:", item.id);
            return true;
        } catch {
            return false;
        }
    }

    function sizePhoto({ left, top, width, height }) {
        positionPicture(photo, { left, top, width, height });
    }

    function positionPicture(element, { left, top, width, height }) {
        Object.assign(element.style, { left: left + "px", top: top + "px", width: width + "px", height: height + "px" });
    }

    function clearVideo() {
        video.hidden = true;
        if (!video.hasAttribute("src")) return;
        video.pause();
        video.removeAttribute("src");
        video.load();
    }

    function resetPictures() {
        clipActive = false;
        delete pictures.dataset.clip;
        photo.hidden = false;
        crossfade.hidden = true;
        for (const image of [photo, crossfade]) {
            clearPicture(image);
            image.style.opacity = "0";
        }
        clearVideo();
        updateOpacity();
    }

    function setClipPlaying(playing, finished = false) {
        play.textContent = playing ? "Pause clip" : finished ? "Replay clip" : "Play clip";
    }

    function showClip({ a, b, mix, aLayout, bLayout }) {
        if (!clipActive) {
            clipActive = true;
            pictures.dataset.clip = "";
            photo.alt = "";
            prev.hidden = next.hidden = true;
            status.textContent = "Room edges are approximate.";
        }
        const videoReady = video.hasAttribute("src") && !video.seeking && video.readyState >= 2;
        video.hidden = !videoReady;
        title.textContent = (mix >= 0.5 ? b : a).item.title || "Video frame";
        if (videoReady) {
            const width = THREE.MathUtils.lerp(aLayout.width, bLayout.width, mix);
            const height = THREE.MathUtils.lerp(aLayout.height, bLayout.height, mix);
            positionPicture(video, {
                width, height, left: aLayout.left + (aLayout.width - width) / 2,
                top: aLayout.top + (aLayout.height - height) / 2,
            });
            clearPicture(photo);
            clearPicture(crossfade);
        } else {
            const aUrl = new URL(a.item.image, base).href;
            const bUrl = new URL(b.item.image, base).href;
            // The previous upper image becomes the next lower image without decoding it again.
            const lower = sourceUrl(crossfade) === aUrl || (sourceUrl(photo) === bUrl && aUrl !== bUrl)
                ? crossfade : photo;
            const upper = lower === photo ? crossfade : photo;
            setPictureSource(lower, aUrl, a.item);
            if (aUrl !== bUrl) setPictureSource(upper, bUrl, b.item);
            else clearPicture(upper);
            status.textContent = imageSources.get(lower)?.approximate || (mix > 0 && imageSources.get(upper)?.approximate)
                ? approximatePhoto : "Room edges are approximate.";
            positionPicture(lower, aLayout);
            positionPicture(upper, bLayout);
            lower.style.zIndex = "0";
            upper.style.zIndex = "1";
            lower.style.opacity = "1";
            upper.style.opacity = aUrl !== bUrl ? String(mix) : "0";
        }
        photo.hidden = crossfade.hidden = videoReady;
        updateOpacity();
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

    return { setPackage, begin, show, hide, sizePhoto, draw, positionList, video, showClip, setClipPlaying, clearVideo,
        closeList: () => setList(false),
        hideMarkers: hidden => { markers.hidden = hidden; } };
}
