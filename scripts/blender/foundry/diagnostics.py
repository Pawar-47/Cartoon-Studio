"""Measured, non-product diagnostics for Foundry character meshes."""
from __future__ import annotations


def mesh_integrity(obj) -> dict:
    """Measure connectivity and topology using Blender's BMesh edge classification."""
    import bmesh

    mesh = obj.data
    adjacency = [[] for _ in mesh.vertices]
    for edge in mesh.edges:
        a, b = edge.vertices
        adjacency[a].append(b)
        adjacency[b].append(a)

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
                    seen.add(neighbour)
                    stack.append(neighbour)
        coords = [mesh.vertices[i].co for i in component]
        islands.append({
            "vertex_count": len(component),
            "bounds": {
                "min": [min(v[axis] for v in coords) for axis in range(3)],
                "max": [max(v[axis] for v in coords) for axis in range(3)],
            },
        })

    loose = sum(1 for links in adjacency if not links)
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        non_manifold_edges = [edge for edge in bm.edges if not edge.is_manifold]
        non_manifold = len(non_manifold_edges)
        non_manifold_samples = [
            {
                "vertices": [vertex.index for vertex in edge.verts],
                "coordinates": [
                    [round(component, 6) for component in vertex.co]
                    for vertex in edge.verts
                ],
                "edge_length": round(edge.calc_length(), 6),
                "linked_face_count": len(edge.link_faces),
                "linked_face_areas": [
                    round(face.calc_area(), 8) for face in edge.link_faces
                ],
            }
            for edge in non_manifold_edges[:32]
        ]
        wire_edges = sum(1 for edge in bm.edges if edge.is_wire)
    finally:
        bm.free()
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
        "non_manifold_edge_samples": non_manifold_samples,
        "wire_edges": wire_edges,
        "loose_vertices": loose,
        "zero_area_faces": zero_area,
        "zero_weight_vertices": zero_weight,
        "max_influences": max(influences, default=0),
        "triangle_count": sum(max(0, len(poly.vertices) - 2) for poly in mesh.polygons),
        "passed_body_connectivity": (
            len(islands) == 1
            and non_manifold == 0
            and wire_edges == 0
            and loose == 0
            and zero_area == 0
        ),
    }

def _evaluated_surface(obj):
    import bpy
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    try:
        coordinates = [vertex.co.copy() for vertex in mesh.vertices]
        edges = [tuple(edge.vertices) for edge in mesh.edges]
        area = sum(polygon.area for polygon in mesh.polygons)
        import bmesh

        volume_mesh = bmesh.new()
        try:
            volume_mesh.from_mesh(mesh)
            volume = abs(float(volume_mesh.calc_volume(signed=True)))
        finally:
            volume_mesh.free()
        return coordinates, edges, area, volume
    finally:
        evaluated.to_mesh_clear()


