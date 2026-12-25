"""GraphML export of the stored graph."""

from __future__ import annotations

import math
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

from .citations import ANCHOR_RELS, SERVES_REL
from .query import _kind_match
from .store import Store

NS = "http://graphml.graphdrawing.org/xmlns"
NODE_KEYS = [("n_label", "label", "string"), ("n_kind", "kind", "string"),
             ("n_path", "path", "string"), ("n_line", "line_start", "int")]
LAYOUT_NODE_KEYS = [("n_x", "x", "double"), ("n_y", "y", "double")]
CLUSTER_NODE_KEY = ("n_cluster", "phuse_cluster", "int")
EDGE_KEYS = [("e_rel", "rel", "string"), ("e_weight", "weight", "double")]
SIMILAR_REL = "similar"
SIMILARITY_MODES = ("threshold", "knn", "mutual")
SIMILARITY_DEFAULTS = {"threshold": {"sim_min": 0.7}, "knn": {"sim_k": 5},
                       "mutual": {"sim_k": 10, "sim_min": 0.5}}
SIMILARITY_BLOCK_ROWS = 512


def _pca_coordinates(store: Store) -> dict[int, tuple[float, float]]:
    rows = store.conn.execute(
        "SELECT chunk_id, vec FROM embeddings ORDER BY chunk_id"
    ).fetchall()
    if len(rows) < 2:
        return {}
    matrix = np.vstack([
        np.frombuffer(row[1], dtype=np.float32) for row in rows
    ]).astype(np.float64)
    if matrix.shape[1] < 2:
        return {}
    mean = matrix.mean(axis=0)
    centered = matrix - mean
    if np.linalg.matrix_rank(centered) < 2:
        return {}
    _, singular_values, vectors = np.linalg.svd(centered, full_matrices=False)
    if len(singular_values) < 2 or singular_values[0] == singular_values[1]:
        return {}
    components = vectors[:2].copy()
    for component in components:
        pivot = int(np.argmax(np.abs(component)))
        if component[pivot] < 0:
            component *= -1
    projected = centered @ components.T
    return {
        chunk_id: (float(projected[index, 0]), float(projected[index, 1]))
        for index, (chunk_id, _) in enumerate(rows)
    }


# implements: REQ-GRAPHCLUSTERING-2, D-PHUSE-46
def _embedding_rows(store: Store) -> list:
    return store.conn.execute(
        "SELECT chunk_id, vec FROM embeddings ORDER BY chunk_id"
    ).fetchall()


# implements: REQ-GRAPHCLUSTERING-3, D-PHUSE-46
def _condensed_cosine_distances(rows) -> np.ndarray:
    from scipy.spatial.distance import pdist

    matrix = np.vstack([
        np.frombuffer(row[1], dtype=np.float32) for row in rows
    ]).astype(np.float64)
    return pdist(matrix, metric="cosine")


# implements: REQ-GRAPHCLUSTERING-4, REQ-GRAPHCLUSTERING-5, REQ-GRAPHCLUSTERING-6, D-PHUSE-46
def _cluster_ids(store: Store) -> dict[int, int]:
    rows = _embedding_rows(store)
    if len(rows) < 2:
        return {}
    from scipy.cluster.hierarchy import fcluster, linkage

    hierarchy = linkage(_condensed_cosine_distances(rows), method="average")
    labels = fcluster(hierarchy, t=6, criterion="maxclust")
    return {row[0]: int(label) for row, label in zip(rows, labels)}


# implements: REQ-GRAPHSIMILARITY-8, REQ-GRAPHSIMILARITY-9, REQ-GRAPHSIMILARITY-10, REQ-GRAPHSIMILARITY-11, D-PHUSE-62, D-PHUSE-63
def _similarity_parameters(store: Store, similar: str | None, sim_k: int | None,
                           sim_min: float | None) -> dict:
    if similar is None:
        for name, value in (("--sim-k", sim_k), ("--sim-min", sim_min)):
            if value is not None:
                raise ValueError(f"{name} needs --similar")
        return {}
    if similar not in SIMILARITY_MODES:
        raise ValueError(f"unknown similarity mode '{similar}'")
    defaults = SIMILARITY_DEFAULTS[similar]
    for name, key, value in (("--sim-k", "sim_k", sim_k), ("--sim-min", "sim_min", sim_min)):
        if value is not None and key not in defaults:
            raise ValueError(f"{name} is not used by --similar {similar}")
    params = dict(defaults)
    if sim_k is not None:
        if sim_k < 1:
            raise ValueError(f"--sim-k must be at least 1, got {sim_k}")
        params["sim_k"] = int(sim_k)
    if sim_min is not None:
        if not -1.0 <= sim_min <= 1.0:
            raise ValueError(f"--sim-min must lie between -1 and 1, got {sim_min}")
        params["sim_min"] = float(sim_min)
    if store.meta_get("embedder") == "hash":
        raise ValueError("--similar needs semantic embeddings, but the store was built with"
                         " the hash embedder; run `phuse setup` and `phuse index --full`")
    return params


