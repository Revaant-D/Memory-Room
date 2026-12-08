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

export function captureRequestFor(thing, requests) {
    if (thing.status !== "stand_in" || !thing.needs_closeup) return undefined;
    return requests?.find(request => request.target === "thing:" + thing.id && request.status === "open");
}

export function closeupLink(value, base) {
    if (!value) return undefined;
    try {
        const url = new URL(value, base);
        if (["http:", "https:"].includes(url.protocol) && url.origin === new URL(base).origin) return url.href;
    } catch {
        return undefined;
    }
}

export function builtThingLabel(thing) {
    const { used, taken_at } = thing.built_from ?? {};
    if (!Number.isSafeInteger(used) || used < 1) return "Built from close-ups";
    const date = /^\d{4}-\d{2}-\d{2}/.exec(taken_at)?.[0];
    const day = date && new Date(date);
    const label = "Built from " + used + (used === 1 ? " close-up" : " close-ups");
    return day && Number.isFinite(day.getTime())
        ? label + ", " + new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", timeZone: "UTC" }).format(day)
        : label;
}