def _pose_cases():
    cases = []

    def add(name, **bones):
        cases.append({"name": name, "bones": bones})

    # Each rotation is (world_axis, degrees); "bone" means local bone-Y twist.
    add("rest_a_pose")
    add(
        "t_pose",
        LeftShoulder=((0, 1, 0), 10),
        LeftUpperArm=((0, 1, 0), 50),
        RightShoulder=((0, 1, 0), -10),
        RightUpperArm=((0, 1, 0), -50),
    )
    add(
        "left_arm_raise_90",
        LeftShoulder=((0, 1, 0), 20),
        LeftUpperArm=((0, 1, 0), 70),
    )
    add(
        "left_arm_raise_150",
        LeftShoulder=((0, 1, 0), 30),
        LeftUpperArm=((0, 1, 0), 120),
    )
    add(
        "right_arm_raise_90",
        RightShoulder=((0, 1, 0), -20),
        RightUpperArm=((0, 1, 0), -70),
    )
    add(
        "right_arm_raise_150",
        RightShoulder=((0, 1, 0), -30),
        RightUpperArm=((0, 1, 0), -120),
    )
    add(
        "left_arm_forward_90",
        LeftShoulder=((1, 0, 0), 15),
        LeftUpperArm=((1, 0, 0), 75),
    )
    add(
        "right_arm_forward_90",
        RightShoulder=((1, 0, 0), -15),
        RightUpperArm=((1, 0, 0), -75),
    )
    add("left_elbow_flex_120", LeftLowerArm=((0, 1, 0), 120))
    add("right_elbow_flex_120", RightLowerArm=((0, 1, 0), -120))
    add("left_wrist_flex_60", LeftHand=((0, 1, 0), 60))
    add("left_wrist_extend_60", LeftHand=((0, 1, 0), -60))
    add("right_wrist_flex_60", RightHand=((0, 1, 0), -60))
    add("right_wrist_extend_60", RightHand=((0, 1, 0), 60))
    add("left_wrist_ulnar_30", LeftHand=((0, 0, 1), 30))
    add("right_wrist_ulnar_30", RightHand=((0, 0, 1), -30))
    add("left_forearm_twist_60", LeftLowerArmTwist=("bone", 60))
    add("right_forearm_twist_60", RightLowerArmTwist=("bone", -60))
    add("left_thigh_twist_60", LeftUpperLegTwist=("bone", 60))
    add("right_thigh_twist_60", RightUpperLegTwist=("bone", 60))
    add("neck_turn_70", Neck=((0, 0, 1), 70))
    add("neck_tilt_40", Neck=((1, 0, 0), 40))
    add("spine_bend_40", Spine=((1, 0, 0), 40))
    add("spine_twist_30", Spine=((0, 0, 1), 30))
    add("left_hip_flex_90", LeftUpperLeg=((1, 0, 0), 90))
    add("right_hip_flex_90", RightUpperLeg=((1, 0, 0), 90))
    add("left_hip_extension_20", LeftUpperLeg=((1, 0, 0), -20))
    add("right_hip_extension_20", RightUpperLeg=((1, 0, 0), -20))
    add("left_hip_abduction_40", LeftUpperLeg=((0, 1, 0), 40))
    add("right_hip_abduction_40", RightUpperLeg=((0, 1, 0), -40))
    add("left_knee_flex_120", LeftLowerLeg=((1, 0, 0), 120))
    add("right_knee_flex_120", RightLowerLeg=((1, 0, 0), 120))
    add("left_ankle_flex_40", LeftFoot=((1, 0, 0), 40))
    add("right_ankle_flex_40", RightFoot=((1, 0, 0), 40))
    add("left_ankle_extend_40", LeftFoot=((1, 0, 0), -40))
    add("right_ankle_extend_40", RightFoot=((1, 0, 0), -40))
    add("left_toe_flex_40", LeftToes=((1, 0, 0), 40))
    add("right_toe_flex_40", RightToes=((1, 0, 0), 40))
    for side, sign in (("Left", 1), ("Right", -1)):
        fist = {}
        spread = {}
        for digit_index, digit in enumerate(
            ("Thumb", "Index", "Middle", "Ring", "Little")
        ):
            for segment, degrees in (
                ("Proximal", 45),
                ("Intermediate", 55),
                ("Distal", 45),
            ):
                # Positive X curls a downward finger toward the rear-facing palm (+Y).
                fist[side + digit + segment] = ((1, 0, 0), degrees)
            # Downward fingers fan in X when rotated around world Y.
            spread[side + digit + "Proximal"] = (
                (0, 1, 0), (digit_index - 2) * 8 * sign
            )
        add(side.lower() + "_fist", **fist)
        add(side.lower() + "_finger_spread", **spread)
    return cases

