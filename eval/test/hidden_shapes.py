"""Procedural deformable-shape pairs with known dense correspondence.

Each pair consists of two closed, consistently oriented triangle meshes of
the same synthetic "creature" in two different poses, plus one noisy
per-vertex descriptor array per mesh.

* The creature is an elongated, nearly bilaterally symmetric body with a
  random set of mirrored bumps ("limbs"), mid-line bumps and one small
  asymmetric bump, defined over the unit sphere.
* Source and target are triangulated independently (different random
  vertex samplings of the sphere, the target about three times coarser), so
  no mesh isomorphism exists and the ground-truth vertex map is many-to-one.
* Each mesh is posed by its own strong non-rigid deformation (both ends
  articulated about joints by up to ~80 degrees around random axes, twist,
  gentle bending, smooth random displacement, anisotropic scaling) followed
  by a random similarity transform.
* Descriptors come from a random smooth field on the sphere that is nearly
  symmetric under the creature's left/right reflection (``asym`` controls
  how much of the antisymmetric part survives), plus a low-frequency drift
  field and i.i.d. noise that differ between the two meshes.
* In the partial setting a random spherical cap is cut out of the source.

Ground truth: source vertex i corresponds to the target vertex whose sphere
parameter is closest to source vertex i's sphere parameter; the continuous
ground-truth position (used for the smoothness reference) is the target
pose applied to source vertex i's point on the creature.

This copy is private to the hidden test split (eval/test/); the test seeds
live only in eval/test/evaluate.py. It is pure numpy/scipy.
"""

from __future__ import annotations

import numpy as np
from scipy.spatial import ConvexHull

DESCRIPTOR_DIM = 8

# Difficulty settings per experiment. n_source / n_target are the number of
# sphere samples before any partial cut.
EXPERIMENTS: dict[str, dict] = {
    "full_shape_matching": dict(
        n_source=96, n_target=32, asym=0.60, noise=0.40, drift=0.25, partial=0.0
    ),
    "noisy_descriptor_matching": dict(
        n_source=96, n_target=32, asym=0.20, noise=0.55, drift=0.30, partial=0.0
    ),
    "partial_to_full_matching": dict(
        n_source=128, n_target=32, asym=0.60, noise=0.40, drift=0.25, partial=0.25
    ),
}

_REFLECT = np.array([1.0, -1.0, 1.0])


# --------------------------------------------------------------------------
# sphere sampling and meshing
# --------------------------------------------------------------------------


