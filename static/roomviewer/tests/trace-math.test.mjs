import assert from "node:assert/strict";
import test from "node:test";
import { memoryDate, nearestHeading, settleDecision, strongestTrace, traceSpots, traceStrength } from "../trace-math.js";

const forward = [0, 0, -1];

function item(id, x, z, { clip, status = "placed", heading = 0, taken_at = "2026-11-18" } = {}) {
    const c = Math.cos(heading);
    const s = Math.sin(heading);
    return {
        id, kind: clip ? "video_frame" : "photo", image: "test.png", title: "At the desk", taken_at, clip,
        placement: { status, world_from_cam_gl: [c, 0, s, x, 0, 1, 0, 1.5, -s, 0, c, z, 0, 0, 0, 1] },
    };
}

test("strength depends on horizontal distance and 3D viewing angle", () => {
    const [spot] = traceSpots([item("photo", 0, 0)], 0);
    const [photo] = spot.memories;
    assert.equal(traceStrength([0, 2, 0], forward, photo), 1);
    assert.equal(traceStrength([1.5, 1.5, 0], forward, photo), 0);
    assert.equal(traceStrength([0, 1.5, 0], [0, 1, 0], photo), 0);
    assert.ok(traceStrength([0.5, 1.5, 0], forward, photo) > 0.7);
});

test("standing spots group clip frames by position while photos remain separate", () => {
    const memories = [];
    for (const [z, count] of [[-1, 11], [0, 5], [1, 5]]) {
        for (let i = 0; i < count; i++) {
            const index = memories.length;
            memories.push(item(String(index), i * 0.01, z, { clip: { id: "nov18", index }, status: z === 1 ? "pinned" : "placed" }));
        }
    }
    memories.push(item("unplaced", 0, 0, { status: "unplaced" }), item("photo", 0, 0));
    const spots = traceSpots(memories, 0);
    assert.deepEqual(spots.filter(spot => spot.clipId).map(spot => spot.memories.length), [11, 5, 5]);
    assert.equal(spots.length, 4);
    assert.equal(spots.find(spot => spot.position[2] === 1).approximate, true);
});

test("choosing a clip frame uses the direction, with a pinned opacity cap", () => {
    const clip = { id: "clip", t: 77.1, index: 0 };
    const spots = traceSpots([
        item("photo", 0, 0, { clip, status: "pinned" }),
        item("side", 0, 0, { clip: { ...clip, index: 1 }, heading: Math.PI / 2 }),
    ], 0);
    assert.equal(nearestHeading(spots[0], forward).item.id, "photo");
    assert.equal(nearestHeading(spots[0], [-1, 0, 0]).item.id, "side");
    assert.equal(strongestTrace(spots, [0, 1.5, 0], forward).opacity, 0.85);
});

test("the date pill preserves the captured date, optional time and video timestamp", () => {
    const now = new Date(2026, 11, 7);
    assert.deepEqual(memoryDate(item("photo", 0, 0, { taken_at: "2026-11-30T01:05:58-06:00" }), null, now), {
        label: "30 Nov, 1:05 am · 1 week ago", detail: "At the desk", announcement: "A memory from 30 Nov is here",
    });
    assert.equal(memoryDate(item("frame", 0, 0, { clip: { t: 77.1 }, status: "pinned" }), null, now).detail,
        "Video · 1:17 · roughly here");
    assert.equal(memoryDate(item("photo", 0, 0), null, now).label, "18 Nov · 3 weeks ago");
});

test("capture offset controls the calendar day and an offset-free time stays as written", () => {
    const instant = new Date("2026-12-07T02:00:00Z");
    const label = taken_at => memoryDate(item("photo", 0, 0, { taken_at }), null, instant).label;
    assert.equal(label("2026-12-06T01:05:58-06:00"), "6 Dec, 1:05 am · today");
    assert.equal(label("2026-12-06T07:05:58Z"), "6 Dec, 7:05 am · 1 day ago");
    const noOffset = item("photo", 0, 0, { taken_at: "2026-12-06T01:05:58" });
    assert.equal(memoryDate(noOffset, null, new Date(2026, 11, 7, 2)).label, "6 Dec, 1:05 am · 1 day ago");
});

test("settling needs a strong memory after a pause and re-arms once leaving its spot", () => {
    const [spot] = traceSpots([item("photo", 0, 0)], 0);
    const memory = spot.memories[0];
    const selection = { memory, strength: 0.6 };
    assert.equal(settleDecision({ memory, strength: 0.34 }, [0, 1.5, 0], null, 1200).memory, null);
    assert.equal(settleDecision(selection, [0.5, 1.5, 0], null, 600).delay, 400);
    assert.equal(settleDecision(selection, [0.5, 1.5, 0], null, 1200).delay, 0);
    assert.equal(settleDecision(selection, [0.5, 1.5, 0], spot, 2400).memory, null);
    const { locked } = settleDecision(null, [1.01, 1.5, 0], spot, 0);
    assert.equal(locked, null);
    assert.equal(settleDecision(selection, [0.5, 1.5, 0], locked, 1200).memory, memory);
});
