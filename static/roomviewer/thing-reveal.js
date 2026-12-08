import * as THREE from "three";
import { smoothstep } from "./trace-math.js";

const flyMs = 1400;
const revealMs = 1000;

export function thingReveal(model, { thing, node, box, standIn }, camera, target, onPhase) {
    const center = box.getCenter(new THREE.Vector3());
    const radius = box.getBoundingSphere(new THREE.Sphere()).radius;
    const halfFov = THREE.MathUtils.degToRad(camera.fov / 2);
    const distance = Math.max(1, 1.45 * radius / Math.sin(Math.min(halfFov, Math.atan(Math.tan(halfFov) * camera.aspect))));
    const from = camera.position.clone();
    const fromTarget = target.clone();
    const direction = from.clone().sub(center);
    direction.y = Math.max(0.5, Math.hypot(direction.x, direction.z) * 0.65);
    const to = direction.setLength(distance).add(center);
    const oldBox = standIn && !standIn.isEmpty() ? standIn : undefined;
    const size = oldBox?.getSize(new THREE.Vector3()).toArray() ?? thing.box?.size ?? box.getSize(new THREE.Vector3()).toArray();
    const geometry = new THREE.BoxGeometry(...size);
    const edges = new THREE.EdgesGeometry(geometry);
    geometry.dispose();
    const wire = new THREE.LineSegments(edges, new THREE.LineDashedMaterial({
        color: 0xf2c985, dashSize: 0.11, gapSize: 0.075, transparent: true, depthWrite: false,
    }));
    if (oldBox) oldBox.getCenter(wire.position);
    else if (thing.box) {
        wire.position.fromArray(thing.box.center);
        wire.rotation.y = THREE.MathUtils.degToRad(thing.box.yaw_deg);
    } else wire.position.copy(center);
    wire.computeLineDistances();
    model.add(wire);
    const states = new Map();
    node.traverse(object => {
        if (!object.isMesh) return;
        for (const material of [object.material].flat()) {
            if (!states.has(material)) states.set(material, {
                opacity: material.opacity, transparent: material.transparent, depthWrite: material.depthWrite,
            });
            material.transparent = true;
            material.depthWrite = false;
            material.opacity = 0;
        }
    });
    let start;
    onPhase("flying");

    return {
        draw(time) {
            start ??= time;
            const elapsed = time - start;
            const fly = smoothstep(0, flyMs, elapsed);
            target.lerpVectors(fromTarget, center, fly);
            camera.position.lerpVectors(from, to, fly);
            camera.lookAt(target);
            if (elapsed < flyMs) return true;
            onPhase("revealing");
            const progress = smoothstep(0, revealMs, elapsed - flyMs);
            wire.material.opacity = 1 - progress;
            for (const [material, state] of states) material.opacity = state.opacity * progress;
            return elapsed < flyMs + revealMs;
        },
        dispose() {
            for (const [material, state] of states) Object.assign(material, state);
            wire.removeFromParent();
            wire.geometry.dispose();
            wire.material.dispose();
        },
    };
}
