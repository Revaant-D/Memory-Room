import * as THREE from "three";
import { matchThingNodes } from "./thing-matching.js";
import { traceConfig } from "./trace-math.js";
import { describe } from "./viewer-dom.js";

export function roomThings(root, pkg) {
    const matches = matchThingNodes(pkg.room.things, pkg.thingsModel);
    const byMesh = new Map();
    for (const entry of matches) {
        entry.node.traverse(mesh => { if (mesh.isMesh) byMesh.set(mesh, entry); });
    }
    if (!byMesh.size) return { count: 0, pick() {}, dispose() {} };
    const tag = describe(root, "p", "rv-thing-tag");
    tag.hidden = true;
    const ray = new THREE.Raycaster();
    const group = new THREE.Group();
    const material = new THREE.LineBasicMaterial({ color: traceConfig.outlineColor });
    pkg.model.add(group);
    let current;

    function setHighlight(entry) {
        if (current === entry) return;
        for (const line of group.children) line.geometry.dispose();
        group.clear();
        current = entry;
        tag.hidden = !entry;
        if (entry) {
            tag.textContent = entry.thing.label || "Object";
            tag.dataset.thing = entry.thing.id;
            entry.node.traverse(mesh => {
                if (!mesh.isMesh) return;
                mesh.updateWorldMatrix(true, false);
                const lines = new THREE.LineSegments(new THREE.EdgesGeometry(mesh.geometry), material);
                lines.matrix.copy(mesh.matrixWorld);
                lines.matrixAutoUpdate = false;
                group.add(lines);
            });
        } else {
            delete tag.dataset.thing;
        }
    }

    function pick(camera, pointer, width, height) {
        if (!pointer || !byMesh.size) {
            setHighlight();
            return;
        }
        const { x, y } = pointer;
        ray.setFromCamera({ x: x * 2 / width - 1, y: 1 - y * 2 / height }, camera);
        const hit = ray.intersectObjects(pkg.baseMeshes).find(({ object, face }) => {
            const material = Array.isArray(object.material) ? object.material[face.materialIndex] : object.material;
            return object.visible && material?.visible !== false && material?.depthWrite !== false;
        });
        setHighlight(byMesh.get(hit?.object));
        if (current) {
            tag.style.left = x + "px";
            tag.style.top = y + "px";
        }
    }

    function dispose() {
        setHighlight();
        group.removeFromParent();
        material.dispose();
        tag.remove();
    }

    return { count: matches.length, pick, dispose };
}
