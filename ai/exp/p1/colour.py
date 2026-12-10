"""Report 19's camera colour models, fitted in log-linear RGB (P1, D1 and painter variant b).

    log I(photo p, channel c, texel t) = a(t, c) + g(p, c) + v(r) + q(p, c; x, y) + lamp(p; d)

- a: the surface's log colour per texel (the "albedo" of the fit; it includes the real shading);
- g: gain, one per photo (`gain1`) or one per photo and channel (`gainc`);
- v: one radial fall-off shared by every photo and channel, a r^2 + b r^4 (`radial`);
- q: a per-photo, per-channel quadratic field in image coordinates, ridge-penalised (`quad`);
- lamp: per photo whose frame holds the ceiling lamp, a smooth bump around the lamp's image
  position, three fixed widths, shared by the channels, ridge-penalised (`lamp`).

Image coordinates x, y are centred on the principal point and scaled by the half-diagonal (r = 1 at a corner).
Solved by alternating: the camera terms by weighted ridge least squares (normal equations, a few
thousand unknowns at most), then each texel's log colour as a weighted mean; Huber weights throughout.
"""
import numpy as np
import scipy.sparse as sp

LEVELS = {
    "none": (),
    "gain1": ("gain1",),
    "gainc": ("gainc",),
    "gainc+radial": ("gainc", "radial"),
    "gainc+quad": ("gainc", "quad"),
    "gainc+radial+quad": ("gainc", "radial", "quad"),
    "gainc+radial+quad+lamp": ("gainc", "radial", "quad", "lamp"),
}
LAMP_WIDTHS = (0.08, 0.16, 0.32)   # in half-diagonal units
RIDGE = {"quad": 2000.0, "lamp": 500.0, "gain1": 1e-6, "gainc": 1e-6, "radial": 1e-6}
HUBER = 0.05                       # log units (about 5%)


class Obs:
    """Observations for the fit: tex (int), view (int), x, y (image coords), logc (n, 3),
    lampd (n,) image distance to the lamp (inf where the photo's frame doesn't hold it)."""

    def __init__(self, tex, view, x, y, logc, lampd=None):
        self.tex = np.asarray(tex, np.int64)
        self.view = np.asarray(view, np.int64)
        self.x = np.asarray(x, np.float64)
        self.y = np.asarray(y, np.float64)
        self.logc = np.asarray(logc, np.float64)
        self.lampd = np.full(len(self.tex), np.inf) if lampd is None else np.asarray(lampd, np.float64)

    def take(self, sel):
        return Obs(self.tex[sel], self.view[sel], self.x[sel], self.y[sel], self.logc[sel], self.lampd[sel])

    def __len__(self):
        return len(self.tex)


class Layout:
    """Column layout of the camera parameters for `terms` over `n_views` photos."""

    def __init__(self, terms, n_views):
        self.terms, self.n = tuple(terms), n_views
        self.slices, k = {}, 0
        sizes = {"gain1": n_views, "gainc": 3 * n_views, "radial": 2, "quad": 15 * n_views,
                 "lamp": len(LAMP_WIDTHS) * n_views}
        for t in self.terms:
            self.slices[t] = slice(k, k + sizes[t])
            k += sizes[t]
        self.size = k

    def ridge(self):
        r = np.zeros(self.size)
        for t, s in self.slices.items():
            r[s] = RIDGE[t]
        return r

    def matrix(self, o):
        """Sparse design matrix, rows ordered (sample, channel): row = 3 i + c."""
        n = len(o)
        rows, cols, vals = [], [], []
        base = 3 * np.arange(n)
        r2 = o.x ** 2 + o.y ** 2
        for t, s in self.slices.items():
            for c in range(3):
                rr = base + c
                if t == "gain1":
                    rows.append(rr); cols.append(s.start + o.view); vals.append(np.ones(n))
                elif t == "gainc":
                    rows.append(rr); cols.append(s.start + 3 * o.view + c); vals.append(np.ones(n))
                elif t == "radial":
                    rows += [rr, rr]; cols += [np.full(n, s.start), np.full(n, s.start + 1)]; vals += [r2, r2 * r2]
                elif t == "quad":
                    f = (o.x, o.y, o.x * o.x, o.x * o.y, o.y * o.y)
                    for j, fj in enumerate(f):
                        rows.append(rr); cols.append(s.start + 15 * o.view + 5 * c + j); vals.append(fj)
                elif t == "lamp":
                    fin = np.isfinite(o.lampd)
                    for j, wj in enumerate(LAMP_WIDTHS):
                        rows.append(rr[fin]); cols.append(s.start + len(LAMP_WIDTHS) * o.view[fin] + j)
                        vals.append(np.exp(-(o.lampd[fin] / wj) ** 2))
        if not rows:
            return sp.csr_matrix((3 * n, max(self.size, 1)))
        return sp.csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))),
                             shape=(3 * n, max(self.size, 1)))


