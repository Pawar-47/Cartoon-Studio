"""Body-derived garments for the Foundry v3 character.

Nothing here is placed at a typed coordinate. Each garment measures the body's
own silhouette at a series of heights, adds an ease to that measurement, and
lofts a surface from it. The kameez therefore fits the torso by construction and
the shalwar wraps the legs by construction.

Weights are transferred from the nearest body vertex, so the cloth follows the
same bones as the skin underneath it.
"""
from __future__ import annotations

import math

from mathutils.kdtree import KDTree

SECTORS = 48
# (height, ease) for the kameez body panel, measured from the body surface.
KAMEEZ_EASE = .035
SKIRT_FLARE = {"male": 1.12, "female": 1.18}
HEM_Z = {"male": .62, "female": .52}
SHALWAR_EASE = .12
SHALWAR_ANKLE_EASE = .03
NECK_TOP_Z = 1.90
# A torso ring must ignore anything outside this radius from the body axis: a
# hand or a forearm that shares the same height otherwise pulls one sector of
# the ring out into a long spike.
KAMEEZ_LIMIT = .30
SHALWAR_LIMIT = .17


def _silhouette(body, z: float, centre, tolerance: float, limit=None,
                sectors: int = SECTORS):
    """Largest body radius per angular sector in a thin slab at ``z``.

    Vertices farther than ``limit`` from the centre are ignored, so an arm or a
    hand at the same height cannot push a torso ring into a spike. The measured
    sectors are then smoothed around the ring, because a single stray vertex
    otherwise leaves a single long point in the surface.
    """
    centre_x, centre_y = centre
    radii = [0.0] * sectors
    for vertex in body.data.vertices:
        if abs(vertex.co.z - z) > tolerance:
            continue
        offset_x = vertex.co.x - centre_x
        offset_y = vertex.co.y - centre_y
        radius = math.hypot(offset_x, offset_y)
        if limit is not None and radius > limit:
            continue
        sector = int(
            ((math.atan2(offset_y, offset_x) + math.pi) / (2.0 * math.pi)) * sectors
        ) % sectors
        if radius > radii[sector]:
            radii[sector] = radius
    # A slab can miss a sector; borrow from the nearest measured neighbour so no
    # ring collapses to zero.
    measured = [index for index, value in enumerate(radii) if value > 0.0]
    if not measured:
        raise RuntimeError("No body surface was found at height %.3f" % z)
    for index in range(sectors):
        if radii[index] > 0.0:
            continue
        nearest = min(measured, key=lambda item: min(
            abs(item - index), sectors - abs(item - index)
        ))
        radii[index] = radii[nearest]
    for _pass in range(2):
        smoothed = list(radii)
        for index in range(sectors):
            previous = radii[(index - 1) % sectors]
            following = radii[(index + 1) % sectors]
            smoothed[index] = .25 * previous + .5 * radii[index] + .25 * following
        radii = smoothed
    return radii


def _ring_vertices(bm, radii, z, centre, ease):
    centre_x, centre_y = centre
    ring = []
    for index, radius in enumerate(radii):
        angle = (2.0 * math.pi * index) / len(radii) - math.pi
        reach = radius + ease
        ring.append(bm.verts.new((
            centre_x + reach * math.cos(angle),
            centre_y + reach * math.sin(angle),
            z,
        )))
    return ring


def _bridge_rings(bm, rings):
    for lower, upper in zip(rings, rings[1:]):
        count = len(lower)
        for index in range(count):
            following = (index + 1) % count
            bm.faces.new((
                lower[index], lower[following], upper[following], upper[index],
            ))


def _finish(bm, name, body, material, armature=None, thickness=.006):
    """Create one object, give it cloth thickness, then inherit body weights."""
    import bpy

    mesh = bpy.data.meshes.new(name + " | body-derived shell")
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    garment = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(garment)
    garment.data.materials.append(material)
    for polygon in garment.data.polygons:
        polygon.use_smooth = True

    bpy.ops.object.select_all(action="DESELECT")
    garment.select_set(True)
    bpy.context.view_layer.objects.active = garment
    solidify = garment.modifiers.new("Foundry v3 | cloth thickness", "SOLIDIFY")
    solidify.thickness = thickness
    solidify.offset = 0.0
    bpy.ops.object.modifier_apply(modifier=solidify.name)

    _transfer_weights(garment, body)
    if armature is not None:
        binding = garment.modifiers.new("Foundry v3 | cloth skin", "ARMATURE")
        binding.object = armature
        garment.parent = armature
    garment["cartoon_studio_garment_rule"] = "derived_from_body_silhouette"
    return garment


