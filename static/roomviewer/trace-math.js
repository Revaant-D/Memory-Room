import { clamp, poseFromRowMajor } from "./roommath.js";

export const traceConfig = Object.freeze({
    patchRadius: 0.35, floorOffset: 0.005, groupRadius: 0.4,
    patchColor: "#ffc565", patchAlpha: 0.55, pinnedPatchScale: 0.6,
    ringWidth: 0.12, ringSegments: 12, ringDuty: 0.55, patchSegments: 32,
    nearDistance: 0.3, farDistance: 1, nearAngle: 15, farAngle: 35,
    pinnedOpacity: 0.85, activeStrength: 0.05, pillStrength: 0.8,
    preloadDistance: 1.5, maxTextures: 4,
    depthSize: 512, projectorNear: 0.025, projectorFar: 50, depthBias: 0.025,
    facingMin: 0, feather: 0.08, photoFadeMs: 300, frameFadeMs: 150,
    glideMs: 1200, settleMs: 800, stillMs: 1000, settleStrength: 0.35,
    releaseDistance: 1, releaseHeightMs: 300,
    outlineColor: "#ffcf7a", outlineAlpha: 0.5, outlineDistance: 3, outlineAngle: 40,
    outlineLimit: 2, outlineFadeMs: 300, outlineWidth: 0.012, outlineFadeStrength: 0.5,
    outlineDashes: 16, outlineDashDuty: 0.55,
    clickSlop: 6, minPatchTarget: 28, maxPatchTarget: 84, patchNeighbourDiameter: 1.9,
});

export function smoothstep(a, b, value) {
    const t = clamp((value - a) / (b - a), 0, 1);
    return t * t * (3 - 2 * t);
}

export function horizontalDistance(a, b) {
    return Math.hypot(a[0] - b[0], a[2] - b[2]);
}

export function angleBetween(a, b) {
    const dot = a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
    return Math.acos(clamp(dot, -1, 1)) * 180 / Math.PI;
}

export function traceStrength(position, direction, memory) {
    const { farDistance, nearDistance, farAngle, nearAngle } = traceConfig;
    return smoothstep(farDistance, nearDistance, horizontalDistance(position, memory.position))
        * smoothstep(farAngle, nearAngle, angleBetween(direction, memory.direction));
}

export function traceSpots(memories, floor) {
    const spots = [];
    const ordered = [...memories].sort((a, b) => (a.clip?.index ?? 0) - (b.clip?.index ?? 0));
    for (const item of ordered) {
        const { placement } = item;
        if (!item.image || !["placed", "pinned"].includes(placement?.status) || item.kind === "video") continue;
        const matrix = placement.world_from_cam_gl;
        let pose;
        try {
            pose = poseFromRowMajor(matrix);
        } catch {
            continue;
        }
        const memory = { ...pose, item, direction: [-matrix[2], -matrix[6], -matrix[10]] };
        const clipId = item.kind === "video_frame" ? item.clip?.id : undefined;
        const closest = clipId == null ? undefined : spots
            .filter(spot => spot.clipId === clipId && horizontalDistance(spot.position, pose.position) <= traceConfig.groupRadius)
            .sort((a, b) => horizontalDistance(a.position, pose.position) - horizontalDistance(b.position, pose.position))[0];
        const spot = closest ?? { clipId, memories: [], position: [0, floor, 0], approximate: true };
        if (!closest) spots.push(spot);
        spot.memories.push(memory);
        const n = spot.memories.length;
        for (const i of [0, 2]) spot.position[i] += (pose.position[i] - spot.position[i]) / n;
        spot.approximate &&= placement.status === "pinned";
        memory.spot = spot;
    }
    return spots;
}

export function nearestHeading(spot, direction) {
    return spot.memories.reduce((best, memory) =>
        angleBetween(direction, memory.direction) < angleBetween(direction, best.direction) ? memory : best);
}

export function strongestTrace(spots, position, direction) {
    let best;
    let strength = traceConfig.activeStrength;
    for (const spot of spots) {
        for (const memory of spot.memories) {
            const score = traceStrength(position, direction, memory);
            const closerHeading = score === strength && best
                && angleBetween(direction, memory.direction) < angleBetween(direction, best.direction);
            if (score > strength || closerHeading) {
                best = memory;
                strength = score;
            }
        }
    }
    if (!best) return null;
    const opacity = best.item.placement.status === "pinned" ? Math.min(traceConfig.pinnedOpacity, strength) : strength;
    return { memory: best, strength, opacity };
}

export function settleDecision(selection, position, lastSpot, idleMs) {
    const locked = lastSpot && horizontalDistance(position, lastSpot.position) <= traceConfig.releaseDistance
        ? lastSpot : null;
    const memory = selection?.strength >= traceConfig.settleStrength && selection.memory.spot !== locked
        ? selection.memory : null;
    return { locked, memory, delay: memory ? Math.max(0, traceConfig.stillMs - idleMs) : null };
}

export function memoryDate(item, capturedAt, now = new Date()) {
    const value = item.taken_at || capturedAt || "";
    const [, year, month, day, hour, minute, zone, sign, offsetHours, offsetMinutes] =
        /^(\d{4})-(\d\d)-(\d\d)(?:[T ](\d\d):(\d\d)(?::\d\d(?:\.\d+)?)?(Z|([+-])(\d\d):?(\d\d))?)?$/.exec(value) ?? [];
    const date = year ? new Date(Date.UTC(+year, +month - 1, +day)) : null;
    let label = "Date unknown";
    if (date) {
        label = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", timeZone: "UTC" }).format(date);
        if (hour != null) label += `, ${+hour % 12 || 12}:${minute} ${+hour < 12 ? "am" : "pm"}`;
        // Count calendar days in the same clock that supplied the capture date.
        const offset = sign ? (+offsetHours * 60 + +offsetMinutes) * (sign === "-" ? -1 : 1) : 0;
        const captureNow = new Date(now.getTime() + offset * 60_000);
        const today = zone ? Date.UTC(captureNow.getUTCFullYear(), captureNow.getUTCMonth(), captureNow.getUTCDate())
            : Date.UTC(now.getFullYear(), now.getMonth(), now.getDate());
        const days = (date.getTime() - today) / 86400000;
        const units = Math.abs(days) >= 7 ? "week" : "day";
        const relative = units === "week" ? Math.round(days / 7) : days;
        label += " · " + (relative === 0 ? "today" : new Intl.RelativeTimeFormat("en").format(relative, units));
    }
    let detail = item.title || "";
    if (item.kind === "video_frame" && Number.isFinite(item.clip?.t)) {
        const seconds = Math.max(0, Math.floor(item.clip.t));
        detail = `Video · ${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
    }
    if (item.placement.status === "pinned") detail += (detail ? " · " : "") + "roughly here";
    return { label, detail, announcement: date
        ? "A memory from " + new Intl.DateTimeFormat("en-GB", {
            day: "numeric", month: "short", timeZone: "UTC",
        }).format(date) + " is here" : "A memory is here" };
}
