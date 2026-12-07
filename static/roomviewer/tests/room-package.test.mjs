import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { validateRoomPackage } from "../room-package.js";

const fixture = new URL("../../../demo/sample-package/room.json", import.meta.url);
const base = "http://localhost/room/";
const sample = () => JSON.parse(readFileSync(fixture, "utf8"));

test("a required array must be present before loading the model", () => {
    const room = sample();
    delete room.things;
    assert.throws(() => validateRoomPackage(room, base), /invalid things/);
});

test("only the invalid pose is removed from the room's placements", () => {
    const room = sample();
    const invalid = room.memories.find(item => item.placement.status === "placed");
    invalid.placement.world_from_cam_gl = Array(16).fill("1");
    const warnings = [];
    const result = validateRoomPackage(room, base, (...parts) => warnings.push(parts));
    assert.equal(result.memories.find(item => item.id === invalid.id).placement.status, "unplaced");
    assert.equal(invalid.placement.status, "placed");
    assert.deepEqual(warnings, [["Skipping memory with invalid pose:", invalid.id]]);
    assert.equal(result.memories.filter(item => item.placement.status === "placed").length, 2);
});