def random_rotation(rng: np.random.Generator) -> np.ndarray:
    q = rng.normal(size=4)
    q /= np.linalg.norm(q)
    w, x, y, z = q
    return np.array(
        [
            [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
        ]
    )


def random_unit(rng: np.random.Generator, n: int) -> np.ndarray:
    v = rng.normal(size=(n, 3))
    return v / np.linalg.norm(v, axis=1, keepdims=True)


def fibonacci_sphere(n: int) -> np.ndarray:
    i = np.arange(n) + 0.5
    phi = np.arccos(1.0 - 2.0 * i / n)
    theta = np.pi * (1.0 + 5.0**0.5) * i
    return np.stack(
        [np.cos(theta) * np.sin(phi), np.sin(theta) * np.sin(phi), np.cos(phi)], axis=1
    )


def sample_sphere(n: int, rng: np.random.Generator, jitter: float = 0.3) -> np.ndarray:
    p = fibonacci_sphere(n) @ random_rotation(rng).T
    spacing = np.sqrt(4.0 * np.pi / n)
    t = rng.normal(size=p.shape) * jitter * spacing
    t -= np.sum(t * p, axis=1, keepdims=True) * p
    p = p + t
    return p / np.linalg.norm(p, axis=1, keepdims=True)


def sphere_mesh(points: np.ndarray) -> np.ndarray:
    """Outward-oriented triangulation of points on the unit sphere."""
    hull = ConvexHull(points)
    if len(hull.vertices) != len(points):
        raise ValueError("degenerate sphere sample")
    faces = np.asarray(hull.simplices, dtype=np.int64).copy()
    v0, v1, v2 = points[faces[:, 0]], points[faces[:, 1]], points[faces[:, 2]]
    normal = np.cross(v1 - v0, v2 - v0)
    flip = np.sum(normal * (v0 + v1 + v2), axis=1) < 0
    faces[flip] = faces[flip][:, [0, 2, 1]]
    return faces


# --------------------------------------------------------------------------
# creature body and poses
# --------------------------------------------------------------------------


def make_body(rng: np.random.Generator) -> dict:
    axes = np.array([1.6, 0.75, 0.6]) * np.exp(rng.normal(0.0, 0.08, 3))
    centers, heights, widths = [], [], []
    for _ in range(int(rng.integers(2, 4))):  # mirrored limb pairs
        while True:
            c = random_unit(rng, 1)[0]
            if 0.35 <= abs(c[1]) <= 0.9:
                break
        h = rng.uniform(0.15, 0.45)
        w = rng.uniform(0.25, 0.45)
        centers += [c, c * _REFLECT]
        heights += [h, h]
        widths += [w, w]
    for _ in range(int(rng.integers(1, 3))):  # mid-line bumps
        c = random_unit(rng, 1)[0]
        c[1] = 0.0
        c /= np.linalg.norm(c)
        centers.append(c)
        heights.append(rng.uniform(-0.1, 0.35))
        widths.append(rng.uniform(0.3, 0.5))
    centers.append(random_unit(rng, 1)[0])  # slight asymmetry
    heights.append(rng.uniform(0.03, 0.08))
    widths.append(0.4)
    return dict(
        axes=axes,
        centers=np.asarray(centers),
        heights=np.asarray(heights),
        widths=np.asarray(widths),
    )


def body_embed(u: np.ndarray, body: dict) -> np.ndarray:
    ang = np.arccos(np.clip(u @ body["centers"].T, -1.0, 1.0))
    rho = 1.0 + np.sum(body["heights"] * np.exp(-0.5 * (ang / body["widths"]) ** 2), axis=1)
    return u * body["axes"] * rho[:, None]


def make_pose(rng: np.random.Generator) -> dict:
    joints = []
    for side in (1.0, -1.0):  # one articulation joint towards each end
        beta = rng.uniform(0.0, 2.0 * np.pi)
        joints.append(
            dict(
                x0=side * rng.uniform(0.35, 0.75),
                side=side,
                axis=np.array([0.0, np.cos(beta), np.sin(beta)]),
                angle=rng.uniform(0.5, 1.4) * rng.choice([-1.0, 1.0]),
            )
        )
    return dict(
        joints=joints,
        kappa=rng.uniform(-0.4, 0.4),
        tau=rng.uniform(-0.8, 0.8),
        disp_centers=rng.normal(0.0, 0.8, (4, 3)),
        disp_vecs=rng.normal(0.0, 0.08, (4, 3)),
        aniso=np.exp(rng.normal(0.0, 0.06, 3)),
        rotation=random_rotation(rng),
        translation=rng.normal(0.0, 1.0, 3),
        scale=float(np.exp(rng.uniform(-0.3, 0.3))),
    )


def _rotate(v: np.ndarray, axis: np.ndarray, theta: np.ndarray) -> np.ndarray:
    """Rodrigues rotation of rows of v about a unit axis by per-row angles."""
    c, s = np.cos(theta)[:, None], np.sin(theta)[:, None]
    return v * c + np.cross(axis[None, :], v) * s + axis[None, :] * (v @ axis)[:, None] * (1.0 - c)


def apply_pose(p: np.ndarray, pose: dict) -> np.ndarray:
    x0 = p[:, 0].copy()
    q = p.copy()
    for j in pose["joints"]:  # smooth articulation of each end about a joint
        w = 1.0 / (1.0 + np.exp(-j["side"] * (x0 - j["x0"]) / 0.15))
        pivot = np.array([j["x0"], 0.0, 0.0])
        q = pivot + _rotate(q - pivot, j["axis"], w * j["angle"])
    x, y, z = q[:, 0], q[:, 1], q[:, 2]
    a = pose["tau"] * x0  # twist about the long axis
    y, z = y * np.cos(a) - z * np.sin(a), y * np.sin(a) + z * np.cos(a)
    k = pose["kappa"]  # gentle beam bending about the z axis
    if abs(k) > 1e-6:
        r = 1.0 / k
        theta = x * k
        x, y = (r - y) * np.sin(theta), r - (r - y) * np.cos(theta)
    q = np.stack([x, y, z], axis=1)
    d2 = np.sum((q[:, None, :] - pose["disp_centers"][None]) ** 2, axis=-1)
    q = q + np.sum(np.exp(-d2 / (2 * 0.5**2))[:, :, None] * pose["disp_vecs"][None], axis=1)
    q = q * pose["aniso"]
    return pose["scale"] * q @ pose["rotation"].T + pose["translation"]


# --------------------------------------------------------------------------
# descriptors
# --------------------------------------------------------------------------


def make_field(rng: np.random.Generator, dim: int, n_centers: int, width: float) -> dict:
    return dict(
        centers=random_unit(rng, n_centers),
        weights=rng.normal(size=(n_centers, dim)),
        width=width,
    )


def eval_field(u: np.ndarray, field: dict) -> np.ndarray:
    ang = np.arccos(np.clip(u @ field["centers"].T, -1.0, 1.0))
    return np.exp(-0.5 * (ang / field["width"]) ** 2) @ field["weights"]


def _near_symmetric(u: np.ndarray, field: dict, asym: float) -> np.ndarray:
    a = eval_field(u, field)
    b = eval_field(u * _REFLECT, field)
    return 0.5 * (a + b) + asym * 0.5 * (a - b)


def _standardiser(fn) -> tuple[np.ndarray, np.ndarray]:
    dense = fibonacci_sphere(2000)
    vals = fn(dense)
    return vals.mean(axis=0), vals.std(axis=0) + 1e-9


# --------------------------------------------------------------------------
# pair generation
# --------------------------------------------------------------------------


def _cut_cap(u: np.ndarray, faces: np.ndarray, center: np.ndarray, frac: float):
    """Remove a spherical cap covering ``frac`` of the sphere; keep the largest piece."""
    cos_r = 1.0 - 2.0 * frac
    inside = u @ center > cos_r
    keep = ~np.any(inside[faces], axis=1)
    faces = faces[keep]
    # largest edge-connected component of faces
    n_f = len(faces)
    parent = np.arange(n_f)

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    edge_owner: dict[tuple[int, int], int] = {}
    for fi, f in enumerate(faces):
        for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])):
            key = (int(min(a, b)), int(max(a, b)))
            if key in edge_owner:
                ra, rb = find(fi), find(edge_owner[key])
                if ra != rb:
                    parent[ra] = rb
            else:
                edge_owner[key] = fi
    roots = np.array([find(i) for i in range(n_f)])
    vals, counts = np.unique(roots, return_counts=True)
    faces = faces[roots == vals[np.argmax(counts)]]
    used = np.unique(faces)
    remap = -np.ones(len(u), dtype=np.int64)
    remap[used] = np.arange(len(used))
    return used, remap[faces]


