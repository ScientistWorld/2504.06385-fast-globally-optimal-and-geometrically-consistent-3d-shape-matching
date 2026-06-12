"""Small mesh fixtures for dense shape-matching experiments.

The paper evaluates on remeshed shape datasets. For a portable benchmark we use
tracked synthetic triangular surfaces with known vertex correspondences. The
meshes are small enough for an LP solver smoke test but still contain multiple
adjacent triangles, boundary edges, ambiguous features, and nontrivial topology
for geometric-consistency checks.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
import os
from typing import Iterable

import numpy as np

GENERATOR_VERSION = 4
MANAGED_SYNTHETIC_STEMS = {"synthetic_grid_pair", "synthetic_twist_pair"}
TARGET_VERTEX_ORDER = np.asarray(
    [5, 0, 12, 3, 8, 1, 10, 7, 4, 6, 14, 11, 2, 9, 13, 15],
    dtype=int,
)


@dataclass(frozen=True)
class MeshPair:
    name: str
    source_vertices: np.ndarray
    source_faces: np.ndarray
    target_vertices: np.ndarray
    target_faces: np.ndarray
    source_features: np.ndarray
    target_features: np.ndarray
    gt_map: np.ndarray


def grid_mesh(nx: int = 3, ny: int = 3) -> tuple[np.ndarray, np.ndarray]:
    """Return a triangulated rectangular grid with consistently oriented faces."""
    vertices = []
    for j in range(ny + 1):
        for i in range(nx + 1):
            x = i / nx
            y = j / ny
            z = 0.04 * math.sin(math.pi * x) * math.sin(math.pi * y)
            vertices.append((x, y, z))
    faces = []
    for j in range(ny):
        for i in range(nx):
            v00 = j * (nx + 1) + i
            v10 = v00 + 1
            v01 = v00 + (nx + 1)
            v11 = v01 + 1
            faces.append((v00, v10, v11))
            faces.append((v00, v11, v01))
    return np.asarray(vertices, dtype=float), np.asarray(faces, dtype=int)


def directed_edges_from_faces(faces: np.ndarray) -> list[tuple[int, int]]:
    edges: list[tuple[int, int]] = []
    for a, b, c in faces:
        edges.extend([(int(a), int(b)), (int(b), int(c)), (int(c), int(a))])
    return edges


def undirected_edges(faces: np.ndarray) -> list[tuple[int, int]]:
    return sorted({tuple(sorted(e)) for e in directed_edges_from_faces(faces)})


def mesh_area(vertices: np.ndarray, faces: np.ndarray) -> float:
    area = 0.0
    for a, b, c in faces:
        area += 0.5 * np.linalg.norm(
            np.cross(vertices[b] - vertices[a], vertices[c] - vertices[a])
        )
    return float(area)


def graph_distances(vertices: np.ndarray, faces: np.ndarray) -> np.ndarray:
    """All-pairs shortest path distances on mesh edges."""
    n = len(vertices)
    dist = np.full((n, n), np.inf, dtype=float)
    np.fill_diagonal(dist, 0.0)
    for u, v in undirected_edges(faces):
        w = float(np.linalg.norm(vertices[u] - vertices[v]))
        dist[u, v] = min(dist[u, v], w)
        dist[v, u] = min(dist[v, u], w)
    for k in range(n):
        dist = np.minimum(dist, dist[:, [k]] + dist[[k], :])
    return dist


def _features(vertices: np.ndarray) -> np.ndarray:
    """Descriptor with deliberate repeated/near-repeated local ambiguity."""
    x = vertices[:, 0]
    y = vertices[:, 1]
    z = vertices[:, 2]
    radial = np.sqrt((x - 0.5) ** 2 + (y - 0.5) ** 2)
    checker = ((np.round(x * 3) + np.round(y * 3)) % 2) * 0.08
    return np.stack(
        [
            radial + checker,
            np.sin(2 * math.pi * x) * 0.25,
            np.cos(2 * math.pi * y) * 0.25,
            z,
        ],
        axis=1,
    )


def _corrupt_features(features: np.ndarray, pairs: Iterable[tuple[int, int]], delta: np.ndarray) -> np.ndarray:
    out = features.copy()
    for i, j in pairs:
        out[i] = out[j] + delta
    return out


def _permute_target(
    vertices: np.ndarray,
    faces: np.ndarray,
    features: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Relabel target vertices so vertex index alone is not a valid matcher."""
    if len(vertices) != len(TARGET_VERTEX_ORDER):
        raise ValueError("TARGET_VERTEX_ORDER must match the synthetic mesh size")
    inverse = np.empty_like(TARGET_VERTEX_ORDER)
    inverse[TARGET_VERTEX_ORDER] = np.arange(len(TARGET_VERTEX_ORDER))
    return (
        vertices[TARGET_VERTEX_ORDER],
        inverse[faces],
        features[TARGET_VERTEX_ORDER],
        inverse,
    )