def apply_pose_case(armature, case):
    """Apply a pose case's world-axis rotations through each bone's local frame."""
    import math

    from mathutils import Quaternion, Vector

    for pose_bone in armature.pose.bones:
        pose_bone.rotation_mode = "QUATERNION"
        pose_bone.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
    for bone_name, pose in case["bones"].items():
        pose_bone = armature.pose.bones.get(bone_name)
        if pose_bone is None:
            raise RuntimeError("Pose battery references missing bone: " + bone_name)
        axis_spec, degrees = pose
        if axis_spec == "bone":
            local_axis = Vector((0.0, 1.0, 0.0))
        else:
            world_axis = Vector(axis_spec)
            armature_axis = (
                armature.matrix_world.to_3x3().inverted() @ world_axis
            )
            local_axis = (
                armature.data.bones[bone_name].matrix_local.to_3x3().inverted()
                @ armature_axis
            )
        if local_axis.length < 1e-8:
            raise RuntimeError("Pose battery has a zero rotation axis: " + bone_name)
        local_axis.normalize()
        pose_bone.rotation_mode = "QUATERNION"
        pose_bone.rotation_quaternion = Quaternion(
            local_axis, math.radians(degrees)
        )


def _joint_cross_section_metrics(body, armature, coordinates, bone_name, tolerance=.025):
    import math

    from mathutils import Vector

    from . import skeleton_spec as spec

    pose_bone = armature.pose.bones.get(bone_name)
    if pose_bone is None:
        return None
    bone_rows = {
        name: (head_key, tail_key)
        for name, head_key, tail_key, _parent, _deform in spec.BONES
    }
    head_key, tail_key = bone_rows[bone_name]
    gender = body.get("cartoon_studio_gender", "male")
    expected_radius = max(spec.RADII[head_key][gender])
    radius_limit = expected_radius * (
        1.25 if bone_name.endswith("UpperLeg") else 1.55
    )
    body_inverse = body.matrix_world.inverted()
    joint_world = armature.matrix_world @ pose_bone.matrix.translation
    joint_local = body_inverse @ joint_world
    axis_world = armature.matrix_world.to_3x3() @ (
        pose_bone.matrix.to_3x3() @ Vector((0.0, 1.0, 0.0))
    )
    axis_local = body_inverse.to_3x3() @ axis_world
    if axis_local.length < 1e-8:
        return None
    axis_local.normalize()
    bone_length = (
        Vector(spec.JOINTS[tail_key]) - Vector(spec.JOINTS[head_key])
    ).length
    sample_center = joint_local + axis_local * (bone_length * .08)
    reference = Vector((0.0, 0.0, 1.0))
    if abs(axis_local.dot(reference)) > .9:
        reference = Vector((0.0, 1.0, 0.0))
    basis_x = axis_local.cross(reference).normalized()
    basis_y = axis_local.cross(basis_x).normalized()
    samples_by_sector = {}
    for coordinate in coordinates:
        offset = coordinate - sample_center
        axial = offset.dot(axis_local)
        radial_vector = offset - axis_local * axial
        radial = radial_vector.length
        if (
            abs(axial) > tolerance
            or radial < expected_radius * .25
            or radial > radius_limit
        ):
            continue
        angle = math.atan2(
            radial_vector.dot(basis_y), radial_vector.dot(basis_x)
        )
        sector = int(((angle + math.pi) / (2.0 * math.pi)) * 8) % 8
        deviation = abs(radial - expected_radius)
        previous = samples_by_sector.get(sector)
        if previous is None or deviation < previous[0]:
            samples_by_sector[sector] = (deviation, coordinate)
    samples = [row[1] for row in samples_by_sector.values()]
    if len(samples) < 6 and tolerance < .08:
        return _joint_cross_section_metrics(
            body, armature, coordinates, bone_name, tolerance * 1.6
        )
    if len(samples) < 6:
        return None
    centroid = sum(samples, Vector((0.0, 0.0, 0.0))) / len(samples)
    pivot_delta = joint_local - centroid
    pivot_vector = pivot_delta - axis_local * pivot_delta.dot(axis_local)
    radial = []
    for coordinate in samples:
        offset = coordinate - centroid
        radial.append((offset - axis_local * offset.dot(axis_local)).length)
    radial.sort()
    radius = radial[min(len(radial) - 1, int((len(radial) - 1) * .90))]
    return {
        "radius": radius,
        "pivot_offset": pivot_vector.length,
        "pivot_offset_vector": [
            round(component, 6) for component in pivot_vector
        ],
        "sample_count": len(samples),
        "radius_limit": radius_limit,
    }

