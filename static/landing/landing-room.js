// The front page's floating room: a real room package, turning slowly behind
// the login buttons, so a visitor sees what the app makes before signing in.
// Draw-only (no controls, no clicks); if anything fails, the page stays as it was.
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";

const TURN_SECONDS = 70;      // one full turn around the room
const ELEVATION = 0.8;        // radians above the horizon (about 46°)
const BOB = 0.035;            // float height, as a share of the room's size
const FADED_WALL = 0.12;      // opacity of a wall between the camera and the room

export async function mountLandingRoom(root) {
    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const canvas = root.querySelector("canvas");
    let renderer;
    try {
        renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: "low-power" });
    } catch {
        root.remove();
        return;
    }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));

    const scene = new THREE.Scene();
    scene.add(new THREE.HemisphereLight(0xffffff, 0xcccccc, 2.1));
    const sun = new THREE.DirectionalLight(0xffffff, 0.65);
    sun.position.set(-3, 7, 4);
    scene.add(sun);
    const camera = new THREE.PerspectiveCamera(32, 1, 0.05, 200);
    const group = new THREE.Group();
    scene.add(group);

    let manifest;
    try {
        const response = await fetch(root.dataset.manifest);
        if (!response.ok) throw new Error("HTTP " + response.status);
        manifest = await response.json();
    } catch {
        root.remove();
        return;
    }
    const base = new URL(root.dataset.files, window.location.href);
    const loader = new GLTFLoader();
    const [min, max] = [manifest.bounds.min, manifest.bounds.max].map(v => new THREE.Vector3(...v));
    const center = min.clone().add(max).multiplyScalar(0.5);
    const size = max.clone().sub(min).length();

    let walls = [];
    try {
        const shell = (await loader.loadAsync(new URL(manifest.shell, base).href)).scene;
        walls = prepareShell(shell, manifest.surfaces);
        group.add(shell);
    } catch {
        root.remove();
        return;
    }
    // The built things are larger files: the room shows first, they arrive after.
    for (const file of manifest.things) {
        loader.loadAsync(new URL(file, base).href)
            .then(gltf => { group.add(gltf.scene); if (reduceMotion) draw(0); })
            .catch(() => {});
    }

    function resize() {
        const width = root.clientWidth, height = root.clientHeight;
        renderer.setSize(width, height, false);
        camera.aspect = width / height;
        // Wide screens: the room sits to the right of the words. Narrow: above them.
        if (width / height > 1.1) camera.setViewOffset(width, height, -width * 0.17, 0, width, height);
        else camera.setViewOffset(width, height, 0, height * 0.16, width, height);
        camera.updateProjectionMatrix();
    }

    const local = new THREE.Vector3();
    function draw(seconds) {
        const angle = Math.PI * 0.25 + (reduceMotion ? 0 : (seconds / TURN_SECONDS) * Math.PI * 2);
        const narrow = root.clientWidth / root.clientHeight <= 1.1;
        const aspect = root.clientWidth / root.clientHeight;
        const radius = size * (narrow ? Math.max(2.6, 1.5 / aspect) : 2.05);
        camera.position.set(
            center.x + radius * Math.cos(ELEVATION) * Math.cos(angle),
            center.y + radius * Math.sin(ELEVATION),
            center.z + radius * Math.cos(ELEVATION) * Math.sin(angle));
        group.position.y = reduceMotion ? 0 : Math.sin(seconds * 0.55) * BOB * size;
        group.rotation.z = reduceMotion ? 0 : Math.sin(seconds * 0.31) * 0.012;
        camera.lookAt(center.x, center.y + group.position.y, center.z);
        // Fade the walls between the camera and the room, as the app's overview does.
        group.updateMatrixWorld();
        local.copy(camera.position);
        group.worldToLocal(local);
        for (const wall of walls) {
            const near = wall.plane.distanceToPoint(center) * wall.plane.distanceToPoint(local) < 0;
            for (const material of wall.materials) {
                material.opacity = near ? FADED_WALL : 1;
                material.transparent = near;
                material.depthWrite = !near;
            }
        }
        renderer.render(scene, camera);
    }

    resize();
    window.addEventListener("resize", () => { resize(); if (reduceMotion) draw(0); });
    draw(0);
    root.classList.add("is-ready");
    if (reduceMotion) return;
    const start = performance.now();
    renderer.setAnimationLoop(now => { if (!document.hidden) draw((now - start) / 1000); });
}

function prepareShell(shell, surfaces) {
    const nodes = new Map();
    shell.traverse(object => {
        const name = object.userData.name || object.name;
        if (name && !nodes.has(name)) nodes.set(name, object);
    });
    const walls = [];
    for (const surface of surfaces) {
        const node = nodes.get(surface.mesh_name);
        if (!node) continue;
        if (surface.kind === "ceiling") { node.visible = false; continue; }
        const materials = [];
        node.traverse(mesh => {
            if (!mesh.isMesh) return;
            const own = original => {
                const material = original.clone();
                material.side = THREE.DoubleSide;
                materials.push(material);
                return material;
            };
            mesh.material = Array.isArray(mesh.material) ? mesh.material.map(own) : own(mesh.material);
        });
        const [a, b, c] = surface.polygon.map(point => new THREE.Vector3(...point));
        if (surface.kind === "wall" && a && b && c) {
            walls.push({ plane: new THREE.Plane().setFromCoplanarPoints(a, b, c), materials });
        }
    }
    return walls;
}
