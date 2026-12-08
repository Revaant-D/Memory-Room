import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { builtThingLabel, captureRequestFor, closeupLink, matchThingNodes } from "../thing-matching.js";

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

test("a stand-in uses its own open request and a same-origin add link", () => {
    const thing = { id: "bed", status: "stand_in", needs_closeup: true };
    const request = { target: "thing:bed", status: "open", reason: "Get closer", add_url: "/versions/1/closeups/" };
    assert.equal(captureRequestFor(thing, [{ ...request, status: "done" }, request]), request);
    assert.equal(captureRequestFor({ ...thing, status: "built" }, [request]), undefined);
    const base = "https://example.com/rooms/1/";
    assert.equal(closeupLink(request.add_url, base), "https://example.com/versions/1/closeups/");
    for (const value of [undefined, "javascript:alert(1)", "https://other.example/"]) {
        assert.equal(closeupLink(value, base), undefined);
    }
});

test("a built thing captions the number of close-ups used and their capture date", () => {
    assert.equal(builtThingLabel({ built_from: { frames: 30, used: 24, taken_at: "2026-12-07" } }),
        "Built from 24 close-ups, 7 Dec");
    assert.equal(builtThingLabel({ built_from: { used: 1 } }), "Built from 1 close-up");
});
