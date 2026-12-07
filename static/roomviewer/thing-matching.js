export function matchThingNodes(things, root) {
    if (!root) return [];
    const nodes = new Map();
    function visit(node) {
        const name = node.userData?.name || node.name;
        if (name && !nodes.has(name)) nodes.set(name, node);
        for (const child of node.children ?? []) visit(child);
    }
    visit(root);
    return things.filter(thing => thing.kind === "mesh" && nodes.has(thing.id))
        .map(thing => ({ thing, node: nodes.get(thing.id) }));
}
