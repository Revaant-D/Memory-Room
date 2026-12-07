import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { clamp, levelLabel, packageUrls, walkStart } from "./roommath.js";

const walkKeys = new Map([
    ["w", [0, -1]], ["a", [-1, 0]], ["s", [0, 1]], ["d", [1, 0]],
    ["arrowup", [0, -1]], ["arrowleft", [-1, 0]],
    ["arrowdown", [0, 1]], ["arrowright", [1, 0]],
]);
const cssUrl = new URL("./roomviewer.css", import.meta.url).href;

function describe(parent, tag, className, text) {
    const child = document.createElement(tag);
    child.className = className;
    child.textContent = text;
    parent.append(child);
    return child;
}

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
    return surfaces.flatMap(surface => {
        const node = nodes.get(surface.mesh_name);
        if (!node) return [];
        const materials = [];
        node.traverse(mesh => {
            if (!mesh.isMesh) return;
            const ownMaterial = original => {
                const material = original.clone();
                material.side = THREE.DoubleSide;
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
}

async function loadPackage(urls, signal) {
    const response = await fetch(urls.roomJsonUrl, { signal });
    if (!response.ok) throw new Error("Room manifest returned HTTP " + response.status);
    const room = await response.json();
    if (room.contract !== "room-package/1") throw new Error("Unsupported room package");
    const loader = new GLTFLoader();
    const paths = [room.shell.file, room.things_file].filter(Boolean);
    const results = await Promise.allSettled(paths.map(path =>
        loader.loadAsync(new URL(path, urls.packageBaseUrl).href)));
    const model = new THREE.Group();
    for (const result of results) {
        if (result.status === "fulfilled") model.add(result.value.scene);
    }
    const failure = results.find(result => result.status === "rejected");
    if (failure || signal.aborted) {
        disposeModel(model);
        throw failure?.reason ?? signal.reason;
    }
    return { room, model, surfaces: surfaceMeshes(model.children[0], room.surfaces), urls };
}

export function mountRoomViewer(element, { roomJsonUrl, packageBaseUrl, onMemoryOpen } = {}) {
    if (!Array.from(document.styleSheets).some(sheet => sheet.href === cssUrl)
        && !document.querySelector('link[data-room-viewer]')) {
        const link = document.createElement("link");
        link.rel = "stylesheet";
        link.href = cssUrl;
        link.dataset.roomViewer = "";
        document.head.append(link);
    }
    const root = describe(element, "div", "room-viewer", "");
    root.tabIndex = 0;
    root.setAttribute("role", "region");
    root.setAttribute("aria-label", "3D room viewer");
    const message = describe(root, "p", "rv-message", "Loading room…");
    message.setAttribute("role", "status");
    const canvas = describe(root, "canvas", "rv-canvas", "");
    canvas.setAttribute("aria-label", "3D room");
    canvas.hidden = true;
    let renderer;
    try {
        const context = canvas.getContext("webgl2", { antialias: true });
        if (!context) throw new Error("WebGL 2 unavailable");
        renderer = new THREE.WebGLRenderer({ canvas, context, antialias: true });
    } catch {
        message.textContent = "The 3D room needs WebGL 2. Try a browser or device with 3D graphics enabled.";
        return { openMemory: () => false, setVersion: async () => false, dispose: () => root.remove() };
    }

    const level = describe(root, "p", "rv-level", "");
    const help = describe(root, "p", "rv-help", "WASD or arrows to move · Drag to look · Scroll or pinch to zoom");
    const toolbar = describe(root, "div", "rv-toolbar", "");
    const modeButton = describe(toolbar, "button", "", "Walk");
    modeButton.type = "button";
    level.hidden = help.hidden = toolbar.hidden = true;

    const scene = new THREE.Scene();
    scene.background = new THREE.Color("#222b37");
    scene.add(new THREE.HemisphereLight(0xf1f6ff, 0x909096, 2.4));
    const light = new THREE.DirectionalLight(0xfff4e3, 2);
    light.position.set(-3, 7, 4);
    scene.add(light);

    const camera = new THREE.PerspectiveCamera(47, 1, 0.025, 200);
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
    const target = new THREE.Vector3();
    let active;
    let loading;
    let mode = "overview";
    let walkFov = 62;
    let width = 1;
    let height = 1;
    let frame = 0;
    let previousTime = 0;
    let disposed = false;

    function invalidate() {
        if (!frame && !disposed) frame = requestAnimationFrame(draw);
    }

    function draw(time) {
        frame = 0;
        const seconds = previousTime ? Math.min((time - previousTime) / 1000, 0.05) : 0;
        previousTime = time;
        if (!active) return;
        if (mode === "walk" && keys.size) {
            direction.set(0, 0, 0);
            for (const key of keys) {
                const [x, z] = walkKeys.get(key);
                direction.x += x;
                direction.z += z;
            }
            direction.normalize().applyAxisAngle(THREE.Object3D.DEFAULT_UP, angles.y);
            camera.position.addScaledVector(direction, 2 * seconds);
            const { min, max } = active.room.bounds;
            camera.position.x = clamp(camera.position.x, min[0], max[0]);
            camera.position.z = clamp(camera.position.z, min[2], max[2]);
            invalidate();
        } else {
            previousTime = 0;
        }
        updateSurfaces();
        renderer.render(scene, camera);
    }

    function updateSurfaces() {
        for (const { surface, node, materials, plane } of active.surfaces) {
            const overview = mode === "overview";
            node.visible = !overview || surface.kind !== "ceiling";
            const nearWall = overview && surface.kind === "wall" && plane
                && plane.distanceToPoint(target) * plane.distanceToPoint(camera.position) < -0.0001;
            for (const state of materials) {
                state.material.opacity = nearWall ? state.opacity * 0.15 : state.opacity;
                state.material.transparent = Boolean(nearWall || state.transparent);
                state.material.depthWrite = !nearWall && state.depthWrite;
            }
        }
    }

    function lens() {
        camera.aspect = width / height;
        const factor = Math.max(1, 1 / camera.aspect);
        camera.fov = mode === "walk" ? walkFov
            : THREE.MathUtils.radToDeg(2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(47 / 2)) * factor));
        camera.updateProjectionMatrix();
        invalidate();
    }

    function resize() {
        const rect = root.getBoundingClientRect();
        width = Math.max(rect.width, 1);
        height = Math.max(rect.height, 1);
        renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
        renderer.setSize(width, height, false);
        lens();
    }

    function selectMode(next) {
        if (!active) return;
        mode = next;
        keys.clear();
        pointers.clear();
        const room = active.room;
        target.fromArray(room.start_view.target);
        orbit.enabled = mode === "overview";
        if (mode === "overview") {
            camera.position.fromArray(room.start_view.position);
            orbit.target.copy(target);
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
        help.hidden = mode !== "walk";
        lens();
    }

    function toggleMode() {
        selectMode(mode === "overview" ? "walk" : "overview");
    }

    function listen(node, type, handler, options = {}) {
        node.addEventListener(type, handler, { ...options, signal: lifetime.signal });
    }

    listen(modeButton, "click", toggleMode);
    listen(root, "keydown", event => {
        if (event.altKey || event.ctrlKey || event.metaKey) return;
        const key = event.key.toLowerCase();
        if (key === "m" && !event.repeat) toggleMode();
        if (mode !== "walk" || !walkKeys.has(key)) return;
        event.preventDefault();
        keys.add(key);
        invalidate();
    });
    listen(window, "keyup", event => keys.delete(event.key.toLowerCase()));
    listen(window, "blur", () => { keys.clear(); pointers.clear(); });
    listen(root, "focusout", event => {
        if (!root.contains(event.relatedTarget)) keys.clear();
    });
    listen(canvas, "pointerdown", event => {
        root.focus({ preventScroll: true });
        if (mode !== "walk" || event.button !== 0) return;
        canvas.setPointerCapture(event.pointerId);
        pointers.set(event.pointerId, [event.clientX, event.clientY]);
    });
    listen(canvas, "pointermove", event => {
        const point = pointers.get(event.pointerId);
        if (!point) return;
        const next = [event.clientX, event.clientY];
        const dx = next[0] - point[0];
        const dy = next[1] - point[1];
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
            if (before > 0 && after > 0) zoomWalk(Math.log(before / after));
        }
    });
    listen(canvas, "lostpointercapture", event => pointers.delete(event.pointerId));
    listen(canvas, "wheel", event => {
        if (mode !== "walk") return;
        event.preventDefault();
        const units = event.deltaMode === 1 ? 16 : event.deltaMode === 2 ? height : 1;
        zoomWalk(event.deltaY * units * 0.001);
    }, { passive: false });

    function zoomWalk(amount) {
        walkFov = clamp(walkFov * Math.exp(amount), 25, 100);
        lens();
    }

    const observer = new ResizeObserver(resize);
    observer.observe(root);

    async function setVersion(nextRoom, nextBase) {
        if (disposed) return false;
        loading?.abort();
        const request = new AbortController();
        loading = request;
        if (!active) message.textContent = "Loading room…";
        message.hidden = Boolean(active);
        try {
            const urls = packageUrls(document.baseURI, nextBase, nextRoom);
            const next = await loadPackage(urls, request.signal);
            if (active) {
                scene.remove(active.model);
                disposeModel(active.model);
            }
            scene.add(next.model);
            active = next;
            canvas.hidden = level.hidden = toolbar.hidden = false;
            message.hidden = true;
            level.textContent = levelLabel(next.room.shell.level, next.room.cameras);
            selectMode("overview");
            root.dataset.state = "ready";
            return true;
        } catch (error) {
            if (request.signal.aborted) return false;
            message.textContent = "This room could not be loaded. " + error.message;
            message.hidden = false;
            if (!active) root.dataset.state = "error";
            return false;
        }
    }

    function dispose() {
        disposed = true;
        loading?.abort();
        lifetime.abort();
        observer.disconnect();
        orbit.dispose();
        cancelAnimationFrame(frame);
        if (active) disposeModel(active.model);
        renderer.dispose();
        root.remove();
    }

    const ready = setVersion(roomJsonUrl, packageBaseUrl);
    return { ready, openMemory: () => false, setVersion, dispose };
}