def make_pair(config: dict, seed: int) -> dict:
    """Generate one pair. Returns inputs plus ground truth (``gt_*`` keys)."""
    rng = np.random.default_rng(seed)
    body = make_body(rng)
    pose_s = make_pose(rng)
    pose_t = make_pose(rng)

    while True:
        u_s = sample_sphere(int(config["n_source"]), rng)
        try:
            f_s = sphere_mesh(u_s)
            break
        except ValueError:
            continue
    while True:
        u_t = sample_sphere(int(config["n_target"]), rng)
        try:
            f_t = sphere_mesh(u_t)
            break
        except ValueError:
            continue

    if config.get("partial", 0.0) > 0:
        cap_center = random_unit(rng, 1)[0]
        used, f_s = _cut_cap(u_s, f_s, cap_center, float(config["partial"]))
        u_s = u_s[used]

    field = make_field(rng, DESCRIPTOR_DIM, 32, 0.6)
    asym = float(config["asym"])
    mu, sd = _standardiser(lambda u: _near_symmetric(u, field, asym))
    drift_s = make_field(rng, DESCRIPTOR_DIM, 8, 1.0)
    drift_t = make_field(rng, DESCRIPTOR_DIM, 8, 1.0)
    dmu_s, dsd_s = _standardiser(lambda u: eval_field(u, drift_s))
    dmu_t, dsd_t = _standardiser(lambda u: eval_field(u, drift_t))

    def descriptors(u, drift, dmu, dsd):
        base = (_near_symmetric(u, field, asym) - mu) / sd
        dr = (eval_field(u, drift) - dmu) / dsd
        noise = rng.normal(size=base.shape)
        return base + float(config["drift"]) * dr + float(config["noise"]) * noise

    d_s = descriptors(u_s, drift_s, dmu_s, dsd_s)
    d_t = descriptors(u_t, drift_t, dmu_t, dsd_t)

    v_s = apply_pose(body_embed(u_s, body), pose_s)
    v_t = apply_pose(body_embed(u_t, body), pose_t)

    gt_map = np.argmax(u_s @ u_t.T, axis=1).astype(np.int64)
    gt_positions = apply_pose(body_embed(u_s, body), pose_t)

    return dict(
        source_vertices=v_s.astype(np.float64),
        source_faces=f_s.astype(np.int64),
        source_descriptors=d_s.astype(np.float64),
        target_vertices=v_t.astype(np.float64),
        target_faces=f_t.astype(np.int64),
        target_descriptors=d_t.astype(np.float64),
        gt_map=gt_map,
        gt_positions=gt_positions.astype(np.float64),
    )


INPUT_KEYS = (
    "source_vertices",
    "source_faces",
    "source_descriptors",
    "target_vertices",
    "target_faces",
    "target_descriptors",
)