def _neighbour_rows(similarities: np.ndarray, sim_k: int) -> list[list[int]]:
    count = similarities.shape[1]
    k = min(sim_k, count - 1)
    result = []
    for row in similarities:
        kth = np.partition(row, count - k)[count - k]
        candidates = np.nonzero(row >= kth)[0]
        ordered = sorted(candidates.tolist(), key=lambda index: (-row[index], index))
        result.append(ordered[:k])
    return result


# implements: REQ-GRAPHSIMILARITY-2 to REQ-GRAPHSIMILARITY-7, REQ-GRAPHSIMILARITY-17, D-PHUSE-61
def _similarity_pairs(store: Store, mode: str, sim_k: int = 0,
                      sim_min: float = 0.0) -> list[tuple[int, int, float]]:
    rows = _embedding_rows(store)
    if len(rows) < 2:
        return []
    ids = [row[0] for row in rows]
    matrix = np.vstack([
        np.frombuffer(row[1], dtype=np.float32) for row in rows
    ]).astype(np.float64)
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    matrix = matrix / np.where(norms == 0, 1.0, norms)
    candidates: set[tuple[int, int]] = set()
    neighbours: list[set[int]] = []
    for start in range(0, len(rows), SIMILARITY_BLOCK_ROWS):
        block = matrix[start:start + SIMILARITY_BLOCK_ROWS] @ matrix.T
        for offset in range(block.shape[0]):
            block[offset, start + offset] = -np.inf
        if mode == "threshold":
            for offset, column in zip(*np.nonzero(block >= sim_min)):
                if start + offset < column:
                    candidates.add((start + int(offset), int(column)))
            continue
        for offset, chosen in enumerate(_neighbour_rows(block, sim_k)):
            neighbours.append(set(chosen))
            candidates.update(tuple(sorted((start + offset, column))) for column in chosen)
    # one dot product per pair keeps the weight independent of the row that chose it
    pairs = {(i, j): float(matrix[i] @ matrix[j]) for i, j in candidates}
    if mode == "mutual":
        pairs = {
            (i, j): value for (i, j), value in pairs.items()
            if j in neighbours[i] and i in neighbours[j] and value >= sim_min
        }
    return [(ids[i], ids[j], value) for (i, j), value in sorted(pairs.items())]


def _grid_coordinates(node_ids: list[str],
                      coordinates: dict[str, tuple[float, float]]) -> dict[str, tuple[float, float]]:
    if not node_ids:
        return {}
    if coordinates:
        xs = [coordinate[0] for coordinate in coordinates.values()]
        ys = [coordinate[1] for coordinate in coordinates.values()]
        xmin, xmax = min(xs), max(xs)
        ymin, ymax = min(ys), max(ys)
    else:
        xmin, xmax, ymin, ymax = 0.0, 1.0, 0.0, 1.0
    count = len(node_ids)
    columns = math.ceil(math.sqrt(count))
    rows = math.ceil(count / columns)
    result = {}
    for index, node_id in enumerate(sorted(node_ids)):
        col = index % columns
        row = index // columns
        if xmax == xmin:
            x = xmin + col
        else:
            x = xmin + col * (xmax - xmin) / max(columns - 1, 1)
        if ymax == ymin:
            y = ymin + row
        else:
            y = ymin + row * (ymax - ymin) / max(rows - 1, 1)
        result[node_id] = (x, y)
    return result


