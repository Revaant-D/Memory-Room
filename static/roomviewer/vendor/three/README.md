# three.js r187 (npm `three@0.187.0`), vendored 6 Dec 2026

The MIT licence is in `LICENSE`. Only the files the room viewer needs are here: the core build, plus `OrbitControls`, `PointerLockControls`, `GLTFLoader` and the two utilities it imports. The paths mirror the npm package, so the addons' relative imports work.

The addons import the bare name `three`, so every page that loads the viewer needs this import map **before** any module script:

```html
<script type="importmap">
{ "imports": {
    "three": "/static/roomviewer/vendor/three/build/three.module.js",
    "three/addons/": "/static/roomviewer/vendor/three/examples/jsm/"
} }
</script>
```

The same URLs work under Django (`/static/…`) and under `python -m http.server` run from the repository root.

**Why r187 and not the old viewer's r170:** Spark (MIT), the splat renderer that may be added on Monday night, needs three.js r180 or newer (report 26 §1; Spark 2.4.0 asks for `three >= 0.180.0`).

To add another addon, copy it from the same version's `examples/jsm/`, keeping its path.
