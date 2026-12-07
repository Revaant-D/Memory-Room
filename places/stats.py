"""The data feature: numbers about a place's memories and versions.

- memories_by_date: the memories grouped by the day they were taken;
- status_badges: where each memory stands in each version (refusals included);
- filter_memories: by kind and by a date range;
- version_stats: how many memories are placed, pinned and unplaced in a
  version, and the median placement quality;
- compare: what differs between two versions of the same place.

Quality medians mix methods only when there is one method; CONTRACT.md says
statistics compare within one method, so the page names the methods counted.
"""

from datetime import date
from statistics import median

from django.utils import timezone

from places.models import Memory, Placement

KINDS = {kind for kind, _ in Memory.KINDS}


def _day(text):
    try:
        return date.fromisoformat(text) if text else None
    except (TypeError, ValueError):
        return None


def filter_memories(queryset, kind=None, date_from=None, date_to=None):
    """Memories of one kind and taken within [date_from, date_to] (days, inclusive).
    Unknown or unreadable values filter nothing."""
    if kind in KINDS:
        queryset = queryset.filter(kind=kind)
    start, end = _day(date_from), _day(date_to)
    if start:
        queryset = queryset.filter(taken_at__date__gte=start)
    if end:
        queryset = queryset.filter(taken_at__date__lte=end)
    return list(queryset)


def memories_by_date(memories):
    """[{"date": date or None, "memories": [...]}, ...], oldest first, undated last."""
    groups = {}
    for memory in memories:
        day = timezone.localtime(memory.taken_at).date() if memory.taken_at else None
        groups.setdefault(day, []).append(memory)
    dated = sorted(d for d in groups if d is not None)
    ordered = [{"date": d, "memories": groups[d]} for d in dated]
    if None in groups:
        ordered.append({"date": None, "memories": groups[None]})
    return ordered


def status_badges(memory):
    """[{"status", "text", "version_id"}, ...]: one per placement, and "Not placed
    in <version>" for each version whose latest job for this memory was a refusal
    (the AI's answer; a refusal stores no placement). An unplaced badge is where
    the by-hand fallback is offered. Expects placements__version and
    jobs__version prefetched."""
    placements = list(memory.placements.all())
    badges = [
        {"status": p.status, "version_id": p.version_id,
         "text": f"{p.get_status_display()}{' by hand' if p.placed_by == 'person' else ''} in {p.version.label}"}
        for p in placements
    ]
    placed_in = {p.version_id for p in placements}
    latest = {}
    for job in memory.jobs.all():  # newest first
        if job.kind == "place_memory":
            latest.setdefault(job.version_id, job)
    for version_id, job in latest.items():
        if version_id not in placed_in and job.refused:
            badges.append({"status": "unplaced", "version_id": version_id, "text": f"Not placed in {job.version.label}"})
    return badges


def _median(values):
    values = [v for v in values if isinstance(v, (int, float)) and not isinstance(v, bool)]
    if not values:
        return None
    middle = median(values)
    return round(middle, 2) if isinstance(middle, float) else middle


def version_stats(version):
    placements = list(Placement.objects.filter(version=version))
    counts = {status: 0 for status, _ in Placement.STATUSES}
    for placement in placements:
        counts[placement.status] = counts.get(placement.status, 0) + 1
    shown = [p for p in placements if p.status != "unplaced"]
    qualities = [p.quality or {} for p in shown]
    return {
        **counts,
        "total": len(placements),
        "median_inliers": _median([q.get("inliers") for q in qualities]),
        "median_reproj_px": _median([q.get("reproj_px") for q in qualities]),
        "methods": sorted({q.get("method") for q in qualities if q.get("method")}),
    }


def compare(a, b):
    """What differs between versions a and b of one place."""
    in_a = {p.memory_id for p in Placement.objects.filter(version=a)}
    in_b = {p.memory_id for p in Placement.objects.filter(version=b)}
    memories = {m.pk: m for m in Memory.objects.filter(pk__in=in_a | in_b)}

    def ordered(ids):
        return sorted((memories[i] for i in ids), key=lambda m: (m.taken_at is None, m.taken_at or 0, m.pk))

    return {
        "a": a,
        "b": b,
        "only_a": ordered(in_a - in_b),
        "only_b": ordered(in_b - in_a),
        "both": ordered(in_a & in_b),
        "counts": {"a": version_stats(a), "b": version_stats(b)},
        "same_frame": bool(a.frame_id) and a.frame_id == b.frame_id,
    }
