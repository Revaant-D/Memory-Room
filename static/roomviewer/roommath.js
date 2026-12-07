export function packageUrls(pageUrl, pkg, room) {
    const base = new URL(pkg, pageUrl);
    if (!base.pathname.endsWith("/")) base.pathname += "/";
    return {
        packageBaseUrl: base.href,
        roomJsonUrl: room ? new URL(room, pageUrl).href : new URL("room.json", base).href,
    };
}

export function levelLabel(level, cameras) {
    if (level === "painted") return "Painted (rough preview)";
    if (level === "filled") return "Filled (labelled)";
    const count = cameras.filter(camera => camera.role === "capture").length;
    return "Shape from " + count + " photos · painting in progress";
}

export function clamp(value, min, max) {
    return Math.max(min, Math.min(max, value));
}

export function walkStart({ start_view, eye_height, bounds }) {
    const [x, , z] = start_view.target;
    return [
        clamp(x, bounds.min[0], bounds.max[0]),
        eye_height,
        clamp(z, bounds.min[2], bounds.max[2]),
    ];
}
