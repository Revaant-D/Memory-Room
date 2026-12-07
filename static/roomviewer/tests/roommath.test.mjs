import assert from "node:assert/strict";
import test from "node:test";
import { levelLabel, packageUrls, walkStart } from "../roommath.js";

test("package URLs resolve relative to the page and allow a separate manifest", () => {
    const page = "http://127.0.0.1/static/roomviewer/dev.html";
    const base = "http://127.0.0.1/demo/sample-package/";
    assert.deepEqual(packageUrls(page, "/demo/sample-package"), {
        packageBaseUrl: base,
        roomJsonUrl: base + "room.json",
    });
    assert.deepEqual(packageUrls(page, "/demo/sample-package", "/api/versions/2/room.json"), {
        packageBaseUrl: base,
        roomJsonUrl: "http://127.0.0.1/api/versions/2/room.json",
    });
    assert.equal(packageUrls(page, "../pack?x=1#part").packageBaseUrl,
        "http://127.0.0.1/static/pack/?x=1#part");
});

test("level labels use the number of capture cameras", () => {
    const cameras = [{ role: "capture" }, { role: "capture" }, { role: "memory" }];
    assert.equal(levelLabel("grey", cameras), "Shape from 2 photos · painting in progress");
    assert.equal(levelLabel("painted", []), "Painted (rough preview)");
    assert.equal(levelLabel("filled", []), "Filled (labelled)");
});

test("walk starts at eye height inside the room bounds", () => {
    assert.deepEqual(walkStart({
        start_view: { target: [-2, 0.5, 1] },
        eye_height: 1.55,
        bounds: { min: [-1, 0, -3], max: [3, 2.5, 2] },
    }), [-1, 1.55, 1]);
});
