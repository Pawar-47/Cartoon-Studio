"""Blender implementation for the shared body-first character skin."""
from __future__ import annotations

from mathutils import Vector
from mathutils.kdtree import KDTree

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
    body["cartoon_studio_gender"] = gender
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

    # Blender's Skin modifier can leave isolated graph-control vertices at
    # multi-branch junctions. They are not part of the generated surface.
    import bmesh

    cleanup_mesh = bmesh.new()
    try:
        cleanup_mesh.from_mesh(body.data)
        isolated = [vertex for vertex in cleanup_mesh.verts if not vertex.link_edges]
        if isolated:
            bmesh.ops.delete(cleanup_mesh, geom=isolated, context="VERTS")
            cleanup_mesh.to_mesh(body.data)
            body.data.update()
    finally:
        cleanup_mesh.free()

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

    # Prefer Blender's bone-heat solution on the single continuous surface.
    # If heat cannot solve this branching hand/foot topology, use the deterministic
    # segment-distance fallback; both paths receive identical cleanup.
    weight_source = "bone_heat"
    try:
        bpy.ops.object.select_all(action="DESELECT")
        body.select_set(True)
        arm.select_set(True)
        bpy.context.view_layer.objects.active = arm
        bpy.ops.object.parent_set(type="ARMATURE_AUTO")
        if not body.vertex_groups or any(not vertex.groups for vertex in body.data.vertices):
            raise RuntimeError("Bone heat left one or more vertices unweighted")
        initial_weights = []
        group_names = {group.index: group.name for group in body.vertex_groups}
        for vertex in body.data.vertices:
            initial_weights.append({
                group_names[item.group]: item.weight
                for item in vertex.groups
                if item.group in group_names and item.weight > 1e-8
            })
    except (RuntimeError, TypeError):
        weight_source = "segment_distance_fallback"
        for group in list(body.vertex_groups):
            body.vertex_groups.remove(group)
        segments = [
            (name, Vector(spec.JOINTS[head_key]), Vector(spec.JOINTS[tail_key]))
            for name, head_key, tail_key, _parent, _deform in spec.BONES
            if name not in {"LeftEye", "RightEye", "Jaw"}
        ]
        initial_weights = []
        for vertex in body.data.vertices:
            ranked = sorted(
                (_segment_distance(vertex.co, start, end), name)
                for name, start, end in segments
            )[:4]
            raw = []
            for distance, _name in ranked:
                falloff = max(0.0, min(1.0, 1.0 - distance / .42))
                raw.append(falloff * falloff * (3.0 - 2.0 * falloff))
            if not any(raw):
                raw[0] = 1.0
            total = sum(raw) or 1.0
            initial_weights.append({
                name: weight / total
                for (_distance, name), weight in zip(ranked, raw)
            })

    # Rebuild a clean, predictable group set. Smooth weights over the actual
    # body edge graph, then enforce glTF's four-influence limit and normalization.
    for group in list(body.vertex_groups):
        body.vertex_groups.remove(group)
    groups = {
        name: body.vertex_groups.new(name=name)
        for name, *_ in spec.BONES
        if name not in {"LeftEye", "RightEye", "Jaw"}
    }
    neighbours = [set() for _vertex in body.data.vertices]
    for edge in body.data.edges:
        left, right = edge.vertices
        neighbours[left].add(right)
        neighbours[right].add(left)
    smoothed = initial_weights
    for _pass in range(4):
        next_weights = []
        for index, own in enumerate(smoothed):
            adjacent = [smoothed[item] for item in neighbours[index]]
            if not adjacent:
                next_weights.append(dict(own))
                continue
            averaged = {}
            for row in adjacent:
                for name, value in row.items():
                    averaged[name] = averaged.get(name, 0.0) + value / len(adjacent)
            names = set(own) | set(averaged)
            next_weights.append({
                name: .5 * own.get(name, 0.0) + .5 * averaged.get(name, 0.0)
                for name in names
            })
        smoothed = next_weights

    # Keep finger vertices on their own articulated chain; nearby digits may
    # influence the palm but must not leak weights into one another.
    finger_segments = []
    for bone_name, head_key, tail_key, _parent, _deform in spec.BONES:
        side = (
            "Left" if bone_name.startswith("Left")
            else "Right" if bone_name.startswith("Right")
            else None
        )
        digit = next(
            (
                token
                for token in ("Thumb", "Index", "Middle", "Ring", "Little")
                if token in bone_name
            ),
            None,
        )
        if side and digit:
            finger_segments.append((
                side, digit, bone_name,
                Vector(spec.JOINTS[head_key]), Vector(spec.JOINTS[tail_key]),
            ))
    # Distribute primary limb rotation into twist bones with a smooth 0..1 ramp.
    bone_rows = {
        name: (head_key, tail_key)
        for name, head_key, tail_key, _parent, _deform in spec.BONES
    }
    twist_pairs = (
        ("UpperArm", "UpperArmTwist"),
        ("LowerArm", "LowerArmTwist"),
        ("UpperLeg", "UpperLegTwist"),
    )
    for side in ("Left", "Right"):
        for base_suffix, twist_suffix in twist_pairs:
            base_name = side + base_suffix
            twist_name = side + twist_suffix
            head_key, tail_key = bone_rows[base_name]
            start = Vector(spec.JOINTS[head_key])
            end = Vector(spec.JOINTS[tail_key])
            segment = end - start
            length_squared = segment.length_squared
            if length_squared <= 1e-10:
                continue
            for vertex_index, vertex in enumerate(body.data.vertices):
                if _segment_distance(vertex.co, start, end) > .18:
                    continue
                factor = max(
                    0.0,
                    min(1.0, (vertex.co - start).dot(segment) / length_squared),
                )
                factor = factor * factor * (3.0 - 2.0 * factor)
                weights = smoothed[vertex_index]
                primary = weights.get(base_name, 0.0)
                transferred = primary * factor
                if transferred <= 1e-8:
                    continue
                weights[base_name] = primary - transferred
                weights[twist_name] = weights.get(twist_name, 0.0) + transferred

    digit_bones = {
        name for _side, _digit, name, _start, _end in finger_segments
    }
    for index, vertex in enumerate(body.data.vertices):
        nearest = min(
            ((_segment_distance(vertex.co, start, end), side, digit)
             for side, digit, _name, start, end in finger_segments),
            default=(1e9, "", ""),
        )
        distance, side, digit = nearest
        if distance > .075:
            values = {
                name: value
                for name, value in smoothed[index].items()
                if name not in digit_bones
            }
        else:
            allowed = {
                name for item_side, item_digit, name, _start, _end in finger_segments
                if item_side == side and item_digit == digit
            } | {side + "Hand", side + "LowerArm"}
            values = {
                name: value
                for name, value in smoothed[index].items()
                if name in allowed
            }
        if not values:
            fallback = side + "Hand" if side else "Hips"
            values = {fallback: 1.0}
        ranked = sorted(values.items(), key=lambda item: item[1], reverse=True)[:4]
        total = sum(value for _name, value in ranked) or 1.0
        smoothed[index] = {name: value / total for name, value in ranked}

    # Enforce bilateral weight symmetry from mirrored surface vertices.
    mirror_tree = KDTree(len(body.data.vertices))
    for vertex in body.data.vertices:
        mirror_tree.insert(vertex.co, vertex.index)
    mirror_tree.balance()
    mirrored_pairs = 0
    def mirror_group(name):
        if name.startswith("Left"):
            return "Right" + name[4:]
        if name.startswith("Right"):
            return "Left" + name[5:]
        return name
    for vertex in body.data.vertices:
        mirrored_co = Vector((-vertex.co.x, vertex.co.y, vertex.co.z))
        _co, mirror_index, distance = mirror_tree.find(mirrored_co)
        if distance > .02 or mirror_index <= vertex.index:
            continue
        mirror_vertex = body.data.vertices[mirror_index]
        _reverse_co, reverse_index, reverse_distance = mirror_tree.find(
            Vector((-mirror_vertex.co.x, mirror_vertex.co.y, mirror_vertex.co.z))
        )
        if reverse_index != vertex.index or reverse_distance > .02:
            continue
        left_weights = smoothed[vertex.index]
        right_weights = smoothed[mirror_index]
        candidate_names = set(left_weights) | {
            mirror_group(name) for name in right_weights
        }
        averaged = {
            name: .5 * (
                left_weights.get(name, 0.0)
                + right_weights.get(mirror_group(name), 0.0)
            )
            for name in candidate_names
        }
        ranked = sorted(averaged.items(), key=lambda item: item[1], reverse=True)[:4]
        total = sum(value for _name, value in ranked) or 1.0
        smoothed[vertex.index] = {name: value / total for name, value in ranked}
        smoothed[mirror_index] = {
            mirror_group(name): value / total for name, value in ranked
        }
        mirrored_pairs += 1

    # Paired vertices were already averaged, limited to four influences and
    # normalized above. Re-truncating here can break mirrored tie ordering.
    for index, values in enumerate(smoothed):
        for name, weight in values.items():
            groups[name].add([index], weight, "REPLACE")
    modifier = next(
        (item for item in body.modifiers if item.type == "ARMATURE" and item.object == arm),
        None,
    )
    if modifier is None:
        modifier = body.modifiers.new("Foundry v3 | shared skeleton skin", "ARMATURE")
        modifier.object = arm
    modifier.use_deform_preserve_volume = True
    body.parent = arm
    body["cartoon_studio_body_role"] = "single_connected_body_skin"
    body["cartoon_studio_skeleton_profile"] = spec.RIG_PROFILE_ID
    body["cartoon_studio_weight_source"] = weight_source
    body["cartoon_studio_mirrored_weight_pairs"] = mirrored_pairs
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
