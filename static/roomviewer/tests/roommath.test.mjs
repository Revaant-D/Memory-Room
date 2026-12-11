import assert from "node:assert/strict";
import test from "node:test";
import { fillLegend, frameMapping, introCaption, levelLabel, packageUrls, photoLayout, poseFromRowMajor, projectCameraPoint,
    walkStart } from "../roommath.js";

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
    assert.equal(levelLabel("grey", cameras, "Quick shape, built in 3 min from 24 photos. Grey: not painted."),
        "Quick shape, built in 3 min from 24 photos · grey, not painted");
    assert.equal(levelLabel("grey", cameras, "Outline by rule."), "Shape from 2 photos · painting in progress");
    assert.equal(levelLabel("filled", []), "Filled (labelled)");
});

test("walk starts at eye height inside the room bounds", () => {
    assert.deepEqual(walkStart({
        start_view: { target: [-2, 0.5, 1] },
        eye_height: 1.55,
        bounds: { min: [-1, 0, -3], max: [3, 2.5, 2] },
    }), [-1, 1.55, 1]);
});

const reviewPose = [
    0.855163, -0.161973, 0.492404, 1,
    0.085832, 0.981060, 0.173648, 1.5,
    -0.511204, -0.106234, 0.852869, -2,
    0, 0, 0, 1,
];

function near(actual, expected, tolerance = 0.01) {
    assert.equal(actual.length, expected.length);
    actual.forEach((value, index) => assert.ok(Math.abs(value - expected[index]) < tolerance,
        value + " differs from " + expected[index]));
}

for (const [id, inputs, expected] of [
    ["T1", [71.49826, 0.75, 1280, 800, 1.35], [88.3630, 444.44, 592.59, 417.78, 103.70]],
    ["T2", [71.49826, 0.75, 390, 844, 1.35], [115.2528, 288.89, 385.19, 50.56, 229.41]],
    ["T3", [71.49826, 0.75, 1536, 2048, 1], [71.49826, 1536, 2048, 0, 0]],
    ["T4", [59.4898, 0.5625, 1280, 800, 1], [59.4898, 450, 800, 415, 0]],
]) {
    test(id + " tangent-scaled lens and letterbox", () => {
        const { fov, width, height, left, top } = photoLayout(...inputs);
        near([fov, width, height, left, top], expected);
    });
}

test("T5 row-major pose keeps camera rotation and translation", () => {
    const { position, quaternion } = poseFromRowMajor(reviewPose);
    assert.deepEqual(position, [1, 1.5, -2]);
    near(quaternion, [-0.072859, 0.261261, 0.064509, 0.96035], 0.00001);
    assert.throws(() => poseFromRowMajor(reviewPose.map(value => -value)), /determinant/);
});

test("T6 photo and room project a world point to the same screen pixel", () => {
    const delta = [0.239346 - 1, 1.374665 - 1.5, -3.880345 + 2];
    const dotColumn = col => delta.reduce((sum, value, row) => sum + value * reviewPose[4 * row + col], 0);
    const point = [dotColumn(0), dotColumn(1), dotColumn(2)];
    const photo = projectCameraPoint(point, 1536, 2048, 1422.4713);
    near(photo, [981.371, 881.753]);
    const layout = photoLayout(71.49826, 0.75, 1280, 800);
    const overlay = [layout.left + photo[0] * layout.width / 1536,
        layout.top + photo[1] * layout.height / 2048];
    const scene = projectCameraPoint(point, 1280, 800, 400 / layout.tangent);
    near(overlay, [701.739, 358.841]);
    near(scene, overlay);
});

test("frame mapping allows shared IDs or one direct alignment", () => {
    const reference = { id: "reference" };
    const aligned = {
        id: "aligned",
        aligned_to: "reference",
        transform_to_reference: [0, 0, 2, 3, 0, 2, 0, 4, -2, 0, 0, 5, 0, 0, 0, 1],
    };
    assert.deepEqual(frameMapping(reference, { id: "reference" }),
        [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]);
    assert.deepEqual(frameMapping(aligned, reference), aligned.transform_to_reference);
    near(frameMapping(reference, aligned),
        [0, 0, -0.5, 2.5, 0, 0.5, 0, -2, 0.5, 0, 0, -1.5, 0, 0, 0, 1], 1e-10);
    assert.equal(frameMapping(reference, { id: "unrelated" }), null);
    assert.equal(frameMapping(aligned, { ...aligned, id: "sibling" }), null);
    assert.equal(frameMapping(reference, { ...aligned, transform_to_reference: null }), null);
});

test("opening caption distinguishes the real capture from the made-up demo", () => {
    const room = { version: { source: "photos", pipeline: "skeleton-0.2" },
        cameras: Array.from({ length: 71 }, () => ({ role: "capture" })) };
    assert.equal(introCaption(room, true),
        "Built by AI from 71 phone photos. Your photos sit where they were taken. Open Memories to step in.");
    assert.equal(introCaption({ ...room, version: { ...room.version, pipeline: "sample-generator" } }, true),
        "Made-up sample room. Open Memories to step into a sample photo.");
});

test("the fill legend appears only for a package with filled surfaces, with the largest share", () => {
    assert.equal(fillLegend([{ id: "floor", coverage: 0.6 }]), null);
    assert.equal(fillLegend([{ id: "floor", filled: 0 }]), null);
    assert.equal(fillLegend(undefined), null);
    assert.equal(fillLegend([{ id: "wall-9", filled: 0.818 }, { id: "floor", filled: 0.404 }, { id: "x", filled: "a" }]),
        "Flat colour: not seen by any photo (filled; up to 82% of a surface)");
});
