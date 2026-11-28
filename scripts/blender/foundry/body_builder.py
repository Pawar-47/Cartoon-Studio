"""Blender implementation for the shared body-first character skin."""
from __future__ import annotations

import math
from mathutils import Vector

from . import skeleton_spec as spec


def _segment_distance(point: Vector, start: Vector, end: Vector) -> float:
    segment = end - start
    denom = segment.length_squared
    if denom < 1e-10:
        return (point - start).length
    t = max(0.0, min(1.0, (point - start).dot(segment) / denom))
    return (point - (start + segment * t)).length


def _create_skin_graph(gender: str):
    import bpy

    mesh = bpy.data.meshes.new("Foundry v3 | continuous skin graph")
    ordered = list(spec.SKIN_NODES)
    mesh.from_pydata(
        [spec.JOINTS[name] for name in ordered],
        [(ordered.index(a), ordered.index(b)) for a, b in spec.SKIN_EDGES],
        [],
    )
    mesh.update()
    body = bpy.data.objects.new("Body | continuous Skin-modifier surface", mesh)
    bpy.context.collection.objects.link(body)
    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    bpy.context.view_layer.objects.active = body
    bpy.ops.mesh.customdata_skin_add()
    skin_data = mesh.skin_vertices[0].data
    for index, name in enumerate(ordered):
        skin_data[index].radius = spec.RADII[name][gender]
        skin_data[index].use_root = name == "HipsStart"
    skin = body.modifiers.new("Foundry v3 | connected anatomy", "SKIN")
    skin.use_smooth_shade = True
    subdiv = body.modifiers.new("Foundry v3 | quad-dominant smoothing", "SUBSURF")
    subdiv.levels = 1
    subdiv.render_levels = 1
    bpy.ops.object.modifier_apply(modifier=skin.name)
    bpy.ops.object.modifier_apply(modifier=subdiv.name)
    for polygon in body.data.polygons:
        polygon.use_smooth = True
    return body


def _create_armature_and_weights(body):
    import bpy

    arm_data = bpy.data.armatures.new("Foundry v3 | shared skeleton")
    arm = bpy.data.objects.new("CharacterRig | cartoon-studio.humanoid.v2", arm_data)
    bpy.context.collection.objects.link(arm)
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    edit_bones = {}
    for name, head_key, tail_key, parent_name, _deform in spec.BONES:
        bone = arm_data.edit_bones.new(name)
        bone.head = spec.JOINTS[head_key]
        bone.tail = spec.JOINTS[tail_key]
        if (Vector(bone.tail) - Vector(bone.head)).length < 1e-5:
            bone.tail.y -= .035
        edit_bones[name] = bone
    for name, _head, _tail, parent_name, _deform in spec.BONES:
        if parent_name:
            edit_bones[name].parent = edit_bones[parent_name]
            edit_bones[name].use_connect = (
                (edit_bones[name].head - edit_bones[parent_name].tail).length < 1e-4
            )
    bpy.ops.object.mode_set(mode="OBJECT")
    for name, _head, _tail, _parent, deform in spec.BONES:
        arm.data.bones[name].use_deform = deform

    groups = {name: body.vertex_groups.new(name=name) for name, *_ in spec.BONES if name not in {"LeftEye","RightEye","Jaw"}}
    segments = []
    for name, head_key, tail_key, _parent, _deform in spec.BONES:
        if name not in groups:
            continue
        segments.append((name, Vector(spec.JOINTS[head_key]), Vector(spec.JOINTS[tail_key])))
    for vertex in body.data.vertices:
        point = vertex.co
        ranked = sorted(
            (_segment_distance(point, start, end), name)
            for name, start, end in segments
        )[:4]
        raw = [1.0 / ((distance + .035) ** 2) for distance, _name in ranked]
        total = sum(raw) or 1.0
        for (_distance, name), weight in zip(ranked, raw):
            groups[name].add([vertex.index], weight / total, "REPLACE")
    modifier = body.modifiers.new("Foundry v3 | shared skeleton skin", "ARMATURE")
    modifier.object = arm
    body.parent = arm
    body["cartoon_studio_body_role"] = "single_connected_body_skin"
    body["cartoon_studio_skeleton_profile"] = spec.RIG_PROFILE_ID
    arm["cartoon_studio_rig_profile_v2"] = spec.RIG_PROFILE_ID
    arm["cartoon_studio_legacy_rig_profile_id"] = "cartoon-studio.humanoid.v1"
    return arm


def build_body(gender: str = "male"):
    """Generate one connected full-body skin and a skeleton from the same spec."""
    if gender not in {"male", "female"}:
        raise ValueError("gender must be 'male' or 'female'")
    body = _create_skin_graph(gender)
    armature = _create_armature_and_weights(body)
    return body, armature