def _apply_pca_layout(graph: ET.Element, store: Store,
                      exported_chunk_paths: list[tuple[int, str]], file_paths: set[str],
                      edge_rows: list[tuple[tuple[str, str], tuple[str, str], str]]):
    pca = _pca_coordinates(store)
    coordinates = {
        str(chunk_id): pca[chunk_id]
        for chunk_id, _ in exported_chunk_paths if chunk_id in pca
    }
    file_chunks: dict[str, list[int]] = {path: [] for path in file_paths}
    for chunk_id, path in exported_chunk_paths:
        if chunk_id in pca:
            file_chunks[path].append(chunk_id)
    for path in sorted(file_paths):
        chunk_ids = file_chunks[path]
        if chunk_ids:
            points = [pca[chunk_id] for chunk_id in chunk_ids]
            coordinates[f"file::{path}"] = (
                sum(point[0] for point in points) / len(points),
                sum(point[1] for point in points) / len(points),
            )
    external_neighbors: dict[str, set[int]] = {}
    for source, target, _ in edge_rows:
        if source[0] == "external" and target[0] == "chunk":
            external_neighbors.setdefault(f"ext::{source[1]}", set()).add(int(target[1]))
        if target[0] == "external" and source[0] == "chunk":
            external_neighbors.setdefault(f"ext::{target[1]}", set()).add(int(source[1]))
    for external_id, chunk_ids in external_neighbors.items():
        points = [pca[chunk_id] for chunk_id in chunk_ids if chunk_id in pca]
        if points:
            coordinates[external_id] = (
                sum(point[0] for point in points) / len(points),
                sum(point[1] for point in points) / len(points),
            )
    node_ids = {node.get("id") for node in graph.findall("node")}
    fallback_ids = node_ids - set(coordinates)
    coordinates.update(_grid_coordinates(sorted(fallback_ids), coordinates))
    for node in graph.findall("node"):
        x, y = coordinates[node.get("id")]
        for key_id, value in (("n_x", x), ("n_y", y)):
            data = ET.SubElement(node, "data", {"key": key_id})
            data.text = str(value)


# implements: REQ-GRAPHCLUSTERING-7, REQ-GRAPHCLUSTERING-8, REQ-GRAPHCLUSTERING-11, D-PHUSE-47
def _apply_cluster_attribute(graph: ET.Element, store: Store):
    clusters = _cluster_ids(store)
    for node in graph.findall("node"):
        node_id = node.get("id")
        cluster = clusters.get(int(node_id), 0) if node_id.isdigit() else 0
        data = ET.SubElement(node, "data", {"key": "n_cluster"})
        data.text = str(cluster)


