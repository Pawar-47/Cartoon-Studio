"""Reusable, deterministic vertex-weight smoothing helpers for Foundry assets."""

from __future__ import annotations


def smoothstep(value: float) -> float:
    value = max(0.0, min(1.0, value))
    return value * value * (3.0 - 2.0 * value)


def soft_window(value: float, start: float, end: float, feather: float) -> float:
    """A continuous axial mask with feathered entry and exit; no hard region edge."""
    feather = max(float(feather), 1e-8)
    entering = smoothstep((value - (start - feather)) / feather)
    leaving = 1.0 - smoothstep((value - end) / feather)
    return entering * leaving


def radial_falloff(distance: float, inner: float, outer: float) -> float:
    """Return 1 inside the core radius and fade smoothly to 0 at outer."""
    if outer <= inner:
        return 1.0 if distance <= inner else 0.0
    return 1.0 - smoothstep((distance - inner) / (outer - inner))


def blend_weight_maps(current: dict, target: dict, factor: float) -> dict:
    """Blend two weight maps while preserving their shared total influence."""
    amount = max(0.0, min(1.0, factor))
    names = set(current) | set(target)
    result = {}
    for name in names:
        value = current.get(name, 0.0) * (1.0 - amount) + target.get(name, 0.0) * amount
        if value > 1e-8:
            result[name] = value
    return result


def smooth_weight_maps(
    weight_maps: list[dict],
    adjacency: list[set[int]],
    group_names: tuple[str, ...],
    factor: float = 0.5,
    repeat: int = 4,
    influence: list[float] | None = None,
) -> list[dict]:
    """Topology-aware Laplacian smoothing, with optional continuous per-vertex falloff."""
    groups = tuple(group_names)
    base_factor = max(0.0, min(1.0, factor))
    result = [dict(weights) for weights in weight_maps]
    for _ in range(max(0, repeat)):
        source = result
        next_result = []
        for index, own in enumerate(source):
            neighbours = [source[item] for item in adjacency[index]]
            if not neighbours:
                next_result.append(dict(own))
                continue
            amount = base_factor * (
                max(0.0, min(1.0, influence[index]))
                if influence is not None else 1.0
            )
            own_total = sum(own.get(name, 0.0) for name in groups)
            if amount <= 1e-8 or own_total <= 1e-8:
                next_result.append(dict(own))
                continue
            average = {
                name: sum(row.get(name, 0.0) for row in neighbours) / len(neighbours)
                for name in groups
            }
            mixed = {
                name: (1.0 - amount) * own.get(name, 0.0) + amount * average[name]
                for name in groups
            }
            mixed_total = sum(mixed.values())
            if mixed_total <= 1e-8:
                next_result.append(dict(own))
                continue
            scale = own_total / mixed_total
            updated = dict(own)
            for name in groups:
                value = mixed[name] * scale
                if value > 1e-8:
                    updated[name] = value
                else:
                    updated.pop(name, None)
            next_result.append(updated)
        result = next_result
    return result
