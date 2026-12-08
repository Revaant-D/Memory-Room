function numbers(value, length) {
    return Array.isArray(value) && value.length === length && value.every(Number.isFinite);
}

function text(value) {
    return typeof value === "string" && value.length > 0;
}

function url(value, base) {
    if (!text(value)) return false;
    try {
        new URL(value, base);
        return true;
    } catch {
        return false;
    }
}

export function validateRoomPackage(room, base, warn = console.warn) {
    if (!["room-package/1", "room-package/1.1"].includes(room?.contract)) throw new Error("Unsupported room package");
    const checks = {
        version: text(room.version?.label),
        frame: text(room.frame?.id),
        bounds: numbers(room.bounds?.min, 3) && numbers(room.bounds?.max, 3),
        start_view: numbers(room.start_view?.position, 3) && numbers(room.start_view?.target, 3),
        floor_y: Number.isFinite(room.floor_y),
        eye_height: Number.isFinite(room.eye_height),
        shell: url(room.shell?.file, base) && text(room.shell?.level)
            && (room.shell.note == null || typeof room.shell.note === "string"),
        things_file: room.things_file == null || url(room.things_file, base),
        surfaces: Array.isArray(room.surfaces) && room.surfaces.every(surface =>
            text(surface?.mesh_name) && Array.isArray(surface.polygon) && surface.polygon.length >= 3
            && surface.polygon.every(point => numbers(point, 3))),
        things: Array.isArray(room.things) && room.things.every(thing =>
            text(thing?.id) && (!thing.box || (numbers(thing.box.center, 3)
                && numbers(thing.box.size, 3) && Number.isFinite(thing.box.yaw_deg)))),
        cameras: Array.isArray(room.cameras) && room.cameras.every(camera =>
            camera && (camera.role !== "capture" || numbers(camera.world_from_cam_gl, 16))),
        memories: Array.isArray(room.memories) && room.memories.every(item =>
            text(item?.id) && (item.image == null || url(item.image, base))
            && (item.thumb == null || url(item.thumb, base)) && (item.video == null || url(item.video, base))),
    };
    const invalid = Object.keys(checks).find(key => !checks[key]);
    if (invalid) throw new Error("Room manifest is missing or has invalid " + invalid);
    const memories = room.memories.map(item => {
        const pose = item.placement;
        if (!["placed", "pinned"].includes(pose?.status)) return item;
        if (numbers(pose.world_from_cam_gl, 16) && pose.vfov_deg > 0 && pose.vfov_deg < 180
            && Number.isFinite(pose.aspect) && pose.aspect > 0) return item;
        warn("Skipping memory with invalid pose:", item.id);
        return { ...item, placement: { ...pose, status: "unplaced" } };
    });
    return { ...room, memories };
}
