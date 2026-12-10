import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { SparkRenderer, SplatMesh } from "@sparkjsdev/spark";

async function showRoom() {
    const renderer = new THREE.WebGLRenderer({antialias:false, preserveDrawingBuffer:true});
    renderer.setPixelRatio(Math.min(devicePixelRatio, 1.5));
    document.querySelector("#viewer").append(renderer.domElement);
    const scene = new THREE.Scene();
    scene.background = new THREE.Color("#222b37");
    scene.add(new THREE.HemisphereLight(0xffffff,0xcccccc,2.1));
    const light = new THREE.DirectionalLight(0xffffff,1);
    light.position.set(1,3,2);
    scene.add(light);
    const camera = new THREE.PerspectiveCamera(58,1,.025,100);
    const orbit = new OrbitControls(camera,renderer.domElement);
    const spark = new SparkRenderer({renderer});
    scene.add(spark);
    const [shell, entries] = await Promise.all([
        new GLTFLoader().loadAsync("/room/shell.glb"),
        fetch("/manifest.json").then(r => r.json()),
    ]);
    scene.add(shell.scene);
    const group = new THREE.Group();
    scene.add(group);
    const meshes = entries.map(entry => {
        const mesh = new SplatMesh({url:"/splats/"+entry.id+".splat"});
        mesh.name = entry.label+" · stand-in (splat)";
        group.add(mesh);
        return mesh;
    });
    await Promise.all(meshes.map(m => m.initialized));
    function focus(support) {
        const candidates = entries.filter(e => e.support===support);
        if (!candidates.length) return;
        const main = [...candidates].sort((a,b) => b.points-a.points)[0];
        const eye = main.pose.slice(0,3).map(row => row[3]);
        camera.position.fromArray(eye);
        orbit.target.fromArray(main.center);
        orbit.update();
        document.querySelector("#status").textContent =
            "December room · "+support+" · "+candidates.length+" inferred stand-ins";
        document.body.dataset.focus = support;
    }
    document.querySelector("#desk").onclick = () => focus("desk");
    document.querySelector("#shelf").onclick = () => focus("shelf");
    document.querySelector("#toggle").onchange = e => { group.visible = e.target.checked; };
    function resize() {
        renderer.setSize(innerWidth,innerHeight);
        camera.aspect = innerWidth/innerHeight;
        camera.updateProjectionMatrix();
    }
    resize();
    addEventListener("resize",resize);
    focus("desk");
    renderer.setAnimationLoop(() => renderer.render(scene,camera));
    document.body.dataset.splats = meshes.reduce((n,m) => n+m.splats.getNumSplats(),0);
    document.body.dataset.ready = "true";
}
showRoom().catch(error => {document.querySelector("#status").textContent = error.message; console.error(error);});