def _transfer_weights(garment, body):
    """Give every garment vertex the weights of the nearest body vertex."""
    body_groups = {group.name for group in body.vertex_groups}
    tree = KDTree(len(body.data.vertices))
    for vertex in body.data.vertices:
        tree.insert(vertex.co, vertex.index)
    tree.balance()
    groups = {
        name: garment.vertex_groups.new(name=name) for name in body_groups
    }
    for vertex in garment.data.vertices:
        _co, nearest, _distance = tree.find(vertex.co)
        source = body.data.vertices[nearest]
        entries = [
            (body.vertex_groups[item.group].name, item.weight)
            for item in source.groups if item.weight > 1e-6
        ]
        if not entries:
            continue
        ranked = sorted(entries, key=lambda item: item[1], reverse=True)[:4]
        total = sum(weight for _name, weight in ranked) or 1.0
        for name, weight in ranked:
            groups[name].add([vertex.index], weight / total, "REPLACE")
    garment["cartoon_studio_weight_source"] = "nearest_body_vertex_transfer"


def build_kameez(body, gender: str = "male", material=None, armature=None):
    """Kameez torso panel and flared skirt, grown from the body silhouette."""
    import bmesh

    key = "female" if str(gender).lower() == "female" else "male"
    if material is None:
        material = _cloth_material(
            key, "Clothing | woven kameez",
            (.055, .30, .34) if key == "male" else (.56, .13, .26),
        )
    bm = bmesh.new()
    # The kameez starts at the base of the neck, not around the head, and its
    # rings are measured with the arm-spike limit in force.
    heights = [NECK_TOP_Z, 1.84, 1.76, 1.65, 1.52, 1.38, 1.24, 1.10]
    hip_z = 1.02
    rings = []
    hip_radii = None
    for z in heights:
        radii = _silhouette(body, z, (0.0, 0.0), .035, limit=KAMEEZ_LIMIT)
        if z <= hip_z:
            hip_radii = radii
        rings.append(_ring_vertices(bm, radii, z, (0.0, 0.0), KAMEEZ_EASE))
    if hip_radii is None:
        hip_radii = _silhouette(
            body, hip_z, (0.0, 0.0), .05, limit=KAMEEZ_LIMIT,
        )
    flare_steps = 6
    for step in range(1, flare_steps + 1):
        progress = step / float(flare_steps)
        z = hip_z + (HEM_Z[key] - hip_z) * progress
        flare = 1.0 + (SKIRT_FLARE[key] - 1.0) * progress
        radii = [radius * flare for radius in hip_radii]
        rings.append(_ring_vertices(bm, radii, z, (0.0, 0.0), KAMEEZ_EASE))
    rings.sort(key=lambda ring: ring[0].co.z, reverse=True)
    _bridge_rings(bm, rings)
    heights_used = [round(ring[0].co.z, 4) for ring in rings]
    garment = _finish(bm, "Kameez | " + key, body, material, armature)
    garment["cartoon_studio_garment"] = "kameez"
    garment["cartoon_studio_garment_rings"] = repr(heights_used)
    garment["cartoon_studio_garment_ease"] = KAMEEZ_EASE
    garment["cartoon_studio_hem_z"] = HEM_Z[key]
    return garment


def build_shalwar(body, gender: str = "male", material=None, armature=None):
    """Two loose leg tubes with gathered ankles, grown from each leg."""
    import bmesh

    key = "female" if str(gender).lower() == "female" else "male"
    if material is None:
        material = _cloth_material(
            key, "Clothing | woven shalwar",
            (.93, .83, .62) if key == "female" else (.09, .14, .30),
        )
    bm = bmesh.new()
    for sign, side in ((-1.0, "Left"), (1.0, "Right")):
        centre = (sign * .19, 0.0)
        heights = [1.02, .90, .78, .64, .50, .36, .24, .16, .12]
        rings = []
        for index, z in enumerate(heights):
            radii = _silhouette(
                body, z, centre, .045, limit=SHALWAR_LIMIT,
            )
            # Loose through the thigh, gathering hard into the ankle.
            progress = index / float(len(heights) - 1)
            ease = SHALWAR_EASE * (1.0 - progress ** 2) + SHALWAR_ANKLE_EASE
            rings.append(_ring_vertices(bm, radii, z, centre, ease))
        rings.sort(key=lambda ring: ring[0].co.z, reverse=True)
        _bridge_rings(bm, rings)
    garment = _finish(bm, "Shalwar | " + key, body, material, armature)
    garment["cartoon_studio_garment"] = "shalwar"
    garment["cartoon_studio_garment_legs"] = 2
    garment["cartoon_studio_shalwar_ease"] = SHALWAR_EASE
    return garment


def _cloth_material(gender: str, name: str, colour):
    import bpy

    material = bpy.data.materials.new(name + " | " + gender)
    material.diffuse_color = (*colour, 1.0)
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    if shader:
        shader.inputs["Base Color"].default_value = (*colour, 1.0)
        shader.inputs["Roughness"].default_value = .86
    material["cartoon_studio_textile"] = True
    return material


def build_garments(body, gender: str = "male", armature=None):
    """Build the kameez and the shalwar; return them in construction order."""
    kameez = build_kameez(body, gender, armature=armature)
    shalwar = build_shalwar(body, gender, armature=armature)
    return [kameez, shalwar]