def _joint_cross_section_radius(body, armature, coordinates, bone_name, tolerance=.025):
    metrics = _joint_cross_section_metrics(
        body, armature, coordinates, bone_name, tolerance
    )
    return metrics["radius"] if metrics else None


def _limb_centerline_metrics(body, armature, coordinates):
    import math

    from mathutils import Vector

    from . import skeleton_spec as spec

    body_inverse = body.matrix_world.inverted()
    gender = body.get("cartoon_studio_gender", "male")
    names = (
        "LeftUpperArm", "LeftLowerArm", "RightUpperArm", "RightLowerArm",
        "LeftUpperLeg", "LeftLowerLeg", "RightUpperLeg", "RightLowerLeg",
    )
    bone_rows = {
        name: (head_key, tail_key)
        for name, head_key, tail_key, _parent, _deform in spec.BONES
    }
    measurements = {}
    for bone_name in names:
        head_key, tail_key = bone_rows[bone_name]
        start_world = armature.matrix_world @ Vector(spec.JOINTS[head_key])
        end_world = armature.matrix_world @ Vector(spec.JOINTS[tail_key])
        start = body_inverse @ start_world
        end = body_inverse @ end_world
        segment = end - start
        if segment.length < 1e-8:
            measurements[bone_name] = None
            continue
        axis = segment.normalized()
        start_radius = max(spec.RADII[head_key][gender])
        end_radius = max(spec.RADII[tail_key][gender])
        offsets, counts = [], []
        for fraction in (.80, .85, .90):
            center = start + segment * fraction
            expected_radius = start_radius * (1.0 - fraction) + end_radius * fraction
            reference = Vector((0.0, 0.0, 1.0))
            if abs(axis.dot(reference)) > .9:
                reference = Vector((0.0, 1.0, 0.0))
            basis_x = axis.cross(reference).normalized()
            basis_y = axis.cross(basis_x).normalized()
            samples_by_sector = {}
            tolerance = (
                .08 if bone_name.endswith("UpperLeg")
                else max(.05, min(.08, segment.length * .12))
            )
            radial_limit = expected_radius * (
                2.0 if bone_name.endswith("UpperLeg") else 1.55
            )
            for coordinate in coordinates:
                delta = coordinate - center
                axial = delta.dot(axis)
                radial_vector = delta - axis * axial
                radial = radial_vector.length
                if (
                    abs(axial) > tolerance
                    or radial < expected_radius * .25
                    or radial > radial_limit
                ):
                    continue
                angle = math.atan2(
                    radial_vector.dot(basis_y), radial_vector.dot(basis_x)
                )
                sector = int(((angle + math.pi) / (2.0 * math.pi)) * 8) % 8
                deviation = abs(radial - expected_radius)
                previous = samples_by_sector.get(sector)
                if previous is None or deviation < previous[0]:
                    samples_by_sector[sector] = (deviation, coordinate)
            samples = [row[1] for row in samples_by_sector.values()]
            counts.append(len(samples))
            if len(samples) < 6:
                offsets.append(None)
                continue
            centroid = sum(samples, Vector((0.0, 0.0, 0.0))) / len(samples)
            delta = centroid - center
            offsets.append((delta - axis * delta.dot(axis)).length)
        valid = [value for value in offsets if value is not None]
        measurements[bone_name] = {
            "sample_fractions": [.70, .75, .80],
            "sample_offsets": offsets,
            "sample_counts": counts,
            "max_centerline_offset": max(valid) if len(valid) == 3 else None,
        }
    return measurements

