import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { clamp, fovTangent, frameMapping, introCaption, packageUrls, photoLayout, poseFromRowMajor,
    tangentFov, walkStart } from "./roommath.js";
import { canStepInto, memoryView } from "./memory-view.js";
import { clipSample, clipTimeline } from "./clip-math.js";
import { roomAnnotations } from "./room-annotations.js";
import { versionView } from "./version-view.js";
import { button, describe } from "./viewer-dom.js";
import { validateRoomPackage } from "./room-package.js";
import { memoryTraces } from "./memory-traces.js";
import { settleDecision, smoothstep, traceConfig } from "./trace-math.js";
import { roomThings } from "./room-things.js";
import { matchThingNodes } from "./thing-matching.js";
import { thingReveal } from "./thing-reveal.js";

const walkKeys = new Map([
    ["w", [0, -1]], ["a", [-1, 0]], ["s", [0, 1]], ["d", [1, 0]],
    ["arrowup", [0, -1]], ["arrowleft", [-1, 0]],
    ["arrowdown", [0, 1]], ["arrowright", [1, 0]],
]);
const renderQuality = {
    slowFrameMs: 50,
    slowFrameCount: 8,
    idleMs: 350,
    walkScale: 0.65,
};
const cssUrl = new URL("./roomviewer.css", import.meta.url).href;

function disposeModel(model) {
    const resources = new Set();
    model.traverse(object => {
        if (object.geometry) resources.add(object.geometry);
        if (!object.material) return;
        for (const material of [object.material].flat()) {
            resources.add(material);
            for (const value of Object.values(material)) {
                if (value?.isTexture) resources.add(value);
            }
        }
    });
    for (const resource of resources) resource.dispose();
}

function surfaceMeshes(shell, surfaces) {
    // Keep duplicate node names addressable even if GLTFLoader adds a suffix.
    const nodes = new Map();
    shell.traverse(object => {
        const name = object.userData.name || object.name;
        if (name && !nodes.has(name)) nodes.set(name, object);
    });
    const originals = new Set();
    const records = surfaces.flatMap(surface => {
        const node = nodes.get(surface.mesh_name);
        if (!node) return [];
        const materials = [];
        node.traverse(mesh => {
            if (!mesh.isMesh) return;
            const ownMaterial = original => {
                originals.add(original);
                const material = original.clone();
                material.side = THREE.DoubleSide;
                if (surface.status === "guessed") material.color?.lerp(new THREE.Color("#bc8a55"), 0.85);
                materials.push({ material, opacity: material.opacity,
                    transparent: material.transparent, depthWrite: material.depthWrite });
                return material;
            };
            // GLTFLoader can share a material across several walls.
            mesh.material = Array.isArray(mesh.material)
                ? mesh.material.map(ownMaterial) : ownMaterial(mesh.material);
        });
        const [a, b, c] = surface.polygon.map(point => new THREE.Vector3(...point));
        const plane = a && b && c ? new THREE.Plane().setFromCoplanarPoints(a, b, c) : null;
        return [{ surface, node, materials, plane }];
    });
    shell.traverse(object => {
        for (const material of [object.material].flat()) originals.delete(material);
    });
    for (const material of originals) material.dispose();
    return records;
}

function createScene() {
    const scene = new THREE.Scene();
    scene.background = new THREE.Color("#222b37");
    scene.add(new THREE.HemisphereLight(0xffffff, 0xcccccc, 2.1));
    const light = new THREE.DirectionalLight(0xffffff, 0.65);
    light.position.set(-3, 7, 4);
    scene.add(light);
    return scene;
}

function updateSurfaces(pkg, camera, overview) {
    for (const { surface, node, materials, plane } of pkg.surfaces) {
        node.visible = !overview || surface.kind !== "ceiling";
        const nearWall = overview && surface.kind === "wall" && plane
            && plane.distanceToPoint(pkg.target) * plane.distanceToPoint(camera.position) < -0.0001;
        for (const state of materials) {
            state.material.opacity = nearWall ? state.opacity * 0.15 : state.opacity;
            state.material.transparent = Boolean(nearWall || state.transparent);
            state.material.depthWrite = !nearWall && state.depthWrite;
        }
    }
}

function viewMapping(from, to) {
    const mapping = frameMapping(from.room.frame, to.room.frame);
    if (!mapping) return null;
    const matrix = new THREE.Matrix4().set(...mapping);
    const rotation = new THREE.Quaternion();
    const scale = new THREE.Vector3();
    matrix.decompose(new THREE.Vector3(), rotation, scale);
    return { matrix, rotation, scale: scale.x };
}