def make_pair(name: str = "grid_deformed") -> MeshPair:
    src_v, faces = grid_mesh(3, 3)
    tgt_v = src_v.copy()
    x = tgt_v[:, 0]
    y = tgt_v[:, 1]
    if name in {"grid_deformed", "synthetic_full_shape_matching"}:
        tgt_v[:, 0] = x + 0.08 * np.sin(math.pi * y) * np.sin(2 * math.pi * x)
        tgt_v[:, 1] = y + 0.06 * np.sin(math.pi * x) * np.cos(math.pi * y)
        tgt_v[:, 2] = 0.12 * np.sin(math.pi * x) * np.sin(math.pi * y)
        corrupt_pairs = ((5, 10), (6, 9), (9, 6), (10, 5))
        delta = np.array([0.015, -0.01, 0.01, 0.0])
    elif name in {"grid_twist", "synthetic_twist_shape_matching"}:
        cx = x - 0.5
        cy = y - 0.5
        angle = 0.18 * np.sin(math.pi * x) * np.sin(math.pi * y)
        tgt_v[:, 0] = 0.5 + cx * np.cos(angle) - cy * np.sin(angle)
        tgt_v[:, 1] = 0.5 + cx * np.sin(angle) + cy * np.cos(angle)
        tgt_v[:, 2] = 0.10 * np.sin(2 * math.pi * x) * np.sin(math.pi * y)
        corrupt_pairs = ((5, 10), (6, 9), (9, 6), (10, 5))
        delta = np.array([0.015, -0.01, 0.01, 0.0])
    else:
        raise ValueError(f"Unknown synthetic mesh pair: {name}")
    src_f = _features(src_v)
    tgt_f = _corrupt_features(_features(src_v), corrupt_pairs, delta)
    tgt_v, tgt_faces, tgt_f, gt_map = _permute_target(tgt_v, faces, tgt_f)
    # Deterministic local descriptor corruption plus non-identity target labels
    # make descriptor-only and index-only shortcuts imperfect.
    return MeshPair(
        name=name,
        source_vertices=src_v,
        source_faces=faces,
        target_vertices=tgt_v,
        target_faces=tgt_faces,
        source_features=src_f,
        target_features=tgt_f,
        gt_map=gt_map,
    )


def save_pair(path: str, pair: MeshPair | None = None) -> None:
    pair = pair or make_pair()
    np.savez(
        path,
        name=pair.name,
        source_vertices=pair.source_vertices,
        source_faces=pair.source_faces,
        target_vertices=pair.target_vertices,
        target_faces=pair.target_faces,
        source_features=pair.source_features,
        target_features=pair.target_features,
        gt_map=pair.gt_map,
        generator_version=np.asarray(GENERATOR_VERSION, dtype=int),
    )


def load_pair(path: str) -> MeshPair:
    data = np.load(path, allow_pickle=False)
    return MeshPair(
        name=str(data["name"]),
        source_vertices=data["source_vertices"],
        source_faces=data["source_faces"],
        target_vertices=data["target_vertices"],
        target_faces=data["target_faces"],
        source_features=data["source_features"],
        target_features=data["target_features"],
        gt_map=data["gt_map"],
    )


def pair_name_from_path(path: str) -> str:
    stem = os.path.splitext(os.path.basename(path))[0]
    if "twist" in stem:
        return "grid_twist"
    return "grid_deformed"


def _needs_regeneration(path: str) -> bool:
    if not os.path.exists(path):
        return True
    stem = os.path.splitext(os.path.basename(path))[0]
    if stem not in MANAGED_SYNTHETIC_STEMS:
        return False
    try:
        data = np.load(path, allow_pickle=False)
        version = int(data["generator_version"]) if "generator_version" in data else -1
        return version != GENERATOR_VERSION
    except Exception:
        return True


def ensure_default_dataset(path: str = "data/synthetic_grid_pair.npz") -> None:
    if _needs_regeneration(path):
        save_pair(path, make_pair(pair_name_from_path(path)))