def run_pose_battery(body, armature, stretch_limit=1.8):
    """Measure deformation of the current body-only rig; garment metrics wait for Batch 3."""
    import bpy

    rest_coordinates = [vertex.co.copy() for vertex in body.data.vertices]
    rest_edges = [tuple(edge.vertices) for edge in body.data.edges]
    rest_lengths = [(rest_coordinates[a] - rest_coordinates[b]).length for a, b in rest_edges]
    rest_area = sum(polygon.area for polygon in body.data.polygons)
    import bmesh

    rest_volume_mesh = bmesh.new()
    try:
        rest_volume_mesh.from_mesh(body.data)
        rest_volume = abs(float(rest_volume_mesh.calc_volume(signed=True)))
    finally:
        rest_volume_mesh.free()
    results = []
    joint_bones = (
        "LeftLowerArm", "RightLowerArm", "LeftHand", "RightHand",
        "LeftLowerLeg", "RightLowerLeg",
    )
    pivot_bones = (
        "LeftUpperArm", "RightUpperArm", "LeftLowerArm", "RightLowerArm",
        "LeftHand", "RightHand", "LeftUpperLeg", "RightUpperLeg",
        "LeftLowerLeg", "RightLowerLeg", "LeftFoot", "RightFoot",
    )
    original_mode = armature.data.pose_position
    armature.data.pose_position = "POSE"
    try:
        for pose_bone in armature.pose.bones:
            pose_bone.rotation_mode = "QUATERNION"
            pose_bone.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        bpy.context.view_layer.update()
        (
            rest_coordinates_evaluated,
            _rest_edges,
            _rest_surface,
            _rest_volume,
        ) = _evaluated_surface(body)
        pivot_metrics = {
            name: _joint_cross_section_metrics(
                body, armature, rest_coordinates_evaluated, name
            )
            for name in pivot_bones
        }
        rest_joint_metrics = {
            name: pivot_metrics[name] for name in joint_bones
        }
        rest_joint_radii = {
            name: row["radius"] if row else None
            for name, row in rest_joint_metrics.items()
        }
        rest_pivot_offsets = {
            name: row["pivot_offset"] if row else None
            for name, row in pivot_metrics.items()
        }
        pivot_offset_ratios = {
            name: (
                offset / pivot_metrics[name]["radius"]
                if offset is not None
                and pivot_metrics.get(name)
                and pivot_metrics[name].get("radius")
                else None
            )
            for name, offset in rest_pivot_offsets.items()
        }
        centerline_metrics = _limb_centerline_metrics(
            body, armature, rest_coordinates_evaluated
        )
        centerline_passed = all(
            row is not None
            and row["max_centerline_offset"] is not None
            and row["max_centerline_offset"] <= .02
            for row in centerline_metrics.values()
        )
        pivot_containment_passed = all(
            value is not None and value <= .25
            for value in pivot_offset_ratios.values()
        )
        for case in _pose_cases():
            apply_pose_case(armature, case)
            bpy.context.view_layer.update()
            coordinates, _edges, area, volume = _evaluated_surface(body)
            stretch = []
            min_ratio = 1.0
            worst_edge = None
            for edge_index, ((a, b), rest_length) in enumerate(zip(rest_edges, rest_lengths)):
                if rest_length <= 1e-9:
                    continue
                current = (coordinates[a] - coordinates[b]).length
                ratio = current / rest_length
                min_ratio = min(min_ratio, ratio)
                stretch_ratio = max(ratio, 1.0 / max(ratio, 1e-9))
                stretch.append(stretch_ratio)
                if worst_edge is None or stretch_ratio > worst_edge["stretch_ratio"]:
                    def weights_for(vertex_index):
                        vertex = body.data.vertices[vertex_index]
                        return {
                            body.vertex_groups[item.group].name: round(item.weight, 5)
                            for item in vertex.groups
                        }
                    worst_edge = {
                        "edge_index": edge_index,
                        "vertices": [a, b],
                        "rest_length": round(rest_length, 7),
                        "current_length": round(current, 7),
                        "stretch_ratio": round(stretch_ratio, 5),
                        "vertex_weights": [weights_for(a), weights_for(b)],
                        "vertex_coordinates": [
                            [round(value, 6) for value in body.data.vertices[index].co]
                            for index in (a, b)
                        ],
                    }
            max_stretch = max(stretch, default=1.0)
            cross_section_ratios = {}
            for bone_name in joint_bones:
                rest_radius = rest_joint_radii.get(bone_name)
                current_radius = _joint_cross_section_radius(
                    body, armature, coordinates, bone_name
                )
                cross_section_ratios[bone_name] = (
                    round(current_radius / rest_radius, 5)
                    if current_radius is not None and rest_radius and rest_radius > 1e-8
                    else None
                )
            measured_cross_sections = [
                value
                for value in cross_section_ratios.values()
                if value is not None
            ]
            min_cross_section_retention = (
                min(measured_cross_sections) if measured_cross_sections else None
            )
            volume_ratio = (
                volume / rest_volume
                if volume is not None and rest_volume and rest_volume > 1e-12
                else None
            )
            results.append({
                "name": case["name"],
                "max_edge_stretch_ratio": round(max_stretch, 5),
                "min_edge_length_ratio": round(min_ratio, 5),
                "worst_edge": worst_edge,
                "surface_area_ratio": round(area / rest_area, 5) if rest_area else None,
                "volume_ratio": round(volume_ratio, 5) if volume_ratio is not None else None,
                "passed_edge_stretch": max_stretch <= stretch_limit,
                "cross_section_retention": cross_section_ratios,
                "min_cross_section_retention": min_cross_section_retention,
                "passed_cross_section_retention": all(
                    value is not None and value >= .70
                    for value in cross_section_ratios.values()
                ),
            })
    finally:
        for pose_bone in armature.pose.bones:
            pose_bone.rotation_mode = "XYZ"
            pose_bone.rotation_euler = (0.0, 0.0, 0.0)
        armature.data.pose_position = original_mode
        bpy.context.view_layer.update()
    return {
        "pose_count": len(results),
        "stretch_limit": stretch_limit,
        "rotation_units": "world_axis_degrees_via_bone_local_quaternions",
        "passed": (
            all(
                row["passed_edge_stretch"] and row["passed_cross_section_retention"]
                for row in results
            )
            and centerline_passed
            and pivot_containment_passed
        ),
        "passed_limb_centerline_alignment": centerline_passed,
        "finger_boundary_vertex_count": int(
            body.get("cartoon_studio_finger_boundary_vertex_count", 0)
        ),
        "cross_digit_webbing_vertex_count": int(
            body.get("cartoon_studio_cross_digit_vertex_count", 0)
        ),
        "limb_centerline_tolerance": .02,
        "limb_centerline_metrics": centerline_metrics,
        "passed_joint_pivot_containment": pivot_containment_passed,
        "joint_pivot_containment_ratio_limit": .25,
        "rest_joint_pivot_offsets": {
            name: round(value, 6) if value is not None else None
            for name, value in rest_pivot_offsets.items()
        },
        "rest_joint_pivot_offset_radius_ratios": {
            name: round(value, 5) if value is not None else None
            for name, value in pivot_offset_ratios.items()
        },
        "rest_joint_pivot_offset_vectors": {
            name: row["pivot_offset_vector"] if row else None
            for name, row in pivot_metrics.items()
        },
        "rest_joint_pivot_sample_counts": {
            name: row["sample_count"] if row else 0
            for name, row in pivot_metrics.items()
        },
        "rest_joint_pivot_cross_section_radii": {
            name: round(row["radius"], 5) if row else None
            for name, row in pivot_metrics.items()
        },
        "poses": results,
        "garment_clearance": "not_applicable_batch_1",
        "seam_separation": "not_applicable_batch_1",
        "joint_cross_section_retention": "measured_at_elbows_wrists_knees",
        "rest_joint_cross_section_radii": {
            name: round(value, 5) if value is not None else None
            for name, value in rest_joint_radii.items()
        },
        "cross_section_retention_floor": .70,
        "visual_acceptance": "pending_user_review",
    }


