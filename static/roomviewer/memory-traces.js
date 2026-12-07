import * as THREE from "three";
import { makeMemoryProjector } from "./memory-projector.js";
import { button, describe } from "./viewer-dom.js";
import { horizontalDistance, memoryDate, nearestHeading, strongestTrace, traceConfig as config,
    smoothstep, traceSpots, traceStrength } from "./trace-math.js";

const patchVertex = `
    varying vec2 vPatch;
    void main() {
        vPatch = uv * 2.0 - 1.0;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
    }
`;
const patchFragment = `
    varying vec2 vPatch;
    uniform vec3 tint;
    uniform float opacity;
    uniform float pinned;
    uniform vec3 ring;
    void main() {
        float radius = length(vPatch);
        float soft = 1.0 - smoothstep(0.0, 1.0, radius);
        float phase = fract(atan(vPatch.y, vPatch.x) * ring.y / 6.2831853);
        float dash = step(1.0 - ring.x, radius) * (1.0 - step(ring.z, phase));
        gl_FragColor = vec4(tint, opacity * max(soft, pinned * dash));
        #include <colorspace_fragment>
    }
`;

export function memoryTraces(root, renderer, listen, { open, arrive, invalidate, reducedMotion }) {
    const targets = describe(root, "div", "rv-trace-targets");
    const pill = describe(root, "section", "rv-trace-pill");
    pill.setAttribute("aria-label", "Nearby memory");
    const words = describe(pill, "div", "");
    const date = describe(words, "strong", "");
    const detail = describe(words, "small", "");
    const enter = button(pill, "", "Step in");
    const announce = describe(root, "p", "rv-trace-announcement");
    announce.setAttribute("role", "status");
    pill.hidden = true;
    const direction = new THREE.Vector3();
    const projected = new THREE.Vector3();
    const edge = new THREE.Vector3();
    const centre = new THREE.Vector3();
    const look = new THREE.Vector3();
    let state;
    let active;
    let displayed;
    let opacity = 0;
    let previous;
    let pillId;
    let switching = false;

    function setData(key, value) {
        if (value == null) delete root.dataset[key];
        else if (root.dataset[key] !== String(value)) root.dataset[key] = value;
    }

    function showPill(memory) {
        const id = memory?.item.id;
        pill.hidden = !id;
        if (id === pillId) return;
        pillId = id;
        if (!memory) return;
        const text = memoryDate(memory.item, state.room.version.captured_at);
        date.textContent = text.label;
        detail.textContent = text.detail;
        detail.hidden = !text.detail;
        if (announce.textContent !== text.announcement) announce.textContent = text.announcement;
    }

    listen(enter, "click", () => { if (active) open(active.memory.item.id); });

    function setPackage(pkg) {
        clear();
        const spots = traceSpots(pkg.room.memories, pkg.room.floor_y);
        const group = new THREE.Group();
        const geometry = new THREE.CircleGeometry(config.patchRadius, config.patchSegments);
        geometry.rotateX(-Math.PI / 2);
        const entries = spots.map(spot => {
            const material = new THREE.ShaderMaterial({
                vertexShader: patchVertex, fragmentShader: patchFragment,
                transparent: true, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
                depthWrite: false, depthTest: false,
                uniforms: {
                    tint: { value: new THREE.Color(config.patchColor) },
                    opacity: { value: config.patchAlpha * (spot.approximate ? config.pinnedPatchScale : 1) },
                    pinned: { value: Number(spot.approximate) },
                    ring: { value: new THREE.Vector3(config.ringWidth, config.ringSegments, config.ringDuty) },
                },
            });
            const patch = new THREE.Mesh(geometry, material);
            patch.position.fromArray(spot.position);
            patch.position.y += config.floorOffset;
            patch.renderOrder = 2;
            group.add(patch);
            const target = button(targets, "rv-trace-target", "");
            const first = spot.memories[0].item;
            target.setAttribute("aria-label", spot.clipId != null
                ? "Go to video memory" : "Go to " + (first.title || "memory photo"));
            target.dataset.memoryTrace = first.id;
            target.onclick = () => arrive(nearestHeading(spot, direction.toArray()));
            return { patch, target };
        });
        state = { group, geometry, entries, spots, outlines: [], lookTargets: new Map(), room: pkg.room,
            base: pkg.urls.packageBaseUrl, meshes: pkg.baseMeshes };
        pkg.model.add(group);
        setData("memoryTraces", spots.length);
    }

    function prepareOutlines(camera, position, heading, time) {
        const candidates = [];
        for (const { memories } of state.spots) {
            for (const memory of memories) {
                if (horizontalDistance(position, memory.position) > config.outlineDistance) continue;
                state.projector ??= makeMemoryProjector(renderer, state.meshes, state.base, invalidate);
                if (!state.lookTargets.has(memory)) state.lookTargets.set(memory, state.projector.lookTarget(memory));
                const target = state.lookTargets.get(memory);
                if (!target) continue;
                const angle = THREE.MathUtils.radToDeg(direction.angleTo(look.subVectors(target, camera.position)));
                if (angle > config.outlineAngle) continue;
                const strength = traceStrength(position, heading, memory);
                const alpha = config.outlineAlpha * (1 - smoothstep(config.outlineFadeStrength, 1, strength));
                if (alpha > 0) candidates.push({ memory, alpha, angle });
            }
        }
        candidates.sort((a, b) => a.angle - b.angle);
        const wanted = new Map(candidates.slice(0, config.outlineLimit).map(({ memory, alpha }) => [memory, alpha]));
        const elapsed = state.outlineTime == null ? 0 : time - state.outlineTime;
        const amount = reducedMotion.matches ? 1 : THREE.MathUtils.clamp(elapsed / config.outlineFadeMs, 0, 1);
        let transitioning = false;
        for (const layer of state.outlines) {
            const target = wanted.get(layer.memory) ?? 0;
            wanted.delete(layer.memory);
            layer.alpha += THREE.MathUtils.clamp(target - layer.alpha, -amount, amount);
            if (layer.alpha === 0 && target === 0) layer.memory = undefined;
            if (layer.alpha !== target) transitioning = true;
        }
        for (const memory of wanted.keys()) {
            let slot = state.outlines.find(layer => !layer.memory);
            if (!slot && state.outlines.length < config.outlineLimit) {
                slot = { projector: makeMemoryProjector(renderer, state.meshes, state.base, invalidate, true) };
                state.outlines.push(slot);
            }
            if (!slot) continue;
            slot.memory = memory;
            slot.alpha = reducedMotion.matches ? wanted.get(memory) : 0;
            slot.projector.prepare(memory);
            if (!reducedMotion.matches) transitioning = true;
        }
        state.outlineTime = transitioning ? time : undefined;
        if (transitioning) invalidate();
        setData("memoryOutlines", state.outlines.filter(layer => layer.alpha > 0).length);
    }

    function projectTargets(camera, width, height) {
        const right = edge.setFromMatrixColumn(camera.matrixWorld, 0);
        const positions = [];
        for (const { patch, target } of state.entries) {
            centre.copy(patch.position).project(camera);
            const visible = Math.max(Math.abs(centre.x), Math.abs(centre.y), Math.abs(centre.z)) < 1;
            target.hidden = !visible;
            if (!visible) continue;
            projected.copy(patch.position).addScaledVector(right, config.patchRadius).project(camera);
            const size = THREE.MathUtils.clamp(Math.abs(projected.x - centre.x) * width,
                config.minPatchTarget, config.maxPatchTarget);
            positions.push({ target, size, x: (centre.x + 1) * width / 2, y: (1 - centre.y) * height / 2 });
        }
        for (const point of positions) {
            // Keep each projected patch centre tappable when the discs overlap.
            const nearest = positions.reduce((distance, other) => other === point ? distance
                : Math.min(distance, Math.hypot(point.x - other.x, point.y - other.y)), Infinity);
            const size = Math.max(1, Math.min(point.size, nearest * config.patchNeighbourDiameter));
            Object.assign(point.target.style, { left: point.x + "px", top: point.y + "px",
                width: size + "px", height: size + "px" });
        }
    }

    function prepare(camera, width, height, visible, walking, time, preferred) {
        if (!state) return;
        camera.updateMatrixWorld();
        camera.getWorldDirection(direction);
        targets.hidden = !visible;
        state.group.visible = visible;
        if (visible) projectTargets(camera, width, height);
        if (!visible || !walking) {
            active = displayed = undefined;
            opacity = 0;
            previous = undefined;
            switching = false;
            for (const layer of state.outlines) {
                layer.memory = undefined;
                layer.alpha = 0;
            }
            state.outlineTime = undefined;
            setData("memoryActive");
            setData("memoryProjectionOpacity");
            setData("memoryOutlines");
            showPill();
            return;
        }
        const position = camera.position.toArray();
        const heading = direction.toArray();
        const strength = preferred ? traceStrength(position, heading, preferred) : 0;
        if (strength > config.activeStrength) {
            const max = preferred.item.placement.status === "pinned" ? config.pinnedOpacity : 1;
            active = { memory: preferred, strength, opacity: Math.min(strength, max) };
        } else {
            active = strongestTrace(state.spots, position, heading);
        }
        const wanted = active?.memory;
        if (wanted && displayed && displayed !== wanted) switching = true;
        const interval = (wanted ?? displayed)?.item.kind === "video_frame" ? config.frameFadeMs : config.photoFadeMs;
        const rate = switching ? interval / 2 : interval;
        const elapsed = previous == null ? 0 : time - previous;
        const amount = reducedMotion.matches ? 1 : THREE.MathUtils.clamp(elapsed / rate, 0, 1);
        if (!displayed || (displayed !== wanted && opacity <= 0)) displayed = wanted;
        const targetOpacity = displayed && displayed === wanted ? active.opacity : 0;
        opacity += THREE.MathUtils.clamp(targetOpacity - opacity, -amount, amount);
        const transitioning = opacity !== targetOpacity || displayed !== wanted;
        if (!transitioning) switching = false;
        previous = transitioning ? time : undefined;
        if (transitioning) invalidate();
        if (displayed) {
            state.projector ??= makeMemoryProjector(renderer, state.meshes, state.base, invalidate);
            state.projector.prepare(displayed);
        }
        prepareOutlines(camera, position, heading, time);
        setData("memoryActive", wanted?.item.id);
        showPill(active?.strength > config.pillStrength ? wanted : undefined);
    }

    function draw(camera) {
        const drawn = displayed && opacity > 0 && state.projector.draw(camera, displayed, opacity,
            horizontalDistance(camera.position.toArray(), displayed.position) < config.preloadDistance);
        setData("memoryProjectionOpacity", drawn ? opacity.toFixed(3) : undefined);
        for (const layer of state?.outlines ?? []) {
            if (layer.alpha > 0) layer.projector.draw(camera, layer.memory, layer.alpha);
        }
    }

    function click(camera, x, y) {
        if (!active || active.memory !== displayed || active.strength <= config.pillStrength || opacity <= 0
            || !state.projector?.hitsPicture(camera, x, y)) return false;
        return open(active.memory.item.id);
    }

    function clear() {
        if (!state) return;
        state.group.removeFromParent();
        state.geometry.dispose();
        for (const { patch } of state.entries) patch.material.dispose();
        state.projector?.dispose();
        for (const layer of state.outlines) layer.projector.dispose();
        targets.replaceChildren();
        state = active = displayed = previous = undefined;
        opacity = 0;
        switching = false;
        showPill();
        announce.textContent = "";
        setData("memoryTraces");
        setData("memoryActive");
        setData("memoryProjectionOpacity");
        setData("memoryOutlines");
    }

    return { setPackage, prepare, draw, click, clear,
        find: id => state?.spots.flatMap(spot => spot.memories).find(memory => memory.item.id === id),
        active: () => active,
    };
}
