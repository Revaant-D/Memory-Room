import * as THREE from "three";
import { traceConfig as config } from "./trace-math.js";

const vertexShader = `
    varying vec3 vWorld;
    varying vec3 vNormal;
    void main() {
        vec4 world = modelMatrix * vec4(position, 1.0);
        vec3 viewNormal = normalMatrix * normal;
        vWorld = world.xyz;
        vNormal = vec3(dot(viewMatrix[0].xyz, viewNormal),
                        dot(viewMatrix[1].xyz, viewNormal),
                        dot(viewMatrix[2].xyz, viewNormal));
        gl_Position = projectionMatrix * viewMatrix * world;
    }
`;

const fragmentShader = `
    uniform sampler2D picture;
    uniform sampler2D nearestDepth;
    uniform mat4 projector;
    uniform vec3 eye;
    uniform float alpha;
    uniform float feather;
    uniform float bias;
    uniform float facingMin;
    uniform float nearPlane;
    uniform float farPlane;
    varying vec3 vWorld;
    varying vec3 vNormal;
    float distanceFromDepth(float depth) {
        return nearPlane * farPlane / (farPlane - depth * (farPlane - nearPlane));
    }
    void main() {
        vec4 point = projector * vec4(vWorld, 1.0);
        if (point.w <= 0.0 || dot(normalize(vNormal), normalize(eye - vWorld)) <= facingMin) discard;
        vec3 uvz = point.xyz / point.w * 0.5 + 0.5;
        if (any(lessThan(uvz, vec3(0.0))) || any(greaterThan(uvz, vec3(1.0)))) discard;
        float visibleDepth = texture2D(nearestDepth, uvz.xy).r;
        if (distanceFromDepth(uvz.z) > distanceFromDepth(visibleDepth) + bias) discard;
        vec2 edge = min(uvz.xy, 1.0 - uvz.xy);
        float border = smoothstep(0.0, feather, min(edge.x, edge.y));
        gl_FragColor = vec4(texture2D(picture, uvz.xy).rgb, border * alpha);
        #include <colorspace_fragment>
    }
`;

export function makeMemoryProjector(renderer, meshes, base, invalidate) {
    const scene = new THREE.Scene();
    const shadowScene = new THREE.Scene();
    const shadowMaterial = new THREE.MeshBasicMaterial({ side: THREE.DoubleSide });
    const target = new THREE.WebGLRenderTarget(config.depthSize, config.depthSize, {
        depthTexture: new THREE.DepthTexture(config.depthSize, config.depthSize, THREE.UnsignedIntType),
    });
    const eye = new THREE.PerspectiveCamera(45, 1, config.projectorNear, config.projectorFar);
    const material = new THREE.ShaderMaterial({
        vertexShader, fragmentShader, side: THREE.DoubleSide, transparent: true,
        depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -1,
        uniforms: {
            picture: { value: null }, nearestDepth: { value: target.depthTexture },
            projector: { value: new THREE.Matrix4() }, eye: { value: eye.position },
            alpha: { value: 0 }, feather: { value: config.feather }, facingMin: { value: config.facingMin },
            bias: { value: config.depthBias }, nearPlane: { value: eye.near }, farPlane: { value: eye.far },
        },
    });
    for (const mesh of meshes) {
        mesh.updateWorldMatrix(true, false);
        for (const [destination, surfaceMaterial] of [[scene, material], [shadowScene, shadowMaterial]]) {
            const copy = new THREE.Mesh(mesh.geometry, surfaceMaterial);
            copy.matrix.copy(mesh.matrixWorld);
            copy.matrixAutoUpdate = false;
            destination.add(copy);
        }
    }

    const cache = new Map();
    const loader = new THREE.TextureLoader();
    const fromEye = new THREE.Vector3();
    const projected = new THREE.Vector3();
    const worldNormal = new THREE.Vector3();
    const normalMatrix = new THREE.Matrix3();
    const ray = new THREE.Raycaster();
    const shadowRay = new THREE.Raycaster();
    let current;

    function evict(entry) {
        entry.active = false;
        entry.preview?.dispose();
        entry.full?.dispose();
    }

    function load(entry, url, slot) {
        loader.load(url, texture => {
            if (!entry.active || (slot === "preview" && entry.full)) {
                texture.dispose();
                return;
            }
            texture.colorSpace = THREE.SRGBColorSpace;
            entry[slot] = texture;
            if (slot === "full") {
                entry.preview?.dispose();
                entry.preview = undefined;
            }
            invalidate();
        }, undefined, invalidate);
    }

    function textureFor(item, allowLoad) {
        let entry = cache.get(item.id);
        if (!entry && !allowLoad) return null;
        cache.delete(item.id);
        if (!entry) {
            entry = { active: true };
            const full = new URL(item.image, base).href;
            const preview = item.thumb && new URL(item.thumb, base).href;
            if (preview && preview !== full) load(entry, preview, "preview");
            load(entry, full, "full");
        }
        cache.set(item.id, entry);
        if (cache.size > config.maxTextures) {
            const oldest = cache.keys().next().value;
            evict(cache.get(oldest));
            cache.delete(oldest);
        }
        return entry.full ?? entry.preview;
    }

    function prepare(memory) {
        if (current === memory) return;
        current = memory;
        const { vfov_deg, aspect } = memory.item.placement;
        eye.position.fromArray(memory.position);
        eye.quaternion.fromArray(memory.quaternion);
        eye.fov = vfov_deg;
        eye.aspect = aspect;
        eye.updateProjectionMatrix();
        eye.updateMatrixWorld();
        material.uniforms.projector.value.multiplyMatrices(eye.projectionMatrix, eye.matrixWorldInverse);
        const previous = renderer.getRenderTarget();
        const autoClear = renderer.autoClear;
        renderer.autoClear = true;
        renderer.setRenderTarget(target);
        renderer.render(shadowScene, eye);
        renderer.setRenderTarget(previous);
        renderer.autoClear = autoClear;
    }

    function draw(camera, memory, opacity, allowLoad) {
        const picture = textureFor(memory.item, allowLoad);
        if (!picture) return false;
        material.uniforms.picture.value = picture;
        material.uniforms.alpha.value = opacity;
        const autoClear = renderer.autoClear;
        renderer.autoClear = false;
        renderer.render(scene, camera);
        renderer.autoClear = autoClear;
        return true;
    }

    function hitsPicture(camera, x, y) {
        if (!current) return false;
        ray.setFromCamera({ x, y }, camera);
        const hit = ray.intersectObjects(shadowScene.children)[0];
        if (!hit) return false;
        projected.copy(hit.point).project(eye);
        if (Math.max(Math.abs(projected.x), Math.abs(projected.y), Math.abs(projected.z)) >= 1) return false;
        fromEye.subVectors(hit.point, eye.position);
        worldNormal.copy(hit.face.normal).applyNormalMatrix(normalMatrix.getNormalMatrix(hit.object.matrixWorld));
        if (fromEye.dot(worldNormal) >= 0) return false;
        const distance = fromEye.length();
        shadowRay.set(eye.position, fromEye.normalize());
        shadowRay.far = distance - config.depthBias;
        return shadowRay.intersectObjects(shadowScene.children).length === 0;
    }

    function dispose() {
        for (const entry of cache.values()) evict(entry);
        cache.clear();
        target.dispose();
        shadowMaterial.dispose();
        material.dispose();
    }

    return { prepare, draw, hitsPicture, dispose };
}
