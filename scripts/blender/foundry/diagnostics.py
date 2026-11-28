"""Measured, non-product diagnostics for Foundry character meshes."""
from __future__ import annotations


def mesh_integrity(obj) -> dict:
    mesh = obj.data
    adjacency = [[] for _ in mesh.vertices]
    for edge in mesh.edges:
        a, b = edge.vertices
        adjacency[a].append(b); adjacency[b].append(a)
    seen, islands = set(), []
    for index in range(len(mesh.vertices)):
        if index in seen:
            continue
        stack, component = [index], []
        seen.add(index)
        while stack:
            current = stack.pop()
            component.append(current)
            for neighbour in adjacency[current]:
                if neighbour not in seen:
                    seen.add(neighbour); stack.append(neighbour)
        coords = [mesh.vertices[i].co for i in component]
        islands.append({
            "vertex_count": len(component),
            "bounds": {
                "min": [min(v[axis] for v in coords) for axis in range(3)],
                "max": [max(v[axis] for v in coords) for axis in range(3)],
            },
        })
    loose = sum(1 for links in adjacency if not links)
    non_manifold = sum(1 for edge in mesh.edges if not edge.is_manifold)
    zero_area = sum(1 for polygon in mesh.polygons if polygon.area <= 1e-10)
    influences = []
    zero_weight = 0
    for vertex in mesh.vertices:
        weights = [group.weight for group in vertex.groups if group.weight > 1e-8]
        if not weights:
            zero_weight += 1
        influences.append(len(weights))
    return {
        "object": obj.name,
        "vertices": len(mesh.vertices),
        "edges": len(mesh.edges),
        "faces": len(mesh.polygons),
        "island_count": len(islands),
        "islands": islands,
        "non_manifold_edges": non_manifold,
        "loose_vertices": loose,
        "zero_area_faces": zero_area,
        "zero_weight_vertices": zero_weight,
        "max_influences": max(influences, default=0),
        "triangle_count": sum(max(0, len(poly.vertices) - 2) for poly in mesh.polygons),
        "passed_body_connectivity": (
            len(islands) == 1 and non_manifold == 0 and loose == 0 and zero_area == 0
        ),
    }