def mirror_group(name):
    if name.startswith("Left"):
        return "Right" + name[4:]
    if name.startswith("Right"):
        return "Left" + name[5:]
    return name


def weight_integrity(obj):
    """Measure glTF influence limits, normalization and finger-chain isolation."""
    names = {group.index: group.name for group in obj.vertex_groups}
    zero = over_limit = non_normalized = finger_violations = 0
    cross_side_leg_violations = twist_share_violations = 0
    upper_body_leg_weight_violations = 0
    leg_groups = {
        "LeftUpperLeg", "LeftUpperLegTwist", "LeftLowerLeg", "LeftFoot", "LeftToes",
        "RightUpperLeg", "RightUpperLegTwist", "RightLowerLeg", "RightFoot", "RightToes",
    }
    max_sum_error = 0.0
    max_influences = 0
    digit_tokens = ("Thumb", "Index", "Middle", "Ring", "Little")
    from mathutils import Vector
    from mathutils.kdtree import KDTree
    mirror_tree = KDTree(len(obj.data.vertices))
    for vertex in obj.data.vertices:
        mirror_tree.insert(vertex.co, vertex.index)
    mirror_tree.balance()
    mirror_unmatched = 0
    mirror_max_error = 0.0
    bone_coverage = {
        group.name: {"weighted_vertices": 0, "total_weight": 0.0}
        for group in obj.vertex_groups
    }
    mirror_pairs = 0
    for vertex in obj.data.vertices:
        active = {
            names[item.group]: item.weight for item in vertex.groups
            if item.group in names and item.weight > 1e-6
        }
        if vertex.co.z > 1.12 and any(name in active for name in leg_groups):
            upper_body_leg_weight_violations += 1
        if vertex.co.x < -.035 and any(
            name in active for name in (
                "RightUpperLeg", "RightUpperLegTwist",
                "RightLowerLeg", "RightFoot", "RightToes",
            )
        ):
            cross_side_leg_violations += 1
        if vertex.co.x > .035 and any(
            name in active for name in (
                "LeftUpperLeg", "LeftUpperLegTwist",
                "LeftLowerLeg", "LeftFoot", "LeftToes",
            )
        ):
            cross_side_leg_violations += 1
        for side in ("Left", "Right"):
            for base_suffix, twist_suffix in (
                ("UpperArm", "UpperArmTwist"),
                ("LowerArm", "LowerArmTwist"),
                ("UpperLeg", "UpperLegTwist"),
            ):
                base_weight = active.get(side + base_suffix, 0.0)
                twist_weight = active.get(side + twist_suffix, 0.0)
                pair_total = base_weight + twist_weight
                if pair_total > .02 and twist_weight / pair_total > .3501:
                    twist_share_violations += 1
        for item in vertex.groups:
            if item.group in names and item.weight > 1e-4:
                group_name = names[item.group]
                bone_coverage[group_name]["weighted_vertices"] += 1
                bone_coverage[group_name]["total_weight"] += item.weight
        count = len(active)
        max_influences = max(max_influences, count)
        if not active:
            zero += 1
            continue
        if count > 4:
            over_limit += 1
        error = abs(sum(active.values()) - 1.0)
        max_sum_error = max(max_sum_error, error)
        if error > 1e-4:
            non_normalized += 1
        active_digits = [
            (("Left" if name.startswith("Left") else "Right"),
             next((token for token in digit_tokens if token in name), None))
            for name in active
            if name.startswith(("Left", "Right"))
            and any(token in name for token in digit_tokens)
        ]
        if len(set(active_digits)) > 1:
            finger_violations += 1
    for vertex in obj.data.vertices:
        _co, mirror_index, distance = mirror_tree.find(
            Vector((-vertex.co.x, vertex.co.y, vertex.co.z))
        )
        if distance > .02:
            mirror_unmatched += 1
            continue
        if mirror_index <= vertex.index:
            continue
        other = obj.data.vertices[mirror_index]
        _reverse_co, reverse_index, reverse_distance = mirror_tree.find(
            Vector((-other.co.x, other.co.y, other.co.z))
        )
        if reverse_index != vertex.index or reverse_distance > .02:
            mirror_unmatched += 1
            continue
        own_weights = {
            names[item.group]: item.weight for item in vertex.groups
            if item.group in names
        }
        other_weights = {
            names[item.group]: item.weight for item in other.groups
            if item.group in names
        }
        own_digits = {
            token for name, weight in own_weights.items()
            if weight > .02 for token in digit_tokens if token in name
        }
        other_digits = {
            token for name, weight in other_weights.items()
            if weight > .02 for token in digit_tokens if token in name
        }
        if (
            len(own_digits) > 1
            or len(other_digits) > 1
            or own_digits != other_digits
        ):
            mirror_unmatched += 1
            continue
        mirror_pairs += 1
        all_names = set(own_weights) | {
            mirror_group(name) for name in other_weights
        }
        for name in all_names:
            error = abs(
                own_weights.get(name, 0.0)
                - other_weights.get(mirror_group(name), 0.0)
            )
            mirror_max_error = max(mirror_max_error, error)
    return {
        "zero_weight_vertices": zero,
        "vertices_over_four_influences": over_limit,
        "vertices_with_non_normalized_weights": non_normalized,
        "max_weight_sum_error": round(max_sum_error, 8),
        "max_influences": max_influences,
        "finger_isolation_violations": finger_violations,
        "cross_side_leg_violations": cross_side_leg_violations,
        "upper_body_leg_weight_violations": upper_body_leg_weight_violations,
        "twist_weight_share_violations": twist_share_violations,
        "mirrored_vertex_pairs": mirror_pairs,
        "vertices_without_mirror": mirror_unmatched,
        "mirror_vertex_coverage_ratio": round(
            (2.0 * mirror_pairs) / len(obj.data.vertices), 6
        ) if obj.data.vertices else 1.0,
        "mirror_weight_max_error": round(mirror_max_error, 8),
        "bone_weight_coverage": {
            name: {
                "weighted_vertices": value["weighted_vertices"],
                "total_weight": round(value["total_weight"], 5),
            }
            for name, value in bone_coverage.items()
        },
        "mirror_pair_match_policy": "mutual_nearest_within_0.02_and_matching_digit_identity",
    }


