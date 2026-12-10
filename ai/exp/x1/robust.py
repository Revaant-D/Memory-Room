"""X1's robustness rules for stage 1's outputs on a new capture (fixed before use, not tuned on results)."""

MIN_SCALE, MAX_SCALE, MAX_REL_SE = 0.5, 2.0, 0.1


def usable_fit(row):
    """A depth-check row's linear depth fit is usable if its scale is in [0.5, 2] and well determined."""
    a, se = row.get("scale"), row.get("scale_se")
    if a is None:
        return False
    return MIN_SCALE <= a <= MAX_SCALE and (se is None or se < MAX_REL_SE * a)


def filtered_rows(rows):
    """The rows with an unusable fit lose their fit, so aligned_points falls back to the Sim3."""
    return [r if usable_fit(r) else {k: v for k, v in r.items() if k not in ("scale", "shift")} for r in rows]


def dropped(rows):
    return [r["name"] for r in rows if "scale" in r and not usable_fit(r)]