def _solve(A, y, w, ridge, fixed_mask=None, fixed=None):
    """Weighted ridge least squares on the columns not fixed."""
    Aw = A.multiply(w[:, None]).tocsr()
    AtA = (A.T @ Aw).toarray()
    Aty = A.T @ (w * y)
    if fixed_mask is not None and fixed_mask.any():
        free = ~fixed_mask
        Aty = Aty[free] - AtA[np.ix_(free, fixed_mask)] @ fixed
        AtA = AtA[np.ix_(free, free)]
        th = np.zeros(A.shape[1])
        th[fixed_mask] = fixed
        th[free] = np.linalg.solve(AtA + np.diag(ridge[free] + 1e-9), Aty)
        return th
    return np.linalg.solve(AtA + np.diag(ridge + 1e-9), Aty)


def _texel_mean(tex, val, w, n_tex):
    den = np.bincount(tex, w, n_tex)
    out = np.stack([np.bincount(tex, w * val[:, c], n_tex) for c in range(3)], 1)
    return out / np.maximum(den, 1e-12)[:, None], den


def fit(o, level, n_views, n_tex, iters=30):
    """Fit `level` on observations `o`. Returns dict(theta, albedo (n_tex, 3), seen (n_tex) counts, layout)."""
    lay = Layout(LEVELS[level], n_views)
    A = lay.matrix(o) if lay.size else None
    theta = np.zeros(lay.size)
    w = np.ones(3 * len(o))
    y = o.logc.reshape(-1)
    pred = np.zeros_like(y)
    ridge = lay.ridge()
    for it in range(iters):
        wt = w.reshape(-1, 3).mean(1)
        alb, den = _texel_mean(o.tex, (y - pred).reshape(-1, 3), wt, n_tex)
        if A is None:
            res = y - alb[o.tex].reshape(-1)
        else:
            theta = _solve(A, y - alb[o.tex].reshape(-1), w, ridge)
            pred = A @ theta
            res = y - pred - alb[o.tex].reshape(-1)
        w = np.minimum(1.0, HUBER / np.maximum(np.abs(res), 1e-12))
        if A is None:
            break
    # gauge: mean gain 0 per channel, moved into the albedo
    if "gainc" in lay.slices:
        s = lay.slices["gainc"]
        g = theta[s].reshape(-1, 3)
        used = np.bincount(o.view, minlength=n_views) > 0
        m = g[used].mean(0)
        g[used] -= m
        theta[s] = g.reshape(-1)
        alb = alb + m
    seen = np.bincount(o.tex, minlength=n_tex)
    return dict(theta=theta, albedo=alb, seen=seen, layout=lay, level=level)


def fold_in(model, o, iters=10):
    """Fit only the photos' own terms (gain, quad, lamp) of `model` for observations `o` of new photos,
    keeping the albedo and the shared radial term fixed. Returns theta for the full layout."""
    lay = model["layout"]
    if not lay.size:
        return model["theta"]
    A = lay.matrix(o)
    y = o.logc.reshape(-1) - model["albedo"][o.tex].reshape(-1)
    fixed_mask = np.zeros(lay.size, bool)
    if "radial" in lay.slices:
        fixed_mask[lay.slices["radial"]] = True
    # columns of photos not in `o` are irrelevant: fix them at the model's values
    used = np.unique(o.view)
    for t, s in lay.slices.items():
        if t == "radial":
            continue
        per = (s.stop - s.start) // lay.n
        cols = np.arange(s.start, s.stop).reshape(lay.n, per)
        mask_unused = np.ones(lay.n, bool)
        mask_unused[used] = False
        fixed_mask[cols[mask_unused].ravel()] = True
    ridge = lay.ridge()
    w = np.ones(len(y))
    theta = model["theta"].copy()
    for _ in range(iters):
        theta = _solve(A, y, w, ridge, fixed_mask, theta[fixed_mask])
        res = y - A @ theta
        w = np.minimum(1.0, HUBER / np.maximum(np.abs(res), 1e-12))
    return theta


def predict(model, o, theta=None):
    """Predicted log colour (n, 3) of observations `o`."""
    lay = model["layout"]
    p = model["albedo"][o.tex].copy()
    if lay.size:
        p += (lay.matrix(o) @ (model["theta"] if theta is None else theta)).reshape(-1, 3)
    return p


def camera_term(model, o, theta=None):
    """The camera part only (n, 3): what to subtract from a photo's log colour to get the surface's."""
    lay = model["layout"]
    if not lay.size:
        return np.zeros((len(o), 3))
    return (lay.matrix(o) @ (model["theta"] if theta is None else theta)).reshape(-1, 3)


LUMA = np.array([0.2126, 0.7152, 0.0722])


def errors(logp, logo):
    """Per-sample brightness and chroma error of predicted vs observed log-linear colours:
    brightness = |L_pred / L_obs - 1| on linear luminance; chroma = the RMS over channels of the log
    error after removing its mean (a relative colour shift)."""
    lp, lo = np.exp(logp) @ LUMA, np.exp(logo) @ LUMA
    bright = np.abs(lp / lo - 1)
    e = logp - logo
    chroma = np.sqrt(((e - e.mean(1, keepdims=True)) ** 2).mean(1))
    return bright, chroma


def summary(x):
    x = np.asarray(x)
    return float(np.median(x)), float(np.quantile(x, 0.9))
