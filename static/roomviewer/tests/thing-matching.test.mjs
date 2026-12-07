import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { matchThingNodes } from "../thing-matching.js";

test("the fixture has a separate exact-name mesh node for each individual thing", () => {
    const location = new URL("./fixtures/object-room/", import.meta.url);
    const room = JSON.parse(readFileSync(new URL("room.json", location), "utf8"));
    const binary = readFileSync(new URL(room.things_file, location));
    const gltf = JSON.parse(binary.toString("utf8", 20, 20 + binary.readUInt32LE(12)));
    const matches = matchThingNodes(room.things, { children: gltf.nodes });
    assert.deepEqual(matches.map(({ thing, node }) => [thing.id, node.name]), [
        ["desk", "desk"], ["wedge", "wedge"], ["small-box", "small-box"],
    ]);
    assert.equal(new Set(matches.map(({ node }) => node.mesh)).size, 3);
});

test("matching prefers a source name and skips stand-ins and unmatched things", () => {
    const source = { name: "mesh_1", userData: { name: "chair" } };
    const choices = [{ id: "chair", kind: "mesh" }, { id: "desk", kind: "box" }, { id: "lamp", kind: "mesh" }];
    assert.deepEqual(matchThingNodes(choices, { children: [{ children: [source] }, { name: "desk" }] }),
        [{ thing: choices[0], node: source }]);
    assert.deepEqual(matchThingNodes(choices, undefined), []);
});
