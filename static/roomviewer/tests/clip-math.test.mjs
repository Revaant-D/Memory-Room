import assert from "node:assert/strict";
import test from "node:test";
import { clipSample, clipSummary, clipTimeline } from "../clip-math.js";
import { photoLayout } from "../roommath.js";

const firstPose = [1, 0, 0, 0, 0, 1, 0, 2, 0, 0, 1, 4, 0, 0, 0, 1];
const lastPose = [0, 0, 1, 8, 0, 1, 0, 4, -1, 0, 0, 0, 0, 0, 0, 1];

function frame(index, t, world_from_cam_gl, vfov_deg, status = "placed", clipId = "clip") {
    return {
        id: String(index), kind: "video_frame", image: "frame.jpg",
        clip: { id: clipId, index, t }, placement: { status, world_from_cam_gl, vfov_deg, aspect: 1.5 },
    };
}

const first = frame(0, 2, firstPose, 30);
const last = frame(4, 10, lastPose, 50);

test("clip timeline orders placed frames and counts skipped frames", () => {
    const frames = [last, frame(1, 4, null, 40, "unplaced"), first,
        frame(3, 8, firstPose, 40, "pinned"), frame(2, 6, firstPose, 40, "placed", "another-clip")];
    const timeline = clipTimeline(frames, "clip");
    assert.equal(timeline.total, 4);
    assert.deepEqual(timeline.frames.map(({ item }) => item), [first, last]);
    assert.equal(clipSummary(timeline, false), "2 of 4 frames placed");
    assert.equal(clipSummary(timeline, true), "2 placed frames");
});

test("first and last clip samples use their exact positions, orientations and photo lenses", () => {
    const { frames } = clipTimeline([first, last], "clip");
    for (const [time, end] of [[0, frames[0]], [12, frames[1]]]) {
        const sample = clipSample(frames, time, 1000, 700);
        assert.deepEqual(sample.position, end.position);
        assert.deepEqual(sample.quaternion, end.quaternion);
        const { vfov_deg, aspect } = end.item.placement;
        assert.equal(sample.tangent, photoLayout(vfov_deg, aspect, 1000, 700).tangent);
    }
});

test("clip sampling uses timestamps and interpolates position, unit rotation and lens", () => {
    const { frames } = clipTimeline([first, last], "clip");
    const sample = clipSample(frames, 6, 1000, 700);
    assert.equal(sample.mix, 0.5);
    assert.deepEqual(sample.position, [4, 3, 2]);
    assert.ok(Math.abs(Math.hypot(...sample.quaternion) - 1) < 1e-12);
    assert.ok(Math.abs(sample.quaternion[1] - Math.sin(Math.PI / 8)) < 1e-12);
    assert.equal(sample.tangent, (sample.aLayout.tangent + sample.bLayout.tangent) / 2);
});