async function loadPackage(urls, signal) {
    const response = await fetch(urls.roomJsonUrl, { signal });
    if (!response.ok) throw new Error("Room manifest returned HTTP " + response.status);
    const room = validateRoomPackage(await response.json(), urls.packageBaseUrl);
    const loader = new GLTFLoader();
    const paths = [room.shell.file, room.things_file].filter(Boolean);
    const built = room.things.filter(thing => thing.kind === "mesh" && thing.status === "built" && thing.file);
    const results = await Promise.allSettled([...paths, ...built.map(thing => thing.file)].map(path => Promise.resolve().then(() =>
        loader.loadAsync(new URL(path, urls.packageBaseUrl).href))));
    const model = new THREE.Group();
    for (const result of results.slice(0, paths.length)) {
        if (result.status === "fulfilled") model.add(result.value.scene);
    }
    const failure = results.slice(0, paths.length).find(result => result.status === "rejected");
    const otherResults = results.slice(paths.length);
    if (failure || signal.aborted) {
        for (const result of otherResults) {
            if (result.status === "fulfilled") model.add(result.value.scene);
        }
        disposeModel(model);
        throw failure?.reason ?? signal.reason;
    }
    try {
        const aggregate = model.children[1];
        const thingsModel = new THREE.Group();
        model.add(thingsModel);
        const oldNodes = new Map(matchThingNodes(built, aggregate).map(({ thing, node }) => [thing.id, node]));
        const builtThings = new Map();
        for (const [index, thing] of built.entries()) {
            const result = otherResults[index];
            const builtModel = result.value?.scene;
            const node = matchThingNodes([thing], builtModel)[0]?.node;
            const box = node && new THREE.Box3().setFromObject(node);
            if (!box || box.isEmpty()) {
                if (builtModel) disposeModel(builtModel);
                console.warn("Built thing could not be loaded:", thing.id);
                continue;
            }
            thingsModel.add(builtModel);
            const oldNode = oldNodes.get(thing.id);
            const standIn = oldNode && new THREE.Box3().setFromObject(oldNode);
            if (oldNode) oldNode.visible = false;
            builtThings.set(thing.id, { thing, node, box, standIn });
        }
        if (aggregate) thingsModel.add(aggregate);
        const baseMeshes = [];
        model.traverseVisible(object => { if (object.isMesh && object.geometry.attributes.normal) baseMeshes.push(object); });
        return { room, model, baseMeshes, thingsModel, builtThings,
            surfaces: surfaceMeshes(model.children[0], room.surfaces), urls,
            target: new THREE.Vector3(...room.start_view.target) };
    } catch (error) {
        disposeModel(model);
        throw error;
    }
}

