export function packageUrls(pageUrl, pkg, room) {
    const base = new URL(pkg, pageUrl);
    if (!base.pathname.endsWith("/")) base.pathname += "/";
    return {
        packageBaseUrl: base.href,
        roomJsonUrl: room ? new URL(room, pageUrl).href : new URL("room.json", base).href,
    };
}

export function levelLabel(level, cameras, note) {
    // A quick build (ai/exp/q1) says how it was made: "Quick shape, built in N min from N photos."
    if (typeof note === "string" && note.startsWith("Quick shape")) {
        return note.split(". ")[0] + " · grey, not painted";
    }
    if (level === "painted") return "Painted (rough preview)";
    if (level === "filled") return "Filled (labelled)";
    const count = cameras.filter(camera => camera.role === "capture").length;
    return "Shape from " + count + " photos · painting in progress";
}

// A package painted with --fill (ai/exp/p1/fill.py) records each surface's filled share: the legend says so,
// with the largest share, so filled colour is never shown as if a photo saw it.
export function fillLegend(surfaces) {
    const shares = (Array.isArray(surfaces) ? surfaces : [])
        .map(surface => surface?.filled)
        .filter(share => typeof share === "number" && Number.isFinite(share) && share > 0);
    if (!shares.length) return null;
    const most = Math.round(100 * Math.max(...shares));
    return "Flat colour: not seen by any photo (filled; up to " + most + "% of a surface)";
}

export function introCaption(room, hasPhoto) {
    const count = room.cameras.filter(camera => camera.role === "capture").length;
    const sample = room.version.pipeline === "sample-generator";
    const lead = sample ? "Made-up sample room."
        : room.version.source === "photos" && count
            ? "Built by AI from " + count + " phone " + (count === 1 ? "photo." : "photos.")
            : "Built by AI from a room capture.";
    if (!hasPhoto) return lead;
    return lead + (sample ? " Open Memories to step into a sample photo."
        : " Your photos sit where they were taken. Open Memories to step in.");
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

export const fovTangent = degrees => Math.tan(degrees * Math.PI / 360);
export const tangentFov = tangent => Math.atan(tangent) * 360 / Math.PI;

export function photoLayout(vfov, aspect, canvasWidth, canvasHeight, scale = 1.35) {
    const t = fovTangent(vfov);
    const tangent = scale * t * Math.max(1, aspect * canvasHeight / canvasWidth);
    const height = canvasHeight * t / tangent;
    const width = height * aspect;
    return {
        tangent, fov: tangentFov(tangent), width, height,
        left: (canvasWidth - width) / 2, top: (canvasHeight - height) / 2,
    };
}

export function projectCameraPoint([x, y, z], width, height, focalPixels) {
    return [width / 2 - x * focalPixels / z, height / 2 + y * focalPixels / z];
}

export function poseFromRowMajor(matrix) {
    const [a, b, c, x, d, e, f, y, g, h, i, z] = matrix;
    const determinant = a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g);
    if (Math.abs(determinant - 1) > 0.001 || !Number.isFinite(determinant)) {
        throw new Error("Camera rotation determinant must be +1");
    }
    // Choose the largest quaternion component as the denominator for stability.
    const candidates = [1 + a - e - i, 1 - a + e - i, 1 - a - e + i, 1 + a + e + i];
    const dominant = candidates.indexOf(Math.max(...candidates));
    const q = [
        [candidates[0], b + d, c + g, h - f],
        [b + d, candidates[1], f + h, c - g],
        [c + g, f + h, candidates[2], d - b],
        [h - f, c - g, d - b, candidates[3]],
    ][dominant];
    const norm = Math.hypot(...q) * (q[3] < 0 ? -1 : 1);
    return { position: [x, y, z], quaternion: q.map(value => value / norm) };
}

const identity = Object.freeze([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]);

function alignmentTo(source, reference) {
    const matrix = source.transform_to_reference;
    if (source.aligned_to !== reference.id || matrix?.length !== 16 || !matrix.every(Number.isFinite)) {
        return null;
    }
    return matrix;
}

export function frameMapping(from, to) {
    if (!from?.id || !to?.id) return null;
    if (from.id === to.id) return identity;
    const forward = alignmentTo(from, to);
    if (forward) return forward;
    const reverse = alignmentTo(to, from);
    if (!reverse) return null;
    // A similarity's linear inverse is the transpose divided by squared scale.
    const [a, b, c, x, d, e, f, y, g, h, i, z] = reverse;
    const scaleSquared = a * a + d * d + g * g;
    if (!scaleSquared) return null;
    return [
        a, d, g, -(a * x + d * y + g * z),
        b, e, h, -(b * x + e * y + h * z),
        c, f, i, -(c * x + f * y + i * z),
    ].map(value => value / scaleSquared).concat([0, 0, 0, 1]);
}