# implements: REQ-GRAPHEXPORT-1 to REQ-GRAPHEXPORT-32, REQ-GRAPHCLUSTERING-1, REQ-GRAPHCLUSTERING-9, REQ-GRAPHCLUSTERING-10, REQ-GRAPHCLUSTERING-12, REQ-GRAPHCLUSTERING-13, REQ-GRAPHCLUSTERING-14, REQ-RELATIONSHIPS-7, D-PHUSE-21, D-PHUSE-37, D-PHUSE-38, D-PHUSE-47
# implements: D-PHUSE-45, D-PHUSE-58, REQ-RELATIONSHIPS-9
# implements: REQ-GRAPHSIMILARITY-1, REQ-GRAPHSIMILARITY-12 to REQ-GRAPHSIMILARITY-16, REQ-GRAPHSIMILARITY-18, REQ-GRAPHSIMILARITY-19, D-PHUSE-62, D-PHUSE-64, D-PHUSE-65
def export_graphml(store: Store, out_path: Path, kind: str = "all",
                   rels: list[str] | None = None, layout: str | None = None,
                   similar: str | None = None, sim_k: int | None = None,
                   sim_min: float | None = None) -> dict:
    if layout not in (None, "pca", "clustering"):
        raise ValueError(f"unknown layout '{layout}'")
    similarity = _similarity_parameters(store, similar, sim_k, sim_min)
    root = ET.Element("graphml", {"xmlns": NS})
    node_keys = NODE_KEYS + (LAYOUT_NODE_KEYS if layout in ("pca", "clustering") else [])
    if layout == "clustering":
        node_keys = node_keys + [CLUSTER_NODE_KEY]
    for key_id, name, attr_type in node_keys + EDGE_KEYS:
        ET.SubElement(root, "key", {
            "id": key_id, "for": "node" if key_id.startswith("n_") else "edge",
            "attr.name": name, "attr.type": attr_type,
        })
    graph = ET.SubElement(root, "graph", {"edgedefault": "directed"})

    rows = store.conn.execute(
        "SELECT id, symbol, kind, path, line_start FROM chunks ORDER BY id"
    ).fetchall()
    sym_info: dict[str, tuple[int, str]] = {}
    for cid, symbol, ckind, path, line_start in rows:
        sym_info.setdefault(symbol, (cid, ckind))

    exported = 0
    exported_chunk_paths: list[tuple[int, str]] = []
    file_paths: set[str] = set()
    for cid, symbol, ckind, path, line_start in rows:
        if not _kind_match(ckind, kind):
            continue
        node = ET.SubElement(graph, "node", {"id": str(cid)})
        for key_id, value in (("n_label", symbol), ("n_kind", ckind),
                              ("n_path", path), ("n_line", str(line_start))):
            data = ET.SubElement(node, "data", {"key": key_id})
            data.text = value
        exported += 1
        exported_chunk_paths.append((cid, path))
        file_paths.add(path)

    for path in sorted(file_paths):
        node = ET.SubElement(graph, "node", {"id": f"file::{path}"})
        for key_id, value in (("n_label", path), ("n_kind", "file"),
                              ("n_path", path), ("n_line", "0")):
            data = ET.SubElement(node, "data", {"key": key_id})
            data.text = value

    external: dict[str, ET.Element] = {}

    def resolve(sym: str) -> tuple[str, str] | None:
        info = sym_info.get(sym)
        if info is None:
            return ("external", sym) if kind == "all" else None
        cid, ckind = info
        if not _kind_match(ckind, kind):
            return None
        return ("chunk", str(cid))

    def anchor(sym: str) -> tuple[str, str] | None:
        cid = store.anchor_definition_id(sym)
        return ("chunk", str(cid)) if cid in exported_chunk_ids else None

    edge_rows = []
    exported_chunk_ids = {cid for cid, _ in exported_chunk_paths}
    erows = store.conn.execute(
        "SELECT src, dst, rel FROM edges ORDER BY src, dst, rel"
    ).fetchall()
    for src, dst, rel in erows:
        if rels is not None and rel not in rels:
            continue
        sres = anchor(src) if rel == SERVES_REL else resolve(src)
        dres = anchor(dst) if rel in ANCHOR_RELS else resolve(dst)
        if sres is None or dres is None:
            continue
        if rel == "calls" and (sres[0] == "external" or dres[0] == "external"):
            continue
        edge_rows.append((sres, dres, rel))

    for kind_tag, sym in {t for res in edge_rows for t in res if t[0] == "external"}:
        ext_id = f"ext::{sym}"
        node = ET.SubElement(graph, "node", {"id": ext_id})
        for key_id, value in (("n_label", sym), ("n_kind", "external"),
                              ("n_path", ""), ("n_line", "0")):
            data = ET.SubElement(node, "data", {"key": key_id})
            data.text = value
        external[ext_id] = node

    edge_count = 0

    def add_edge(source: str, target: str, rel: str, weight: float = 1.0):
        edge = ET.SubElement(graph, "edge", {"source": source, "target": target})
        for key_id, value in (("e_rel", rel), ("e_weight", str(float(weight)))):
            data = ET.SubElement(edge, "data", {"key": key_id})
            data.text = value

    for sres, dres, rel in edge_rows:
        sid = sres[1] if sres[0] == "chunk" else f"ext::{sres[1]}"
        did = dres[1] if dres[0] == "chunk" else f"ext::{dres[1]}"
        if sid == did:
            continue
        add_edge(sid, did, rel)
        edge_count += 1

    if rels is None or "chunk-of" in rels:
        for cid, path in exported_chunk_paths:
            add_edge(str(cid), f"file::{path}", "chunk-of")
            edge_count += 1

    if similarity and (rels is None or SIMILAR_REL in rels):
        for source, target, value in _similarity_pairs(store, similar, **similarity):
            if source in exported_chunk_ids and target in exported_chunk_ids:
                add_edge(str(source), str(target), SIMILAR_REL, value)
                edge_count += 1

    if layout in ("pca", "clustering"):
        _apply_pca_layout(graph, store, exported_chunk_paths, file_paths, edge_rows)
    if layout == "clustering":
        _apply_cluster_attribute(graph, store)

    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    ET.ElementTree(root).write(str(out_path), encoding="utf-8", xml_declaration=True)
    return {"nodes": exported + len(file_paths) + len(external), "edges": edge_count,
            "externals": len(external), "out": str(out_path)}