export function mountRoomViewer(element, {
    roomJsonUrl, packageBaseUrl, onMemoryOpen, onVersionChange, versionsUrl, versions: versionOptions = [],
    memoryId, thingId, playIntro = true,
} = {}) {
    const query = new URLSearchParams(window.location.search);
    thingId ??= query.get("thing");
    const present = query.get("present") === "1";
    if (!Array.from(document.styleSheets).some(sheet => sheet.href === cssUrl)
        && !document.querySelector('link[data-room-viewer]')) {
        const link = document.createElement("link");
        link.rel = "stylesheet";
        link.href = cssUrl;
        link.dataset.roomViewer = "";
        document.head.append(link);
    }
    const root = describe(present ? document.body : element, "div", "room-viewer", "");
    root.classList.toggle("rv-presentation", present);
    root.tabIndex = 0;
    root.setAttribute("role", "region");
    root.setAttribute("aria-label", "3D room viewer");
    const message = describe(root, "p", "rv-message", "Loading room…");
    message.setAttribute("role", "status");
    const builtCaption = describe(root, "div", "rv-built-caption");
    const canvas = describe(root, "canvas", "rv-canvas", "");
    canvas.setAttribute("aria-label", "3D room");
    canvas.hidden = true;
    let renderer;
    try {
        // The projector switches framebuffers within a frame. Keep the canvas framebuffer single-sampled.
        const context = canvas.getContext("webgl2", { antialias: false });
        if (!context) throw new Error("WebGL 2 unavailable");
        renderer = new THREE.WebGLRenderer({ canvas, context });
    } catch {
        message.textContent = "The 3D room needs WebGL 2. Try a browser or device with 3D graphics enabled.";
        root.dataset.state = "no-webgl";
        return { ready: Promise.resolve(false), openMemory: () => false, setVersion: async () => false,
            compareVersion: async () => false, closeComparison: () => {}, dispose: () => root.remove() };
    }

    const toolbar = describe(root, "div", "rv-toolbar", "");
    const modeButton = button(toolbar, "", "Walk");
    const helpButton = button(toolbar, "rv-help-button", "?");
    helpButton.setAttribute("aria-label", "Viewer controls");
    helpButton.setAttribute("aria-expanded", "false");
    const help = describe(toolbar, "div", "rv-help");
    describe(help, "p", "", "Drag to orbit in Overview. Scroll or pinch to zoom. Drag with two fingers to pan.");
    describe(help, "p", "", "In Walk, use WASD or the arrow keys to move. Drag to look around.");
    describe(help, "p", "", "Press M to switch modes. Press Esc to close a photo or these controls.");
    const introPanel = describe(root, "div", "rv-intro");
    const caption = describe(introPanel, "p", "");
    const skipButton = button(introPanel, "", "Skip intro");
    help.hidden = toolbar.hidden = introPanel.hidden = true;

    const scene = createScene();

    const camera = new THREE.PerspectiveCamera(47, 1, 0.025, 200);
    const comparisonCamera = camera.clone();
    const orbit = new OrbitControls(camera, canvas);
    orbit.enabled = false;
    orbit.enablePan = false;
    orbit.minDistance = 0.35;
    orbit.maxPolarAngle = Math.PI * 0.49;
    orbit.addEventListener("change", invalidate);

    const lifetime = new AbortController();
    const keys = new Set();
    const pointers = new Map();
    const angles = new THREE.Euler(0, 0, 0, "YXZ");
    const direction = new THREE.Vector3();
    let active;
    let loading;
    let comparison;
    let comparisonLoading;
    let mode = "overview";
    let walkFov = 62;
    let width = 1;
    let height = 1;
    let frame = 0;
    let previousTime = 0;
    let lastPaint;
    let slowFrames = 0;
    let renderScale = 1;
    let fullQualityTimer;
    let disposed = false;
    let step;
    let clipPlayback;
    let savedView;
    let intro;
    let guide;
    let preferredMemory;
    let lastSettledSpot;
    let settleTimer;
    let heightRelease;
    let lastWalkInput = performance.now();
    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
    const memories = memoryView(root, toolbar, listen, { open: openMemory, close: closeMemory, toggleClip });
    const traces = memoryTraces(root, renderer, listen, {
        open: openMemory, arrive: guideToMemory, invalidate, reducedMotion,
    });
    let picturePress;
    let hover;
    let reveal;
    const versions = versionView(toolbar, listen, { setVersion, compareVersion, closeComparison });
    versions.addVersions(versionOptions);

    function invalidate() {
        if (!frame && !disposed) frame = requestAnimationFrame(draw);
    }

    function draw(time) {
        frame = 0;
        const seconds = previousTime ? Math.min((time - previousTime) / 1000, 0.05) : 0;
        previousTime = time;
        if (!active) return;
        adjustRenderQuality(time);
        if (clipPlayback?.running) {
            advanceClip(time);
        } else if (step) {
            animateStep(time);
        } else if (reveal) {
            if (reveal.draw(time)) invalidate();
            else stopReveal("complete");
        } else if (intro) {
            animateIntro(time);
        } else if (guide) {
            animateGuide(time);
        } else if (mode === "walk" && keys.size) {
            direction.set(0, 0, 0);
            for (const key of keys) {
                const [x, z] = walkKeys.get(key);
                direction.x += x;
                direction.z += z;
            }
            moveWalk(direction.normalize(), 2 * seconds);
            invalidate();
        } else {
            previousTime = 0;
        }
        if (heightRelease && !step) advanceHeight(time);
        renderViews(time);
        considerSettling(time);
    }

    function panes() {
        if (!comparison) return [{ x: 0, y: 0, width, height }];
        if (width < 620) {
            const half = Math.floor(height / 2);
            return [{ x: 0, y: 0, width, height: half }, { x: 0, y: half, width, height: height - half }];
        }
        const half = Math.floor(width / 2);
        return [{ x: 0, y: 0, width: half, height }, { x: half, y: 0, width: width - half, height }];
    }

    function renderPane(pkg, roomScene, view, pane, second = false) {
        const { x, y, width: paneWidth, height: paneHeight } = pane;
        if (comparison) {
            renderer.setViewport(x, height - y - paneHeight, paneWidth, paneHeight);
            renderer.setScissor(x, height - y - paneHeight, paneWidth, paneHeight);
        }
        updateSurfaces(pkg, view, mode === "overview" && !step);
        pkg.annotations.prepare(Boolean(step));
        renderer.render(roomScene, view);
        pkg.annotations.draw(view, pane, { compared: Boolean(comparison), second, stacked: y > 0,
            stepped: Boolean(step) });
    }

    function renderViews(time) {
        const [primary, secondary] = panes();
        traces.prepare(camera, width, height, !step && !comparison && !reveal, mode === "walk", time, preferredMemory);
        active.thingView.pick(camera, !step && !comparison && !reveal ? hover : undefined, width, height);
        if (!comparison) {
            renderPane(active, scene, camera, primary);
            traces.draw(camera);
            memories.draw(camera, width, height);
            return;
        }
        const { pkg, scene: otherScene, mapping } = comparison;
        comparisonCamera.copy(camera);
        comparisonCamera.position.applyMatrix4(mapping.matrix);
        comparisonCamera.quaternion.premultiply(mapping.rotation);
        comparisonCamera.near *= mapping.scale;
        comparisonCamera.far *= mapping.scale;
        comparisonCamera.updateProjectionMatrix();
        renderer.setScissorTest(true);
        renderPane(active, scene, camera, primary);
        renderPane(pkg, otherScene, comparisonCamera, secondary, true);
        renderer.setScissorTest(false);
        renderer.setViewport(0, 0, width, height);
    }

    function lens() {
        const [pane] = panes();
        camera.aspect = pane.width / pane.height;
        if (clipPlayback) {
            drawClipFrame();
        } else if (step) {
            step.layout = photoLayout(step.item.placement.vfov_deg, step.item.placement.aspect, width, height);
            memories.sizePhoto(step.layout);
            camera.fov = tangentFov(THREE.MathUtils.lerp(step.startTangent, step.layout.tangent, step.progress));
        } else {
            const overviewTangent = Math.max(fovTangent(47), fovTangent(56) / camera.aspect);
            camera.fov = mode === "walk" ? walkFov : tangentFov(overviewTangent);
        }
        camera.updateProjectionMatrix();
        invalidate();
    }

    function resize() {
        const rect = canvas.getBoundingClientRect();
        if (!rect.width || !rect.height) return;
        width = Math.max(rect.width, 1);
        height = Math.max(rect.height, 1);
        resizeRenderer();
        memories.positionList();
        lens();
    }

    function resizeRenderer() {
        const pixelRatio = Math.min(window.devicePixelRatio || 1, 2) * renderScale;
        if (renderer.getPixelRatio() !== pixelRatio) renderer.setPixelRatio(pixelRatio);
        renderer.setSize(width, height, false);
    }

    function restoreRenderQuality() {
        clearTimeout(fullQualityTimer);
        fullQualityTimer = undefined;
        slowFrames = 0;
        lastPaint = undefined;
        if (renderScale === 1) return;
        renderScale = 1;
        resizeRenderer();
        invalidate();
    }

    function adjustRenderQuality(time) {
        if (mode !== "walk" || step || comparison) {
            restoreRenderQuality();
            return;
        }
        const elapsed = time - (lastPaint ?? time);
        lastPaint = time;
        if (elapsed > renderQuality.slowFrameMs && elapsed < renderQuality.idleMs) {
            slowFrames++;
        } else {
            slowFrames = 0;
        }
        if (renderScale === 1 && slowFrames >= renderQuality.slowFrameCount) {
            // Reduce only the framebuffer resolution while the hardware struggles to keep up.
            renderScale = renderQuality.walkScale;
            resizeRenderer();
        }
        if (renderScale < 1) {
            clearTimeout(fullQualityTimer);
            fullQualityTimer = setTimeout(restoreRenderQuality, renderQuality.idleMs);
        }
    }

    function selectMode(next) {
        if (!active) return;
        resetArrival();
        mode = next;
        keys.clear();
        pointers.clear();
        const room = active.room;
        orbit.enabled = mode === "overview";
        camera.near = 0.025;
        camera.far = 200;
        camera.zoom = 1;
        if (mode === "overview") {
            camera.position.fromArray(room.start_view.position);
            orbit.target.copy(active.target);
            orbit.update();
        } else {
            walkFov = 62;
            camera.position.fromArray(walkStart(room));
            const focus = new THREE.Vector3(...room.start_view.position);
            focus.y = camera.position.y;
            if (focus.distanceToSquared(camera.position) < 0.001) focus.z -= 1;
            camera.lookAt(focus);
            angles.setFromQuaternion(camera.quaternion);
        }
        root.dataset.mode = mode;
        modeButton.textContent = mode === "overview" ? "Walk" : "Overview";
        lens();
    }

    function guideToMemory(memory, duration = traceConfig.glideMs, focus = true) {
        if (!active || disposed || step || comparison) return false;
        stopIntro();
        const from = camera.position.clone();
        const fromRotation = camera.quaternion.clone();
        if (mode !== "walk") selectMode("walk");
        cancelGuide();
        heightRelease = undefined;
        keys.clear();
        pointers.clear();
        camera.position.copy(from);
        camera.quaternion.copy(fromRotation);
        guide = {
            memory, from, fromRotation,
            to: new THREE.Vector3(...memory.position), toRotation: new THREE.Quaternion(...memory.quaternion),
            start: performance.now(), duration: reducedMotion.matches ? 0 : duration,
        };
        root.dataset.memoryArrival = "moving";
        if (focus) root.focus({ preventScroll: true });
        invalidate();
        return true;
    }

    function animateGuide(time) {
        const progress = guide.duration ? clamp((time - guide.start) / guide.duration, 0, 1) : 1;
        const ease = smoothstep(0, 1, progress);
        camera.position.lerpVectors(guide.from, guide.to, ease);
        camera.quaternion.slerpQuaternions(guide.fromRotation, guide.toRotation, ease);
        angles.setFromQuaternion(camera.quaternion);
        if (progress < 1) {
            invalidate();
            return;
        }
        preferredMemory = guide.memory;
        lastSettledSpot = preferredMemory.spot;
        root.dataset.memoryArrival = "settled";
        guide = undefined;
    }

    function cancelGuide() {
        guide = preferredMemory = undefined;
        clearTimeout(settleTimer);
        settleTimer = undefined;
        delete root.dataset.memoryArrival;
    }

    function resetArrival() {
        cancelGuide();
        heightRelease = lastSettledSpot = undefined;
        lastWalkInput = performance.now();
    }

    function noteWalkActivity() {
        lastWalkInput = performance.now();
        const returning = guide || preferredMemory;
        cancelGuide();
        if (returning && camera.position.y !== active.room.eye_height) {
            heightRelease = { from: camera.position.y, start: lastWalkInput };
        }
        invalidate();
    }

    function advanceHeight(time) {
        const t = reducedMotion.matches ? 1 : clamp((time - heightRelease.start) / traceConfig.releaseHeightMs, 0, 1);
        camera.position.y = THREE.MathUtils.lerp(heightRelease.from, active.room.eye_height, smoothstep(0, 1, t));
        if (t === 1) heightRelease = undefined;
        else invalidate();
    }

    function considerSettling(time) {
        if (!active || comparison || step || intro || guide || heightRelease || mode !== "walk"
            || keys.size || pointers.size) return;
        const { locked, memory, delay } = settleDecision(traces.active(), camera.position.toArray(),
            lastSettledSpot, time - lastWalkInput);
        lastSettledSpot = locked;
        if (!memory) return;
        if (delay === 0) {
            guideToMemory(memory, traceConfig.settleMs, false);
        } else if (!settleTimer) {
            settleTimer = setTimeout(() => {
                settleTimer = undefined;
                invalidate();
            }, delay);
        }
    }

    function startIntro() {
        if (!playIntro || reducedMotion.matches) return;
        const item = active.room.memories.find(memory => memory.kind === "photo" && canStepInto(memory)
            && memory.placement.status === "placed");
        const position = camera.position.clone();
        const rotation = camera.quaternion.clone();
        const high = position.clone().sub(active.target).multiplyScalar(1.35).add(active.target);
        high.y += Math.max(0.6, position.distanceTo(active.target) * 0.2);
        camera.position.copy(high);
        camera.lookAt(active.target);
        intro = { stage: "fly-in", item, start: performance.now(), duration: 2000,
            from: high, fromQ: camera.quaternion.clone(), to: position, toQ: rotation };
        orbit.enabled = false;
        root.dataset.intro = intro.stage;
        caption.textContent = introCaption(active.room, Boolean(item));
        introPanel.hidden = false;
        invalidate();
    }

    function stopIntro() {
        if (!intro) return;
        const current = intro;
        intro = undefined;
        clearTimeout(current.timer);
        introPanel.hidden = true;
        delete root.dataset.intro;
        if (current.stage === "photo") {
            closeMemory({ restoreFocus: false });
        } else {
            camera.position.copy(current.to);
            camera.quaternion.copy(current.toQ);
            orbit.enabled = mode === "overview";
            lens();
        }
    }

    function stopReveal(state = "complete") {
        if (!reveal) return;
        reveal.dispose();
        reveal = undefined;
        orbit.enabled = mode === "overview";
        root.dataset.thingReveal = state;
        invalidate();
    }

    function startReveal(entry) {
        if (reducedMotion.matches) {
            root.dataset.thingReveal = "complete";
            return;
        }
        orbit.enabled = false;
        reveal = thingReveal(active.model, entry, camera, orbit.target, phase => {
            if (root.dataset.thingReveal !== phase) root.dataset.thingReveal = phase;
        });
        invalidate();
    }

    function animateIntro(time) {
        const t = clamp((time - intro.start) / intro.duration, 0, 1);
        const ease = t * t * (3 - 2 * t);
        camera.position.lerpVectors(intro.from, intro.to, ease);
        camera.quaternion.slerpQuaternions(intro.fromQ, intro.toQ, ease);
        if (intro.stage === "return") {
            camera.fov = tangentFov(THREE.MathUtils.lerp(intro.fromTangent, intro.toTangent, ease));
            camera.updateProjectionMatrix();
        }
        if (t < 1) {
            invalidate();
            return;
        }
        if (intro.stage !== "fly-in" || !intro.item) {
            stopIntro();
            return;
        }
        if (!openMemory(intro.item.id, { preview: true })) {
            stopIntro();
            return;
        }
        intro.stage = "photo";
        root.dataset.intro = intro.stage;
    }

    function backFromPreview() {
        const from = camera.position.clone();
        const fromQ = camera.quaternion.clone();
        const fromTangent = fovTangent(camera.fov);
        closeMemory({ restoreFocus: false });
        intro = { stage: "return", start: performance.now(), duration: 700, from, fromQ, fromTangent,
            to: camera.position.clone(), toQ: camera.quaternion.clone(), toTangent: fovTangent(camera.fov) };
        root.dataset.intro = intro.stage;
        orbit.enabled = false;
        camera.position.copy(from);
        camera.quaternion.copy(fromQ);
        invalidate();
    }

    function openMemory(id, { preview = false } = {}) {
        stopReveal();
        if (!preview) stopIntro();
        const item = active?.room.memories.find(memory => memory.id === id);
        if (!item || !canStepInto(item)) return false;
        if (step?.item === item && !clipPlayback) return true;
        if (guide) cancelGuide();
        heightRelease = undefined;
        clearTimeout(settleTimer);
        settleTimer = undefined;
        let pose;
        try {
            pose = poseFromRowMajor(item.placement.world_from_cam_gl);
        } catch (error) {
            message.textContent = "This memory pose could not be opened. " + error.message;
            message.hidden = false;
            return false;
        }
        closeComparison();
        clipPlayback = undefined;
        if (!step) {
            savedView = { position: camera.position.clone(), quaternion: camera.quaternion.clone(),
                zoom: camera.zoom, focus: document.activeElement };
        }
        step = {
            item, preview, timeline: item.clip && clipTimeline(active.room.memories, item.clip.id),
            from: camera.position.clone(), rotation: camera.quaternion.clone(),
            position: new THREE.Vector3(...pose.position), quaternion: new THREE.Quaternion(...pose.quaternion),
            startTangent: fovTangent(camera.fov) / camera.zoom,
            start: performance.now(), duration: reducedMotion.matches ? 0 : 1000, progress: 0,
        };
        camera.zoom = 1;
        keys.clear();
        pointers.clear();
        orbit.enabled = false;
        setHelp(false);
        toolbar.hidden = true;
        message.hidden = true;
        root.dataset.memory = "opening";
        if (!preview) root.focus({ preventScroll: true });
        memories.begin(item);
        lens();
        return true;
    }

    function animateStep(time) {
        if (step.progress >= 1) return;
        const t = step.duration ? clamp((time - step.start) / step.duration, 0, 1) : 1;
        step.progress = t * t * (3 - 2 * t);
        camera.position.lerpVectors(step.from, step.position, step.progress);
        camera.quaternion.slerpQuaternions(step.rotation, step.quaternion, step.progress);
        camera.fov = tangentFov(THREE.MathUtils.lerp(step.startTangent, step.layout.tangent, step.progress));
        camera.updateProjectionMatrix();
        if (t < 1) {
            invalidate();
            return;
        }
        const arrived = step;
        root.dataset.memory = arrived.item.id;
        const photo = memories.show(arrived.item, arrived.layout,
            !arrived.preview && root.contains(document.activeElement), arrived.preview, arrived.timeline);
        if (!arrived.preview) {
            onMemoryOpen?.(arrived.item.id);
            return;
        }
        const opening = intro;
        opening.timer = setTimeout(backFromPreview, 5000);
        photo.then(loaded => {
            if (intro !== opening) return;
            clearTimeout(opening.timer);
            opening.timer = setTimeout(backFromPreview, loaded ? 2000 : 0);
        });
    }

    function toggleClip() {
        const frames = step?.timeline?.frames;
        if (!frames || frames.length < 2 || step.progress < 1) return;
        const video = memories.video;
        if (clipPlayback?.running) {
            clipPlayback.running = false;
            video.pause();
            memories.setClipPlaying(false);
            return;
        }
        if (!clipPlayback) {
            const parent = active.room.memories.find(item =>
                item.kind === "video" && String(item.id) === String(step.item.clip.id));
            clipPlayback = {
                frames, time: frames[0].time, end: frames.at(-1).time,
                url: parent?.video && new URL(parent.video, active.urls.packageBaseUrl).href,
            };
        }
        const session = clipPlayback;
        if (session.time >= session.end) session.time = frames[0].time;
        session.running = true;
        session.startedAt = performance.now() - session.time * 1000;
        if (session.url) {
            if (video.src !== session.url) video.src = session.url;
            video.currentTime = session.time;
            const request = video.play();
            session.playRequest = request;
            request.catch(() => {
                if (clipPlayback === session && session.running && session.playRequest === request) {
                    fallbackToStills(session, performance.now());
                    invalidate();
                }
            });
        }
        memories.setClipPlaying(true);
        invalidate();
    }

    function fallbackToStills(session, now) {
        session.url = undefined;
        session.startedAt = now - session.time * 1000;
        memories.clearVideo();
    }

    function advanceClip(now) {
        const session = clipPlayback;
        const video = memories.video;
        if (session.url) {
            if (video.error || (video.ended && video.currentTime < session.end)) {
                fallbackToStills(session, now);
            } else if (!video.seeking) {
                session.time = Math.max(session.frames[0].time, video.currentTime);
            }
        }
        if (!session.url) session.time = Math.max(session.time, (now - session.startedAt) / 1000);
        session.time = Math.min(session.time, session.end);
        drawClipFrame();
        if (session.time >= session.end) {
            session.running = false;
            video.pause();
            memories.setClipPlaying(false, true);
        } else {
            invalidate();
        }
    }

    function drawClipFrame() {
        const sample = clipSample(clipPlayback.frames, clipPlayback.time, width, height);
        camera.position.fromArray(sample.position);
        camera.quaternion.fromArray(sample.quaternion);
        camera.fov = tangentFov(sample.tangent);
        camera.updateProjectionMatrix();
        memories.showClip(sample);
        root.dataset.memory = (sample.mix >= 0.5 ? sample.b : sample.a).item.id;
    }

    function closeMemory({ restoreFocus = true } = {}) {
        if (!step) return;
        step = undefined;
        clipPlayback = undefined;
        delete root.dataset.memory;
        camera.position.copy(savedView.position);
        camera.quaternion.copy(savedView.quaternion);
        camera.zoom = savedView.zoom;
        orbit.enabled = mode === "overview";
        toolbar.hidden = false;
        memories.hide();
        if (restoreFocus && root.contains(document.activeElement)) {
            const focus = savedView.focus?.isConnected ? savedView.focus : root;
            focus.focus({ preventScroll: true });
        }
        savedView = undefined;
        lastWalkInput = performance.now();
        lens();
    }

    function toggleMode() {
        stopReveal();
        stopIntro();
        selectMode(mode === "overview" ? "walk" : "overview");
    }

    function setHelp(visible) {
        help.hidden = !visible;
        helpButton.setAttribute("aria-expanded", String(visible));
    }

    function listen(node, type, handler, options = {}) {
        node.addEventListener(type, handler, { ...options, signal: lifetime.signal });
    }

    listen(modeButton, "click", toggleMode);
    listen(helpButton, "click", () => setHelp(help.hidden));
    listen(skipButton, "click", stopIntro);
    for (const type of ["pointerdown", "wheel", "keydown"]) {
        listen(window, type, () => { stopIntro(); stopReveal(); }, { capture: true, passive: true });
    }
    listen(reducedMotion, "change", event => {
        if (event.matches) { stopIntro(); stopReveal(); }
    });
    listen(root, "keydown", event => {
        if (event.defaultPrevented || event.altKey || event.ctrlKey || event.metaKey) return;
        const key = event.key.toLowerCase();
        if (step) {
            if (key === "escape") {
                event.preventDefault();
                closeMemory();
            }
            return;
        }
        if (event.target.matches?.("input, select, textarea, [contenteditable]")) return;
        if (mode === "walk" && !comparison) noteWalkActivity();
        if (key === "?" || (key === "escape" && !help.hidden)) {
            event.preventDefault();
            if (!event.repeat) setHelp(help.hidden);
            helpButton.focus({ preventScroll: true });
            return;
        }
        if (key === "m" && !event.repeat) toggleMode();
        if (mode !== "walk" || !walkKeys.has(key)) return;
        event.preventDefault();
        keys.add(key);
        invalidate();
    });
    listen(window, "keyup", event => {
        if (keys.delete(event.key.toLowerCase())) noteWalkActivity();
    });
    listen(window, "blur", () => { keys.clear(); pointers.clear(); });
    listen(root, "focusout", event => {
        if (!root.contains(event.relatedTarget)) keys.clear();
    });
    listen(canvas, "pointerdown", event => {
        if (step) return;
        if (mode === "walk" && !comparison && event.isPrimary && event.button === 0) {
            picturePress = [event.pointerId, event.clientX, event.clientY];
        }
        orbit.enablePan = event.pointerType === "touch";
        root.focus({ preventScroll: true });
        if (mode !== "walk" || event.button !== 0) return;
        canvas.setPointerCapture(event.pointerId);
        pointers.set(event.pointerId, [event.clientX, event.clientY]);
    }, { capture: true });
    listen(canvas, "pointermove", event => {
        if (active?.thingView.count && (event.pointerType === "mouse" || event.pointerType === "pen")) {
            const rect = canvas.getBoundingClientRect();
            hover = event.buttons ? undefined : { x: event.clientX - rect.left, y: event.clientY - rect.top };
            invalidate();
        }
        if (picturePress?.[0] === event.pointerId
            && Math.hypot(event.clientX - picturePress[1], event.clientY - picturePress[2]) > traceConfig.clickSlop) {
            picturePress = undefined;
        }
        const point = pointers.get(event.pointerId);
        if (!point) return;
        const next = [event.clientX, event.clientY];
        const dx = next[0] - point[0];
        const dy = next[1] - point[1];
        if (dx || dy) noteWalkActivity();
        pointers.set(event.pointerId, next);
        if (pointers.size === 1) {
            angles.y -= dx * 0.004;
            angles.x = clamp(angles.x - dy * 0.004, -1.5, 1.5);
            camera.quaternion.setFromEuler(angles);
            invalidate();
        } else if (pointers.size === 2) {
            const other = [...pointers.entries()].find(([id]) => id !== event.pointerId)[1];
            const before = Math.hypot(point[0] - other[0], point[1] - other[1]);
            const after = Math.hypot(next[0] - other[0], next[1] - other[1]);
            direction.set(-dx, 0, -dy);
            moveWalk(direction, 2 * fovTangent(walkFov) / height);
            if (before > 0 && after > 0) zoomWalk(Math.log(before / after));
            else invalidate();
        }
    });
    listen(canvas, "lostpointercapture", event => {
        if (pointers.delete(event.pointerId)) {
            lastWalkInput = performance.now();
            invalidate();
        }
    });
    listen(canvas, "wheel", event => {
        if (step) {
            event.preventDefault();
            return;
        }
        if (mode !== "walk") return;
        event.preventDefault();
        if (event.deltaY && !comparison) noteWalkActivity();
        const units = event.deltaMode === 1 ? 16 : event.deltaMode === 2 ? height : 1;
        zoomWalk(event.deltaY * units * 0.001);
    }, { passive: false });
    listen(canvas, "pointerup", event => {
        if (picturePress?.[0] !== event.pointerId) return;
        picturePress = undefined;
        const rect = canvas.getBoundingClientRect();
        traces.click(camera, 2 * (event.clientX - rect.left) / rect.width - 1,
            1 - 2 * (event.clientY - rect.top) / rect.height);
    });
    listen(canvas, "pointercancel", () => { picturePress = undefined; });
    listen(canvas, "pointerleave", () => {
        if (!hover) return;
        hover = undefined;
        invalidate();
    });

    function zoomWalk(amount) {
        walkFov = clamp(walkFov * Math.exp(amount), 25, 100);
        lens();
    }

    function moveWalk(delta, scale) {
        delta.applyAxisAngle(THREE.Object3D.DEFAULT_UP, angles.y);
        camera.position.addScaledVector(delta, scale);
        const { min, max } = active.room.bounds;
        camera.position.x = clamp(camera.position.x, min[0], max[0]);
        camera.position.z = clamp(camera.position.z, min[2], max[2]);
    }

    const observer = new ResizeObserver(resize);
    observer.observe(canvas);

    function removePackage(pkg) {
        pkg.model.removeFromParent();
        pkg.annotations?.dispose();
        pkg.thingView?.dispose();
        disposeModel(pkg.model);
    }

    function closeComparison() {
        comparisonLoading?.abort();
        comparisonLoading = undefined;
        if (!comparison) return;
        removePackage(comparison.pkg);
        comparison = undefined;
        delete root.dataset.comparing;
        versions.setComparing(false);
        lens();
    }

    async function compareVersion(nextRoom, nextBase) {
        if (!active || disposed || loading) return false;
        stopReveal();
        stopIntro();
        closeComparison();
        const request = new AbortController();
        comparisonLoading = request;
        message.hidden = true;
        try {
            const urls = packageUrls(document.baseURI, nextBase, nextRoom);
            if (urls.roomJsonUrl === active.urls.roomJsonUrl) return false;
            const pkg = await loadPackage(urls, request.signal);
            const mapping = viewMapping(active, pkg);
            if (!mapping) {
                removePackage(pkg);
                message.textContent = "These versions aren't lined up yet; switching only";
                message.hidden = false;
                return false;
            }
            closeMemory({ restoreFocus: false });
            resetArrival();
            const otherScene = createScene();
            otherScene.add(pkg.model);
            pkg.annotations = roomAnnotations(root, pkg);
            comparison = { pkg, scene: otherScene, mapping };
            root.dataset.comparing = "true";
            memories.closeList();
            versions.setComparing(true);
            lens();
            return true;
        } catch (error) {
            if (request.signal.aborted) return false;
            message.textContent = "This version could not be loaded. " + error.message;
            message.hidden = false;
            return false;
        } finally {
            if (comparisonLoading === request) comparisonLoading = undefined;
        }
    }

    async function setVersion(nextRoom, nextBase) {
        if (disposed) return false;
        stopReveal();
        stopIntro();
        closeComparison();
        loading?.abort();
        const request = new AbortController();
        loading = request;
        if (!active) message.textContent = "Loading room…";
        message.hidden = Boolean(active);
        let next;
        let previous;
        try {
            const urls = packageUrls(document.baseURI, nextBase, nextRoom);
            next = await loadPackage(urls, request.signal);
            closeMemory({ restoreFocus: false });
            resetArrival();
            previous = active;
            const mapping = previous && viewMapping(previous, next);
            next.annotations = roomAnnotations(root, next, builtCaption);
            next.thingView = roomThings(root, next);
            root.dataset.things = next.thingView.count;
            root.dataset.builtThings = next.builtThings.size;
            delete root.dataset.thingReveal;
            hover = undefined;
            traces.clear();
            if (previous) removePackage(previous);
            scene.add(next.model);
            active = next;
            memories.setPackage(next.room, next.urls.packageBaseUrl);
            traces.setPackage(next);
            versions.setActive(next);
            canvas.hidden = toolbar.hidden = false;
            message.hidden = true;
            if (mapping) {
                camera.position.applyMatrix4(mapping.matrix);
                camera.quaternion.premultiply(mapping.rotation);
                camera.near *= mapping.scale;
                camera.far *= mapping.scale;
                orbit.target.applyMatrix4(mapping.matrix);
                angles.setFromQuaternion(camera.quaternion);
                lens();
            } else {
                selectMode("overview");
            }
            root.dataset.state = "ready";
        } catch (error) {
            if (request.signal.aborted) return false;
            message.textContent = "This room could not be loaded. " + error.message;
            message.hidden = false;
            if (!active) root.dataset.state = "error";
            return false;
        } finally {
            if (loading === request) loading = undefined;
        }
        if (previous) {
            onVersionChange?.({ ...next.urls, room: next.room });
        } else {
            const arrival = memoryId && traces.find(String(memoryId));
            const builtThing = next.builtThings.get(thingId);
            if (builtThing) startReveal(builtThing);
            else if (arrival) guideToMemory(arrival);
            else startIntro();
        }
        return true;
    }

    function dispose() {
        disposed = true;
        loading?.abort();
        stopReveal();
        stopIntro();
        resetArrival();
        closeMemory({ restoreFocus: false });
        closeComparison();
        lifetime.abort();
        observer.disconnect();
        orbit.dispose();
        clearTimeout(fullQualityTimer);
        cancelAnimationFrame(frame);
        traces.clear();
        if (active) removePackage(active);
        renderer.dispose();
        root.remove();
    }

    const ready = setVersion(roomJsonUrl, packageBaseUrl);
    if (versionsUrl) {
        fetch(versionsUrl, { signal: lifetime.signal })
            .then(response => {
                if (!response.ok) throw new Error("HTTP " + response.status);
                return response.json();
            })
            .then(data => versions.addVersions(data.versions.filter(entry => entry.status === "ready")
                .map(entry => ({ label: entry.label, roomJsonUrl: entry.room_json, packageBaseUrl: entry.package_base }))))
            .catch(error => {
                if (!lifetime.signal.aborted) console.warn("Room versions could not be listed:", error);
            });
    }
    return { ready, openMemory, setVersion, compareVersion, closeComparison, dispose };
}
