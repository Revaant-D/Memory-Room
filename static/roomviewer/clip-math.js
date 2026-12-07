import { clamp, photoLayout, poseFromRowMajor } from "./roommath.js";

export function clipTimeline(memories, id) {
    const candidates = memories.filter(item => item.kind === "video_frame" && item.clip?.id === id);
    const ordered = candidates.filter(item => item.placement?.status === "placed" && item.image
        && Number.isInteger(item.clip.index) && Number.isFinite(item.clip.t) && item.clip.t >= 0)
        .sort((a, b) => a.clip.index - b.clip.index);
    const frames = [];
    for (const item of ordered) {
        if (frames.length && item.clip.t <= frames.at(-1).time) continue;
        const { world_from_cam_gl: matrix, vfov_deg: fov, aspect } = item.placement;
        if (matrix?.length !== 16 || !matrix.every(Number.isFinite) || !(fov > 0 && fov < 180)
            || !Number.isFinite(aspect) || aspect <= 0) continue;
        try {
            frames.push({ item, time: item.clip.t, ...poseFromRowMajor(matrix) });
        } catch {
            // A malformed frame cannot contribute a camera pose.
        }
    }
    return { frames, total: candidates.length };
}

export function clipSummary(timeline, hasVideo) {
    const count = timeline.frames.length;
    // The app's video entry can omit refused frames from its room manifest.
    if (hasVideo) return `${count} placed ${count === 1 ? "frame" : "frames"}`;
    return `${count} of ${timeline.total} frames placed`;
}

function lerp(a, b, t) {
    return a + (b - a) * t;
}

function slerp(a, b, t) {
    const dot = a.reduce((sum, component, i) => sum + component * b[i], 0);
    const sign = dot < 0 ? -1 : 1;
    const angle = Math.acos(clamp(Math.abs(dot), 0, 1));
    const sine = Math.sin(angle);
    const rotation = sine < 0.000001
        ? a.map((value, i) => lerp(value, sign * b[i], t))
        : a.map((value, i) => (Math.sin((1 - t) * angle) * value
            + Math.sin(t * angle) * sign * b[i]) / sine);
    const norm = Math.hypot(...rotation);
    return rotation.map(value => value / norm);
}

export function clipSample(frames, time, width, height) {
    const next = frames.findIndex(frame => frame.time > time);
    const a = next === -1 ? frames.at(-1) : frames[Math.max(0, next - 1)];
    const b = next <= 0 ? a : frames[next];
    const mix = a === b ? 0 : (time - a.time) / (b.time - a.time);
    const { vfov_deg: aFov, aspect: aAspect } = a.item.placement;
    const { vfov_deg: bFov, aspect: bAspect } = b.item.placement;
    const aLayout = photoLayout(aFov, aAspect, width, height);
    const bLayout = a === b ? aLayout : photoLayout(bFov, bAspect, width, height);
    return {
        a, b, mix, aLayout, bLayout,
        position: mix ? a.position.map((value, i) => lerp(value, b.position[i], mix)) : a.position,
        quaternion: mix ? slerp(a.quaternion, b.quaternion, mix) : a.quaternion,
        tangent: lerp(aLayout.tangent, bLayout.tangent, mix),
    };
}