def rig_integrity(armature, endpoint_tolerance=1e-4, symmetry_tolerance=.02):
    """Check the generated armature against the same joint table as the body."""
    from mathutils import Vector

    from . import skeleton_spec as spec
    missing = []
    hierarchy_errors = []
    endpoint_error = 0.0
    symmetry_error = 0.0
    ignored_degenerate = {"LeftEye", "RightEye", "Jaw"}
    for name, head_key, tail_key, parent_name, _deform in spec.BONES:
        bone = armature.data.bones.get(name)
        if bone is None:
            missing.append(name)
            continue
        if (bone.head_local - Vector(spec.JOINTS[head_key])).length > endpoint_error:
            endpoint_error = (bone.head_local - Vector(spec.JOINTS[head_key])).length
        if name not in ignored_degenerate:
            error = (bone.tail_local - Vector(spec.JOINTS[tail_key])).length
            endpoint_error = max(endpoint_error, error)
        actual_parent = bone.parent.name if bone.parent else None
        if actual_parent != parent_name:
            hierarchy_errors.append({
                "bone": name, "expected_parent": parent_name,
                "actual_parent": actual_parent,
            })
    for bone in armature.data.bones:
        if not bone.name.startswith(("Left", "Right")):
            continue
        if bone.name.startswith("Left"):
            counterpart_name = "Right" + bone.name[4:]
        else:
            counterpart_name = "Left" + bone.name[5:]
        counterpart = armature.data.bones.get(counterpart_name)
        if counterpart is None:
            continue
        expected_head = Vector((-bone.head_local.x, bone.head_local.y, bone.head_local.z))
        expected_tail = Vector((-bone.tail_local.x, bone.tail_local.y, bone.tail_local.z))
        symmetry_error = max(
            symmetry_error,
            (expected_head - counterpart.head_local).length,
            (expected_tail - counterpart.tail_local).length,
        )
    return {
        "bone_count": len(armature.data.bones),
        "missing_bones": sorted(missing),
        "hierarchy_errors": hierarchy_errors,
        "joint_endpoint_max_error": round(endpoint_error, 8),
        "rig_symmetry_max_error": round(symmetry_error, 8),
        "passed_rig_structure": (
            not missing and not hierarchy_errors
            and endpoint_error <= endpoint_tolerance
            and symmetry_error <= symmetry_tolerance
        ),
    }
