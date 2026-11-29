"""Blender implementation for the shared body-first character skin."""
from __future__ import annotations

from mathutils import Vector
from mathutils.kdtree import KDTree

from . import skeleton_spec as spec
from .weights import blend_weight_maps, radial_falloff, smooth_weight_maps, soft_window


def _segment_distance(point: Vector, start: Vector, end: Vector) -> float:
    segment = end - start
    denom = segment.length_squared
    if denom < 1e-10:
        return (point - start).length
    t = max(0.0, min(1.0, (point - start).dot(segment) / denom))
    return (point - (start + segment * t)).length





def _smoothstep(value: float) -> float:
    value = max(0.0, min(1.0, value))
    return value * value * (3.0 - 2.0 * value)


def _projection_parameter(point: Vector, start: Vector, end: Vector) -> float:
    segment = end - start
    if segment.length_squared < 1e-10:
        return 0.0
    return (point - start).dot(segment) / segment.length_squared


def _redistribute_joint_pair(weights, first, first_twist, second, second_twist, second_share):
    first_primary = weights.get(first, 0.0)
    second_primary = weights.get(second, 0.0)
    first_twist_total = weights.get(first_twist, 0.0) if first_twist else 0.0
    second_twist_total = weights.get(second_twist, 0.0) if second_twist else 0.0
    total = first_primary + first_twist_total + second_primary + second_twist_total
    if total <= 1e-8:
        return

    first_ratio = min(
        .25,
        first_twist_total / max(first_primary + first_twist_total, 1e-8),
    ) if first_twist else 0.0
    second_ratio = min(
        .25,
        second_twist_total / max(second_primary + second_twist_total, 1e-8),
    ) if second_twist else 0.0
    first_total = total * (1.0 - second_share)
    second_total = total * second_share

    weights[first] = first_total * (1.0 - first_ratio)
    if first_twist and first_ratio > 1e-8:
        weights[first_twist] = first_total * first_ratio
    elif first_twist:
        weights.pop(first_twist, None)
    weights[second] = second_total * (1.0 - second_ratio)
    if second_twist and second_ratio > 1e-8:
        weights[second_twist] = second_total * second_ratio
    elif second_twist:
        weights.pop(second_twist, None)


def _symmetrize_surface(body, tolerance: float = 1e-4) -> int:
    """Enforce exact bilateral surface symmetry, including mesh topology."""
    import bmesh

    bm = bmesh.new()
    try:
        bm.from_mesh(body.data)
        geometry = list(bm.verts) + list(bm.edges) + list(bm.faces)
        bmesh.ops.symmetrize(
            bm, input=geometry, direction="-X", dist=tolerance,
            use_shapekey=False,
        )
        bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=tolerance)
        wire_edges = [edge for edge in bm.edges if not edge.link_faces]
        if wire_edges:
            bmesh.ops.delete(bm, geom=wire_edges, context="EDGES")
        loose_verts = [vertex for vertex in bm.verts if not vertex.link_edges]
        if loose_verts:
            bmesh.ops.delete(bm, geom=loose_verts, context="VERTS")
        bm.normal_update()
        pairs = sum(1 for vertex in bm.verts if vertex.co.x < -tolerance)
        bm.to_mesh(body.data)
        body.data.update()
    finally:
        bm.free()
    body["cartoon_studio_geometry_mirror_pairs"] = pairs
    body["cartoon_studio_geometry_mirror_tolerance"] = tolerance
    body["cartoon_studio_geometry_symmetry_method"] = "bmesh_topology_negative_x_to_positive_x"
    return pairs


def _relax_joint_surface(body, centres, radius, iterations=6, factor=.5):
    """Relax the generated surface inside the spheres around joint centres.

    The Skin modifier fans its surface at every graph branch. Where a fat branch
    leaves a fat node it builds a thin wedge — that is the flap over one hip in
    the review renders — and where a limb narrows it builds a pinch, which is the
    fold at the elbow. Relaxing the vertices inside a joint sphere melts those
    flaps back into the surrounding surface without changing the topology, so the
    body stays one continuous closed skin.

    The region is carried by a temporary vertex group whose weight ramps from 1
    at the joint centre to 0 at the sphere edge, so the relaxation itself cannot
    leave a step where it stops.
    """
    import bpy

    group_name = "Foundry v3 | joint fillet"
    targets = [Vector(value) for value in centres]
    group = body.vertex_groups.new(name=group_name)
    relaxed = 0
    for vertex in body.data.vertices:
        distance = min((vertex.co - point).length for point in targets)
        if distance > radius:
            continue
        falloff = 1.0 - distance / radius
        group.add([vertex.index], falloff * falloff, "REPLACE")
        relaxed += 1

    def clear_fillet_group():
        # Applying a modifier rebuilds the object, so the handle taken above can
        # be stale by the time the group is removed. Look it up by name on the
        # live object instead of trusting the old reference.
        for entry in list(body.vertex_groups):
            if entry.name == group_name:
                body.vertex_groups.remove(entry)

    if not relaxed:
        clear_fillet_group()
        return 0
    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    bpy.context.view_layer.objects.active = body
    modifier = body.modifiers.new("Foundry v3 | joint relaxation", "SMOOTH")
    modifier.vertex_group = group_name
    modifier.factor = factor
    modifier.iterations = iterations
    modifier.use_x = True
    modifier.use_y = True
    modifier.use_z = True
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    clear_fillet_group()
    body.data.update()
    return relaxed


def _bridge_wrist_hands(body) -> int:
    """Bridge detached Skin-modifier palm islands to their forearm wrist loops."""
    import math

    import bmesh
    from mathutils import Vector

    bm = bmesh.new()
    bridge_counts = {"Left": 0, "Right": 0}
    try:
        bm.from_mesh(body.data)
        bm.normal_update()

        def connected_components():
            unseen = set(bm.verts)
            found = []
            while unseen:
                component = set()
                stack = [unseen.pop()]
                while stack:
                    vertex = stack.pop()
                    component.add(vertex)
                    for edge in vertex.link_edges:
                        other = edge.other_vert(vertex)
                        if other in unseen:
                            unseen.remove(other)
                            stack.append(other)
                found.append(component)
            return found

        def component_centre(component):
            return sum((vertex.co for vertex in component), Vector()) / len(component)

        def closest_component(point, components):
            return min(
                components,
                key=lambda component: (component_centre(component) - point).length,
            )

        def boundary_loops_near(point, radius, component):
            remaining = {
                edge for edge in bm.edges
                if edge.is_boundary
                and edge.verts[0] in component
                and edge.verts[1] in component
                and ((edge.verts[0].co + edge.verts[1].co) * 0.5 - point).length <= radius
            }
            loops = []
            while remaining:
                seed = next(iter(remaining))
                loop = set()
                stack = [seed]
                while stack:
                    edge = stack.pop()
                    if edge not in remaining:
                        continue
                    remaining.remove(edge)
                    loop.add(edge)
                    for vertex in edge.verts:
                        stack.extend(
                            linked for linked in vertex.link_edges
                            if linked in remaining and linked.is_boundary
                        )
                vertices = {vertex for edge in loop for vertex in edge.verts}
                if loop and all(
                    sum(1 for edge in vertex.link_edges if edge in loop) == 2
                    for vertex in vertices
                ):
                    loops.append(list(loop))
            return loops

        def closest_loop(point, radius, component):
            loops = boundary_loops_near(point, radius, component)
            if not loops:
                return None

            def loop_distance(loop):
                vertices = {vertex for edge in loop for vertex in edge.verts}
                centre = sum((vertex.co for vertex in vertices), Vector()) / len(vertices)
                return (centre - point).length

            return min(loops, key=loop_distance)

        def cap_patch(component, point, axis):
            faces = [
                face for face in bm.faces
                if all(vertex in component for vertex in face.verts)
            ]
            ranked = sorted(
                faces,
                key=lambda face: (
                    (face.calc_center_median() - point).length
                    + (1.0 - abs(face.normal.dot(axis))) * .08
                ),
            )
            if not ranked:
                return [], []
            seed = ranked[0]
            seed_centre = seed.calc_center_median()
            seed_dot = abs(seed.normal.dot(axis))
            seed_distance = (seed_centre - point).length
            diagnostics = [
                {
                    "centre": [round(value, 5) for value in face.calc_center_median()],
                    "normal_dot": round(face.normal.dot(axis), 5),
                    "distance": round((face.calc_center_median() - point).length, 5),
                }
                for face in ranked[:6]
            ]
            if seed_distance > .20 or seed_dot < .15:
                return [], diagnostics
            patch = []
            threshold = max(.20, seed_dot - .25)
            for face in faces:
                centre = face.calc_center_median()
                if (
                    (centre - seed_centre).length <= .055
                    and (centre - point).length <= .20
                    and abs(face.normal.dot(axis)) >= threshold
                ):
                    patch.append(face)
            return patch or [seed], diagnostics

        for side in ("Left", "Right"):
            wrist = Vector(spec.JOINTS[side + "Wrist"])
            palm = Vector(spec.JOINTS[side + "Palm"])
            axis = (palm - wrist).normalized()
            components = connected_components()
            if len(components) <= 1:
                continue
            body_component = max(components, key=len)
            hand_candidates = [
                component for component in components
                if component is not body_component
            ]
            if not hand_candidates:
                raise RuntimeError(f"{side} wrist bridge has no separate hand component")
            hand_component = closest_component(palm, hand_candidates)

            arm_loop = closest_loop(wrist, .22, body_component)
            palm_loop = closest_loop(palm, .22, hand_component)
            arm_diagnostics = []
            palm_diagnostics = []
            if not arm_loop:
                arm_caps, arm_diagnostics = cap_patch(body_component, wrist, axis)
                if arm_caps:
                    bmesh.ops.delete(bm, geom=arm_caps, context="FACES")
                    components = connected_components()
                    body_component = max(components, key=len)
                    arm_loop = closest_loop(wrist, .22, body_component)
            if not palm_loop:
                palm_caps, palm_diagnostics = cap_patch(hand_component, palm, axis)
                if palm_caps:
                    bmesh.ops.delete(bm, geom=palm_caps, context="FACES")
                    components = connected_components()
                    hand_candidates = [
                        component for component in components
                        if component is not max(components, key=len)
                    ]
                    if hand_candidates:
                        hand_component = closest_component(palm, hand_candidates)
                    palm_loop = closest_loop(palm, .22, hand_component)

            if not arm_loop or not palm_loop:
                raise RuntimeError(
                    f"{side} wrist boundary selection failed: "
                    f"arm_loop={len(arm_loop or [])} palm_loop={len(palm_loop or [])}; "
                    f"arm_faces={arm_diagnostics} palm_faces={palm_diagnostics}"
                )

            arm_count, palm_count = len(arm_loop), len(palm_loop)
            target_count = math.lcm(arm_count, palm_count)
            if target_count > 128:
                raise RuntimeError(
                    f"{side} wrist loops require excessive resampling: "
                    f"{arm_count} vs {palm_count}"
                )
            if target_count != arm_count:
                bmesh.ops.subdivide_edges(
                    bm, edges=arm_loop, cuts=target_count // arm_count - 1,
                    use_grid_fill=False,
                )
            if target_count != palm_count:
                bmesh.ops.subdivide_edges(
                    bm, edges=palm_loop, cuts=target_count // palm_count - 1,
                    use_grid_fill=False,
                )

            components = connected_components()
            body_component = max(components, key=len)
            hand_candidates = [
                component for component in components
                if component is not body_component
            ]
            hand_component = closest_component(palm, hand_candidates)
            arm_loop = closest_loop(wrist, .22, body_component)
            palm_loop = closest_loop(palm, .22, hand_component)
            if not arm_loop or not palm_loop or len(arm_loop) != len(palm_loop):
                raise RuntimeError(f"{side} wrist loop resampling failed")
            # Join the hand to the forearm by welding the two wrist loops
            # instead of bridging them with one band of quads. The band read as
            # a torn strip and as a second bone beside the forearm in the review
            # pack; a weld leaves only the wrist crease.
            def ordered_loop_vertices(loop_edges):
                vertices = []
                for loop_edge in loop_edges:
                    for vertex in loop_edge.verts:
                        if vertex not in vertices:
                            vertices.append(vertex)
                centre = sum(
                    (vertex.co for vertex in vertices), Vector()
                ) / len(vertices)
                direction = (palm - wrist).normalized()
                first = direction.cross(Vector((0.0, 1.0, 0.0)))
                if first.length < 1e-6:
                    first = direction.cross(Vector((1.0, 0.0, 0.0)))
                first.normalize()
                second = direction.cross(first).normalized()
                vertices.sort(key=lambda vertex: math.atan2(
                    (vertex.co - centre).dot(second),
                    (vertex.co - centre).dot(first),
                ))
                return vertices

            arm_vertices = ordered_loop_vertices(arm_loop)
            palm_vertices = ordered_loop_vertices(palm_loop)
            if len(arm_vertices) != len(palm_vertices):
                raise RuntimeError(f"{side} wrist loop pairing failed")
            # Both loops are in angular order, so the pairing only needs the
            # rotation offset that puts the nearest palm vertex under each arm
            # vertex; otherwise the weld would twist the wrist.
            best_offset = min(
                range(len(palm_vertices)),
                key=lambda offset: sum(
                    (arm_vertices[index].co
                     - palm_vertices[(index + offset) % len(palm_vertices)].co).length
                    for index in range(len(arm_vertices))
                ),
            )
            for index, arm_vertex in enumerate(arm_vertices):
                palm_vertex = palm_vertices[(index + best_offset) % len(palm_vertices)]
                palm_vertex.co = arm_vertex.co.copy()
            bmesh.ops.remove_doubles(
                bm, verts=arm_vertices + palm_vertices, dist=1e-4,
            )
            bridge_counts[side] = len(arm_vertices)
            bm.normal_update()

        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        final_components = connected_components()
        if len(final_components) != 1:
            sizes = sorted((len(component) for component in final_components), reverse=True)
            raise RuntimeError(
                f"Wrist bridge did not produce one body component: "
                f"components={len(final_components)} sizes={sizes}"
            )
        bm.to_mesh(body.data)
        body.data.update()
    finally:
        bm.free()
    body["cartoon_studio_wrist_bridge_left_vertices"] = bridge_counts["Left"]
    body["cartoon_studio_wrist_bridge_right_vertices"] = bridge_counts["Right"]
    body["cartoon_studio_wrist_bridge_method"] = "component_aware_bmesh_bridge_loops"
    return bridge_counts["Left"] + bridge_counts["Right"]


def _refine_joint_regions(body, centres, radius, cuts=1):
    """Add loops inside a joint sphere before the surface is mirrored.

    The Skin modifier builds one loop per graph node, so a shoulder has a single
    loop between the chest and the arm. A 90 degree arm raise across that one
    loop is measured as 5x edge stretch no matter how the weights are blended,
    because one edge carries the whole turn. Subdividing only the faces inside
    the joint sphere spreads the same turn over several loops.
    """
    import bmesh

    targets = [Vector(value) for value in centres]
    mesh = bmesh.new()
    subdivided = 0
    try:
        mesh.from_mesh(body.data)
        faces = [
            face for face in mesh.faces
            if min(
                (face.calc_center_median() - point).length for point in targets
            ) <= radius
        ]
        edges = {edge for face in faces for edge in face.edges}
        if edges:
            subdivided = len(edges)
            bmesh.ops.subdivide_edges(
                mesh, edges=list(edges), cuts=cuts, use_grid_fill=True,
            )
            mesh.to_mesh(body.data)
            body.data.update()
    finally:
        mesh.free()
    return subdivided


def _create_skin_graph(gender: str):
    import bpy

    mesh = bpy.data.meshes.new("Foundry v3 | continuous skin graph")
    ordered = list(spec.BODY_SKIN_NODES)
    mesh.from_pydata(
        [spec.JOINTS[name] for name in ordered],
        [(ordered.index(a), ordered.index(b)) for a, b in spec.BODY_SKIN_EDGES],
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
    # One level only. At two levels the smoother shoulder surface reaches above
    # the z=1.98 neck cut, so the cut opens that surface as well and the head
    # bridge receives more than the one neck loop it builds from. Joint
    # smoothness comes from the fillet passes below instead.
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

    # Melt the branch wedges and joint pinches before the surface is mirrored.
    # The hip sphere is deliberately large and slow: the wedge is a thin flap
    # that only collapses under a long, gentle relaxation.
    relaxed = _relax_joint_surface(
        body, [spec.JOINTS["LeftHip"], spec.JOINTS["RightHip"]],
        .19, iterations=8, factor=.35,
    )
    for side in ("Left", "Right"):
        for joint_key, radius, iterations in (
            ("Shoulder", .16, 6),
            ("Elbow", .13, 6),
            ("Wrist", .10, 4),
            ("Knee", .13, 5),
            ("Ankle", .10, 4),
        ):
            relaxed = max(
                relaxed,
                _relax_joint_surface(
                    body, [spec.JOINTS[side + joint_key]],
                    radius, iterations=iterations, factor=.35,
                ),
            )
    body["cartoon_studio_relaxed_joint_vertices"] = relaxed

    # Give the joints loops to bend across before the surface is mirrored.
    refined = 0
    for side in ("Left", "Right"):
        for joint_key, radius in (
            ("Shoulder", .22),
            ("Elbow", .14),
            ("Wrist", .12),
            ("Hip", .20),
            ("Knee", .15),
            ("Ankle", .11),
        ):
            refined = max(
                refined,
                _refine_joint_regions(
                    body, [spec.JOINTS[side + joint_key]], radius,
                ),
            )
    body["cartoon_studio_refined_joint_edges"] = refined

    _symmetrize_surface(body)
    # The hand islands are separate surfaces when the Skin modifier cannot join
    # them at the wrist, so they are bridged before any weight is generated. A
    # failed bridge is recorded and the generated body is kept: the integrity
    # report then shows the islands instead of the character disappearing.
    try:
        _bridge_wrist_hands(body)
    except RuntimeError as error:
        body["cartoon_studio_wrist_bridge_error"] = repr(error)
        print("FOUNDRY_WRIST_BRIDGE_FAILURE " + repr(error))
    # The bridge band between the arm loop and the palm loop is a narrow strip
    # that reads as a second bone beside the forearm. Relaxing both wrists
    # collapses the strip into the arm and rounds the junction.
    for side in ("Left", "Right"):
        _relax_joint_surface(
            body, [spec.JOINTS[side + "Wrist"]], .17,
            iterations=10, factor=.50,
        )
    # The Skin modifier leaves a few millimetre-scale edges where its cap fans
    # meet. Such an edge is 1-3 mm in the rest pose, so any weight difference
    # across it is measured as a huge stretch even though nothing deforms; only
    # the endpoints of those edges are welded, which is well inside the 40 mm
    # finger spacing and the 6 mm head ring spacing.
    tiny_mesh = bmesh.new()
    try:
        tiny_mesh.from_mesh(body.data)
        tiny_edges = [edge for edge in tiny_mesh.edges if edge.calc_length() < 4e-3]
        if tiny_edges:
            tiny_vertices = {vertex for edge in tiny_edges for vertex in edge.verts}
            bmesh.ops.remove_doubles(
                tiny_mesh, verts=list(tiny_vertices), dist=4e-3,
            )
            tiny_mesh.to_mesh(body.data)
            body.data.update()
    finally:
        tiny_mesh.free()
    # The symmetrizer keeps one half and mirrors it onto the other, so whatever
    # flap the first relaxation left now sits on both hips; one more short pass
    # over the pelvis socket takes it off both.
    _relax_joint_surface(
        body, [spec.JOINTS["LeftHip"], spec.JOINTS["RightHip"]],
        .19, iterations=4, factor=.30,
    )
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
    for _pass in range(2):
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
                name: .82 * own.get(name, 0.0) + .18 * averaged.get(name, 0.0)
                for name in names
            })
        smoothed = next_weights

    # Identify finger segments and their proximal-to-distal order.
    finger_segments = []
    for bone_name, head_key, tail_key, _parent, _deform in spec.BONES:
        side = (
            "Left" if bone_name.startswith("Left")
            else "Right" if bone_name.startswith("Right")
            else None
        )
        digit = next(
            (
                token for token in ("Thumb", "Index", "Middle", "Ring", "Little")
                if token in bone_name
            ),
            None,
        )
        if side and digit:
            segment_index = (
                0 if bone_name.endswith("Proximal")
                else 1 if bone_name.endswith("Intermediate")
                else 2
            )
            finger_segments.append((
                side, digit, bone_name,
                Vector(spec.JOINTS[head_key]), Vector(spec.JOINTS[tail_key]),
                segment_index,
            ))

    # Twist share ramps smoothly through the central limb segment and never
    # replaces more than 35% of the primary bone's pair weight.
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
                weights = smoothed[vertex_index]
                pair_total = weights.get(base_name, 0.0) + weights.get(twist_name, 0.0)
                if pair_total <= 1e-8:
                    continue
                if _segment_distance(vertex.co, start, end) > .18:
                    twist_share = 0.0
                else:
                    progress = max(
                        0.0,
                        min(1.0, (vertex.co - start).dot(segment) / length_squared),
                    )
                    ramp = max(0.0, min(1.0, (progress - .15) / .70))
                    ramp = ramp * ramp * (3.0 - 2.0 * ramp)
                    twist_share = .35 * ramp
                weights[base_name] = pair_total * (1.0 - twist_share)
                weights[twist_name] = pair_total * twist_share

    digit_bones = {
        name for _side, _digit, name, _start, _end, _segment_index in finger_segments
    }
    for index, vertex in enumerate(body.data.vertices):
        nearest = min(
            (
                (
                    _segment_distance(vertex.co, start, end),
                    side,
                    digit,
                    segment_index,
                    max(
                        0.0,
                        min(
                            1.0,
                            (vertex.co - start).dot(end - start)
                            / max((end - start).length_squared, 1e-10),
                        ),
                    ),
                )
                for side, digit, _name, start, end, segment_index in finger_segments
            ),
            default=(1e9, "", "", 0, 0.0),
        )
        distance, side, digit, segment_index, segment_t = nearest
        # The digit block fades into the palm instead of switching on at a fixed
        # distance: a hard switch left the measured fist edge at 4x because the
        # two ends of one edge were on opposite sides of the boundary.
        settled = 1.0 - _smoothstep((distance - .025) / .025)
        without_digits = {
            name: value for name, value in smoothed[index].items()
            if name not in digit_bones
        }
        if settled <= 1e-8:
            values = without_digits
        else:
            allowed = {
                name
                for item_side, item_digit, name, _start, _end, _segment_index
                in finger_segments
                if item_side == side and item_digit == digit
            } | {side + "Hand", side + "LowerArm"}
            values = {
                name: value for name, value in smoothed[index].items()
                if name in allowed and value > 1e-8
            }
            hand_name = side + "Hand"
            lower_name = side + "LowerArm"
            chain = [
                side + digit + "Proximal",
                side + digit + "Intermediate",
                side + digit + "Distal",
            ]
            if segment_index == 0:
                digit_values = {
                    chain[0]: 1.0 - segment_t,
                    chain[1]: segment_t,
                }
            elif segment_index == 1:
                digit_values = {
                    chain[1]: 1.0 - segment_t,
                    chain[2]: segment_t,
                }
            else:
                digit_values = {chain[2]: 1.0}
            digit_values = {
                name: value for name, value in digit_values.items()
                if value > 1e-8
            }
            target_hand_share = (0.55, 0.12, 0.18)[segment_index]
            hand_share = max(values.get(hand_name, 0.0), target_hand_share)
            lower_share = min(values.get(lower_name, 0.0), .08)
            lower_share = min(lower_share, max(0.0, 1.0 - hand_share))
            digit_total = sum(digit_values.values())
            available = max(0.0, 1.0 - hand_share - lower_share)
            if digit_total > 1e-8:
                values = {
                    name: value * available / digit_total
                    for name, value in digit_values.items()
                }
                values[hand_name] = hand_share
                if lower_share > 1e-8:
                    values[lower_name] = lower_share
            else:
                values = {hand_name: 1.0}
            if settled < 1.0:
                values = blend_weight_maps(
                    values, without_digits, 1.0 - settled,
                )
        if not values:
            fallback = side + "Hand" if side else "Hips"
            values = {fallback: 1.0}
        ranked = sorted(values.items(), key=lambda item: item[1], reverse=True)[:4]
        total = sum(value for _name, value in ranked) or 1.0
        smoothed[index] = {name: value / total for name, value in ranked}

    # Prevent opposite-side leg groups from leaking across the pelvis midline.
    left_leg_groups = {
        "LeftUpperLeg", "LeftUpperLegTwist", "LeftLowerLeg", "LeftFoot", "LeftToes"
    }
    right_leg_groups = {
        "RightUpperLeg", "RightUpperLegTwist", "RightLowerLeg", "RightFoot", "RightToes"
    }
    for index, vertex in enumerate(body.data.vertices):
        values = smoothed[index]
        # Leg influences must stay below the pelvis. Bone heat can leak a
        # same-side thigh group up the torso/shoulder because it is geometrically
        # close in a narrow mesh; fade those influences out above the hip cap.
        for side, leg_group_names in (("Left", left_leg_groups), ("Right", right_leg_groups)):
            hip_z = spec.JOINTS[side + "Hip"][2]
            leg_factor = _smoothstep((hip_z + .12 - vertex.co.z) / .28)
            transferred = 0.0
            for group in leg_group_names:
                current = values.get(group, 0.0)
                kept = current * leg_factor
                transferred += current - kept
                if kept > 1e-8:
                    values[group] = kept
                else:
                    values.pop(group, None)
            if transferred > 1e-8:
                target = (
                    "Head" if vertex.co.z >= 2.02
                    else "Chest" if vertex.co.z >= 1.55
                    else "Spine" if vertex.co.z > 1.12
                    else "Hips"
                )
                values[target] = values.get(target, 0.0) + transferred
        # The pelvis centre column belongs to Hips and Spine. Above the hip cap
        # the crotch seam must not follow a swinging thigh, so leg influence is
        # drawn to zero across the midline as the vertex rises to the hip joint.
        if vertex.co.z > .78 and abs(vertex.co.x) < .12:
            midline = _smoothstep((vertex.co.z - .78) / .20)
            transferred = 0.0
            for group_name in left_leg_groups | right_leg_groups:
                current = values.get(group_name, 0.0)
                kept = current * (1.0 - midline)
                transferred += current - kept
                if kept > 1e-8:
                    values[group_name] = kept
                else:
                    values.pop(group_name, None)
            if transferred > 1e-8:
                values["Hips"] = values.get("Hips", 0.0) + transferred
        if not values:
            values = {"Hips": 1.0}
        ranked = sorted(values.items(), key=lambda item: item[1], reverse=True)[:4]
        total = sum(value for _name, value in ranked) or 1.0
        smoothed[index] = {name: value / total for name, value in ranked}

    # Continuous anatomical envelopes. All joint and region masks have feathered
    # entry/exit; no vertex changes its weighting because it crossed a hard box.
    from .head_builder import HEAD_PROFILE

    def head_half_width(z):
        if z <= HEAD_PROFILE[0][0]:
            return HEAD_PROFILE[0][1]
        for lower, upper in zip(HEAD_PROFILE, HEAD_PROFILE[1:]):
            if z <= upper[0]:
                amount = (z - lower[0]) / (upper[0] - lower[0])
                return lower[1] * (1.0 - amount) + upper[1] * amount
        return HEAD_PROFILE[-1][1]

    def blend_joint_pair(
        weights, first, first_twist, second, second_twist, second_share, factor
    ):
        target = dict(weights)
        _redistribute_joint_pair(
            target, first, first_twist, second, second_twist, second_share
        )
        blended = blend_weight_maps(weights, target, factor)
        weights.clear()
        weights.update(blended)

    gender = body.get("cartoon_studio_gender", "male")
    for index, vertex in enumerate(body.data.vertices):
        point = vertex.co
        values = smoothed[index]
        total_weight = sum(values.values()) or 1.0

        # The head weight follows the actual grown-head profile and fades into
        # Neck/Chest/Spine continuously at the shared lower-head boundary.
        head_width = head_half_width(point.z)
        head_lateral_factor = 1.0 - _smoothstep(
            (abs(point.x) - head_width * 1.02) / max(head_width * .22, .02)
        )
        head_vertical_factor = _smoothstep((point.z - 1.90) / .20)
        head_factor = head_lateral_factor * head_vertical_factor
        current_head = values.get("Head", 0.0)
        desired_head = total_weight * head_factor
        if desired_head > current_head:
            deficit = desired_head - current_head
            other_total = max(total_weight - current_head, 1e-8)
            for name, current in list(values.items()):
                if name == "Head":
                    continue
                kept = max(0.0, current - deficit * current / other_total)
                if kept > 1e-8:
                    values[name] = kept
                else:
                    values.pop(name, None)
            values["Head"] = desired_head
        elif current_head > desired_head:
            removed = current_head - desired_head
            values["Head"] = desired_head
            neck_share = 1.0 - _smoothstep((point.z - 2.02) / .25)
            chest_share = _smoothstep((point.z - 1.55) / .45)
            to_neck = removed * neck_share
            remainder = removed - to_neck
            to_chest = remainder * chest_share
            to_spine = remainder - to_chest
            values["Neck"] = values.get("Neck", 0.0) + to_neck
            values["Chest"] = values.get("Chest", 0.0) + to_chest
            values["Spine"] = values.get("Spine", 0.0) + to_spine

        # Neck influence is bounded by its tapered cross-section, with a
        # continuous lateral fade rather than the former x/z seam gate.
        neck_radius = max(spec.RADII["Neck"][gender])
        neck_radial_distance = (point.x * point.x + point.y * point.y) ** .5
        neck_lateral = 1.0 - _smoothstep(
            (neck_radial_distance - neck_radius * .85)
            / max(neck_radius * .45, .02)
        )
        neck_vertical = (
            _smoothstep((point.z - 1.82) / .12)
            * (1.0 - _smoothstep((point.z - 2.02) / .24))
        )
        neck_factor = neck_lateral * neck_vertical
        neck_weight = values.get("Neck", 0.0)
        neck_cap = total_weight * neck_factor
        if neck_weight > neck_cap:
            removed = neck_weight - neck_cap
            if neck_cap > 1e-8:
                values["Neck"] = neck_cap
            else:
                values.pop("Neck", None)
            chest_share = _smoothstep((point.z - 1.48) / .42)
            values["Chest"] = values.get("Chest", 0.0) + removed * chest_share
            values["Spine"] = values.get("Spine", 0.0) + removed * (1.0 - chest_share)

        for side in ("Left", "Right"):
            shoulder = Vector(spec.JOINTS[side + "Shoulder"])
            elbow = Vector(spec.JOINTS[side + "Elbow"])
            wrist = Vector(spec.JOINTS[side + "Wrist"])
            hip = Vector(spec.JOINTS[side + "Hip"])
            knee = Vector(spec.JOINTS[side + "Knee"])
            ankle = Vector(spec.JOINTS[side + "Ankle"])

            # Shoulder/clavicle transition: the old hard axial/radial box caused
            # the measured 2.5-5.65x arm-raise edge stretches.
            shoulder_t = _projection_parameter(point, shoulder, elbow)
            shoulder_distance = _segment_distance(point, shoulder, elbow)
            # The envelope must reach the arm surface and stop there. At a 0.40
            # radial reach it also caught torso vertices 0.29 away from the arm
            # axis and made them 83% upper arm, which is what tore the chest in
            # the 90 and 150 degree arm-raise poses.
            shoulder_proximity = radial_falloff(shoulder_distance, .06, .26)
            shoulder_mask = (
                soft_window(shoulder_t, -.20, .70, .25) * shoulder_proximity
            )
            upper_name = side + "UpperArm"
            upper_twist = side + "UpperArmTwist"
            shoulder_name = side + "Shoulder"
            torso_names = ("Neck", "Spine", "Chest", "Hips")
            shoulder_names = (
                upper_name, upper_twist, shoulder_name, *torso_names
            )
            shoulder_total = sum(values.get(name, 0.0) for name in shoulder_names)
            if shoulder_total > 1e-8 and shoulder_mask > 1e-8:
                upper_share = .15 + .85 * (
                    _smoothstep((shoulder_t + .15) / .90) * shoulder_proximity
                )
                twist_ratio = min(
                    .25,
                    values.get(upper_twist, 0.0)
                    / max(values.get(upper_name, 0.0) + values.get(upper_twist, 0.0), 1e-8),
                )
                target = {
                    name: 0.0 for name in shoulder_names
                }
                target[upper_name] = shoulder_total * upper_share * (1.0 - twist_ratio)
                target[upper_twist] = shoulder_total * upper_share * twist_ratio
                target[shoulder_name] = shoulder_total * (1.0 - upper_share)
                blended_shoulder = blend_weight_maps(
                    {name: values.get(name, 0.0) for name in shoulder_names},
                    target, shoulder_mask,
                )
                for name in shoulder_names:
                    if name in blended_shoulder:
                        values[name] = blended_shoulder[name]
                    else:
                        values.pop(name, None)

            # Elbow and wrist blend the adjacent segments with soft radial and
            # axial falloff, preserving the original local influence total.
            elbow_t = _projection_parameter(point, elbow, wrist)
            elbow_mask = (
                soft_window(elbow_t, -.12, .75, .25)
                * radial_falloff(_segment_distance(point, elbow, wrist), .06, .28)
            )
            blend_joint_pair(
                values,
                side + "UpperArm", side + "UpperArmTwist",
                side + "LowerArm", side + "LowerArmTwist",
                .50 + .10 * _smoothstep((elbow_t + .10) / .80),
                elbow_mask,
            )

            # Hip socket and knee hinge use the same continuous treatment.
            hip_t = _projection_parameter(point, hip, knee)
            hip_mask = (
                soft_window(hip_t, -.18, .32, .12)
                * radial_falloff(_segment_distance(point, hip, knee), .10, .35)
            )
            blend_joint_pair(
                values, "Hips", None,
                side + "UpperLeg", side + "UpperLegTwist",
                .20 + .55 * _smoothstep((hip_t + .10) / .80),
                hip_mask,
            )
            knee_t = _projection_parameter(point, knee, ankle)
            knee_mask = (
                soft_window(knee_t, -.15, .20, .22)
                * radial_falloff(_segment_distance(point, knee, ankle), .08, .30)
            )
            blend_joint_pair(
                values, side + "UpperLeg", side + "UpperLegTwist",
                side + "LowerLeg", None,
                .45 + .15 * _smoothstep((knee_t + .15) / .75),
                knee_mask,
            )

        # Foot/toe weights fade from the ankle onto the foot surface; no hard
        # z/y region test that can split an edge at the edge of the foot.
        left_x = spec.JOINTS["LeftAnkle"][0]
        right_x = spec.JOINTS["RightAnkle"][0]
        foot_side = (
            "Left" if abs(point.x - left_x) <= abs(point.x - right_x) else "Right"
        )
        foot_x = left_x if foot_side == "Left" else right_x
        foot_factor = (
            radial_falloff(point.z, .06, .24)
            * radial_falloff(max(0.0, point.y - .02), .02, .18)
            * radial_falloff(abs(point.x - foot_x), .12, .26)
        )
        if foot_factor > 1e-8:
            foot_name = foot_side + "Foot"
            toe_name = foot_side + "Toes"
            foot_total = values.get(foot_name, 0.0) + values.get(toe_name, 0.0)
            for group_name, current in list(values.items()):
                if group_name in {foot_name, toe_name}:
                    continue
                moved = current * foot_factor
                kept = current - moved
                foot_total += moved
                if kept > 1e-8:
                    values[group_name] = kept
                else:
                    values.pop(group_name, None)
            toe_share = _smoothstep((-point.y - .12) / .16)
            values[foot_name] = foot_total * (1.0 - toe_share)
            values[toe_name] = foot_total * toe_share

        if not values:
            values = {"Hips": 1.0}
        smoothed[index] = values

    # Topology smoothing is applied with a continuous distance mask. The
    # former x/z/radius inclusion gates created a second set of hard seams.
    def smooth_weight_transition(group_names, center, radius, passes=6, blend=.5):
        nonlocal smoothed
        center = Vector(center)
        influence = [
            radial_falloff((vertex.co - center).length, radius * .45, radius)
            for vertex in body.data.vertices
        ]
        smoothed = smooth_weight_maps(
            smoothed, neighbours, tuple(group_names),
            factor=blend, repeat=passes, influence=influence,
        )

    # A measured spine-bend/twist edge crossed from Spine into Hips on only
    # one side of the centre line; smooth that torso junction on its own band.
    smooth_weight_transition(
        ("Hips", "Spine", "Chest"),
        spec.JOINTS["Spine"], .30, passes=3, blend=.25,
    )
    smooth_weight_transition(
        ("Spine", "Chest", "Neck", "Head"),
        spec.JOINTS["Neck"], .42, passes=6, blend=.30,
    )
    for side in ("Left", "Right"):
        smooth_weight_transition(
            (
                "Spine", "Chest", side + "Shoulder",
                side + "UpperArm", side + "UpperArmTwist",
            ),
            spec.JOINTS[side + "Shoulder"], .42, passes=4, blend=.30,
        )
        smooth_weight_transition(
            (
                side + "UpperArm", side + "UpperArmTwist",
                side + "LowerArm", side + "LowerArmTwist",
            ),
            spec.JOINTS[side + "Elbow"], .28, passes=3, blend=.25,
        )
        smooth_weight_transition(
            (
                side + "LowerArm", side + "LowerArmTwist", side + "Hand",
            ),
            spec.JOINTS[side + "Wrist"], .24, passes=3, blend=.25,
        )
        smooth_weight_transition(
            (
                "Hips", "Spine", side + "UpperLeg", side + "UpperLegTwist",
            ),
            spec.JOINTS[side + "Hip"], .25, passes=3, blend=.25,
        )
        smooth_weight_transition(
            (
                side + "UpperLeg", side + "UpperLegTwist",
                side + "LowerLeg",
            ),
            spec.JOINTS[side + "Knee"], .22, passes=3, blend=.25,
        )
        smooth_weight_transition(
            (side + "LowerLeg", side + "Foot", side + "Toes"),
            spec.JOINTS[side + "Ankle"], .14, passes=2, blend=.18,
        )

    # Final segment projection after topology smoothing. These masks retain
    # influence only around the actual limb segments and taper continuously
    # beyond the segment ends, rather than creating another hard boundary.
    for index, vertex in enumerate(body.data.vertices):
        point = vertex.co
        values = smoothed[index]

        # Reassert a continuous head/neck partition after graph smoothing.
        # Both masks share the same transition so adjacent vertices cannot
        # switch abruptly between Head, Neck and torso groups.
        total_weight = sum(values.values()) or 1.0
        head_width = head_half_width(point.z)
        head_lateral_factor = 1.0 - _smoothstep(
            (abs(point.x) - head_width * 1.40) / max(head_width * .35, .025)
        )
        head_vertical_factor = _smoothstep((point.z - 1.90) / .20)
        head_factor = head_lateral_factor * head_vertical_factor

        neck_radius = max(spec.RADII["Neck"][gender])
        neck_radial_distance = (point.x * point.x + point.y * point.y) ** .5
        neck_lateral = 1.0 - _smoothstep(
            (neck_radial_distance - neck_radius * .85)
            / max(neck_radius * .45, .02)
        )
        neck_vertical = (
            _smoothstep((point.z - 1.82) / .12)
            * (1.0 - _smoothstep((point.z - 2.02) / .24))
        )
        neck_factor = neck_lateral * neck_vertical

        desired_head = total_weight * head_factor
        desired_neck = total_weight * neck_factor * (1.0 - head_factor)
        desired_rest = max(0.0, total_weight - desired_head - desired_neck)
        rest_weights = {
            name: weight for name, weight in values.items()
            if name not in {"Head", "Neck"}
        }
        rest_total = sum(rest_weights.values())
        if desired_rest > 1e-8:
            if rest_total > 1e-8:
                scale = desired_rest / rest_total
                rest_weights = {
                    name: weight * scale for name, weight in rest_weights.items()
                }
            else:
                rest_weights = {"Chest": desired_rest}
        else:
            rest_weights = {}
        values.clear()
        values.update(rest_weights)
        if desired_head > 1e-8:
            values["Head"] = desired_head
        if desired_neck > 1e-8:
            values["Neck"] = desired_neck

        def attenuate_groups(group_names, keep, destinations):
            group_names = tuple(group_names)
            original = {name: values.get(name, 0.0) for name in group_names}
            total = sum(original.values())
            if total <= 1e-8:
                return
            keep = max(0.0, min(1.0, keep))
            removed = total * (1.0 - keep)
            for name, weight in original.items():
                retained = weight * keep
                if retained > 1e-8:
                    values[name] = retained
                else:
                    values.pop(name, None)
            shares = {name: max(0.0, share) for name, share in destinations.items()}
            share_total = sum(shares.values())
            if share_total <= 1e-8:
                shares = {"Chest": 1.0}
                share_total = 1.0
            for name, share in shares.items():
                if share > 1e-8:
                    values[name] = values.get(name, 0.0) + removed * share / share_total

        for side in ("Left", "Right"):
            shoulder = Vector(spec.JOINTS[side + "Shoulder"])
            elbow = Vector(spec.JOINTS[side + "Elbow"])
            wrist = Vector(spec.JOINTS[side + "Wrist"])
            upper_t = _projection_parameter(point, shoulder, elbow)
            upper_distance = _segment_distance(point, shoulder, elbow)
            upper_radius = max(
                *spec.RADII[side + "Shoulder"][gender],
                *spec.RADII[side + "UpperArm"][gender],
                *spec.RADII[side + "Elbow"][gender],
            )
            lower_t = _projection_parameter(point, elbow, wrist)
            lower_distance = _segment_distance(point, elbow, wrist)
            lower_radius = max(
                *spec.RADII[side + "Elbow"][gender],
                *spec.RADII[side + "Wrist"][gender],
            )

            upper_end_falloff = _smoothstep((upper_t - 1.0) / .35)
            lower_end_falloff = _smoothstep((lower_t - 1.15) / .35)
            upper_mask = (
                soft_window(upper_t, 0.0, 1.0, .35)
                * radial_falloff(upper_distance, upper_radius, upper_radius * 2.0)
            )
            lower_mask = (
                soft_window(lower_t, 0.0, 1.15, .35)
                * radial_falloff(lower_distance, lower_radius, lower_radius * 2.0)
            )
            shoulder_zone = (
                soft_window(upper_t, -.30, .20, .25)
                * radial_falloff(upper_distance, upper_radius * .8, upper_radius * 2.0)
            )
            wrist_zone = (
                soft_window(lower_t, .70, 1.30, .25)
                * radial_falloff(lower_distance, lower_radius * .8, lower_radius * 2.0)
            )
            upper_keep = max(
                upper_mask * (1.0 - upper_end_falloff), shoulder_zone
            )
            lower_keep = max(
                lower_mask * (1.0 - lower_end_falloff), wrist_zone
            )

            lower_destination = (
                lower_mask * _smoothstep((lower_t + .05) / .45)
            )
            shoulder_destination = (
                radial_falloff(upper_distance, upper_radius * .75, upper_radius * 1.55)
                * (1.0 - _smoothstep((upper_t + .05) / .40))
            )
            torso_destination = max(
                0.0, 1.0 - lower_destination - shoulder_destination
            )
            attenuate_groups(
                (side + "UpperArm", side + "UpperArmTwist"),
                upper_keep,
                {
                    side + "LowerArm": lower_destination,
                    side + "Shoulder": shoulder_destination,
                    "Chest": torso_destination * _smoothstep((point.z - 1.45) / .35),
                    "Spine": torso_destination * (
                        1.0 - _smoothstep((point.z - 1.45) / .35)
                    ),
                },
            )

            upper_destination = (
                upper_mask * (1.0 - _smoothstep((lower_t + .05) / .45))
            )
            hand_destination = lower_end_falloff
            lower_torso_destination = max(
                0.0, 1.0 - upper_destination - hand_destination
            )
            attenuate_groups(
                (side + "LowerArm", side + "LowerArmTwist"),
                lower_keep,
                {
                    side + "UpperArm": upper_destination,
                    side + "Hand": hand_destination,
                    "Chest": lower_torso_destination
                    * _smoothstep((point.z - 1.45) / .35),
                    "Spine": lower_torso_destination
                    * (1.0 - _smoothstep((point.z - 1.45) / .35)),
                },
            )

            # Reblend both sides of the elbow after segment projection.
            elbow_t = _projection_parameter(point, elbow, wrist)
            elbow_mask = (
                soft_window(elbow_t, -.20, .20, .25)
                * radial_falloff(
                    _segment_distance(point, elbow, wrist), .08, .30
                )
            )
            blend_joint_pair(
                values,
                side + "UpperArm", side + "UpperArmTwist",
                side + "LowerArm", side + "LowerArmTwist",
                .45 + .15 * _smoothstep((elbow_t + .10) / .75),
                elbow_mask,
            )

            # Stabilize the hand/wrist seam on both sides of the wrist pivot.
            wrist_hand_factor = (
                soft_window(lower_t, .80, 1.45, .35)
                * radial_falloff(
                    lower_distance, lower_radius * .8, lower_radius * 2.0
                )
            )
            if wrist_hand_factor > 1e-8:
                total_weight = sum(values.values()) or 1.0
                current_hand = values.get(side + "Hand", 0.0)
                desired_hand = current_hand + (
                    total_weight * .95 - current_hand
                ) * wrist_hand_factor
                delta = desired_hand - current_hand
                if delta > 1e-8:
                    other_total = max(total_weight - current_hand, 1e-8)
                    for name, weight in list(values.items()):
                        if name == side + "Hand":
                            continue
                        kept = max(0.0, weight - delta * weight / other_total)
                        if kept > 1e-8:
                            values[name] = kept
                        else:
                            values.pop(name, None)
                    values[side + "Hand"] = desired_hand
                elif delta < -1e-8:
                    values[side + "Hand"] = desired_hand
                    values[side + "LowerArm"] = (
                        values.get(side + "LowerArm", 0.0) - delta
                    )

            hip = Vector(spec.JOINTS[side + "Hip"])
            knee = Vector(spec.JOINTS[side + "Knee"])
            ankle = Vector(spec.JOINTS[side + "Ankle"])
            hip_t = _projection_parameter(point, hip, knee)
            hip_mask = (
                soft_window(hip_t, -.18, .32, .16)
                * radial_falloff(_segment_distance(point, hip, knee), .10, .35)
            )
            blend_joint_pair(
                values, "Hips", None,
                side + "UpperLeg", side + "UpperLegTwist",
                .20 + .55 * _smoothstep((hip_t + .10) / .80),
                hip_mask,
            )
            knee_t = _projection_parameter(point, knee, ankle)
            knee_mask = (
                soft_window(knee_t, -.15, .20, .22)
                * radial_falloff(_segment_distance(point, knee, ankle), .08, .30)
            )
            blend_joint_pair(
                values, side + "UpperLeg", side + "UpperLegTwist",
                side + "LowerLeg", None,
                .45 + .15 * _smoothstep((knee_t + .15) / .75),
                knee_mask,
            )

        smoothed[index] = values

    # Midline fade only affects upper-thigh groups; lower legs and feet must
    # not be pulled toward Hips merely because their geometry approaches center.
    for index, vertex in enumerate(body.data.vertices):
        values = smoothed[index]
        midline_factor = _smoothstep(abs(vertex.co.x) / .04)
        if vertex.co.x < -1e-5:
            forbidden = right_leg_groups
            same_side = "Left"
        elif vertex.co.x > 1e-5:
            forbidden = left_leg_groups
            same_side = "Right"
        else:
            forbidden = left_leg_groups | right_leg_groups
            same_side = None
        transferred = sum(values.pop(name, 0.0) for name in forbidden)
        if same_side is not None:
            for name in (same_side + "UpperLeg", same_side + "UpperLegTwist"):
                current = values.get(name, 0.0)
                kept = current * midline_factor
                transferred += current - kept
                if kept > 1e-8:
                    values[name] = kept
                else:
                    values.pop(name, None)
        if transferred > 1e-8:
            values["Hips"] = values.get("Hips", 0.0) + transferred

    # Finger webbing is shared hand surface. The edge diagnostics found
    # adjacent vertices assigned to different digit chains, and abrupt
    # finger-to-palm boundaries. Keep those webbing edges on the Hand group.
    digit_tokens = ("Thumb", "Index", "Middle", "Ring", "Little")

    def vertex_digits(weights):
        return {
            token
            for name, weight in weights.items()
            if name in digit_bones and weight > .02
            for token in digit_tokens
            if token in name
        }

    cross_digit_vertices = set()
    finger_boundary_vertices = set()
    for edge in body.data.edges:
        left, right = edge.vertices
        left_weights, right_weights = smoothed[left], smoothed[right]
        left_digits = vertex_digits(left_weights)
        right_digits = vertex_digits(right_weights)
        if left_digits and right_digits and left_digits != right_digits:
            cross_digit_vertices.update((left, right))
        for side in ("Left", "Right"):
            digit_names = [
                name for name in digit_bones if name.startswith(side)
            ]
            left_digit_total = sum(left_weights.get(name, 0.0) for name in digit_names)
            right_digit_total = sum(right_weights.get(name, 0.0) for name in digit_names)
            left_hand = left_weights.get(side + "Hand", 0.0)
            right_hand = right_weights.get(side + "Hand", 0.0)
            # The measured fist edge was a Hand-only palm vertex adjacent to a
            # thumb-distal vertex. Detect that transition from actual weights,
            # not from token-set equality alone.
            if left_hand >= .45 and right_digit_total >= .35:
                finger_boundary_vertices.add(right)
            if right_hand >= .45 and left_digit_total >= .35:
                finger_boundary_vertices.add(left)
            if left_digit_total < .12 and right_digit_total >= .60:
                finger_boundary_vertices.add(right)
            if right_digit_total < .12 and left_digit_total >= .60:
                finger_boundary_vertices.add(left)
    body["cartoon_studio_cross_digit_vertex_count"] = len(cross_digit_vertices)
    body["cartoon_studio_finger_boundary_vertex_count"] = len(finger_boundary_vertices)

    def transfer_digit_weights_to_hand(index, fraction):
        values = smoothed[index]
        for side in ("Left", "Right"):
            digit_names = [
                name for name, weight in values.items()
                if name.startswith(side)
                and any(token in name for token in digit_tokens)
                and weight > 1e-8
            ]
            moved = sum(values[name] * fraction for name in digit_names)
            if moved <= 1e-8:
                continue
            for name in digit_names:
                kept = values[name] * (1.0 - fraction)
                if kept > 1e-8:
                    values[name] = kept
                else:
                    values.pop(name, None)
            values[side + "Hand"] = values.get(side + "Hand", 0.0) + moved

    # The webbing band immediately in front of the palm follows the Hand bone.
    # It includes the thumb-to-little-finger web where graph adjacency alone can
    # miss a boundary vertex because both sides already carry digit weights.
    for index, vertex in enumerate(body.data.vertices):
        point = vertex.co
        # The webbing band belongs to the palm surface, so it is keyed on the
        # distance to the wrist-to-palm segment. Keyed on height it also caught
        # the hanging digits, which the fist pose measured as a 4x stretch
        # between two vertices in the middle of a finger.
        palm_distance = min(
            _segment_distance(
                point,
                Vector(spec.JOINTS[side + "Wrist"]),
                Vector(spec.JOINTS[side + "Palm"]),
            )
            for side in ("Left", "Right")
        )
        palm_band_factor = 1.0 - _smoothstep((palm_distance - .055) / .045)
        values = smoothed[index]
        for side in ("Left", "Right"):
            hand_name = side + "Hand"
            digit_names = [
                name for name, weight in values.items()
                if name.startswith(side)
                and any(token in name for token in digit_tokens)
                and weight > 1e-8
            ]
            digit_total = sum(values[name] for name in digit_names)
            current_hand = values.get(hand_name, 0.0)
            transfer = min(
                digit_total,
                max(0.0, .95 - current_hand) * palm_band_factor,
            )
            if transfer <= 1e-8 or digit_total <= 1e-8:
                continue
            retained = (digit_total - transfer) / digit_total
            for name in digit_names:
                values[name] *= retained
            values[hand_name] = current_hand + transfer

    # Apply the adjacency-derived boundary correction last, so palm-band
    # blending cannot reintroduce the measured fist/webbing discontinuity.
    for index in cross_digit_vertices:
        transfer_digit_weights_to_hand(index, 1.0)
    for index in finger_boundary_vertices - cross_digit_vertices:
        transfer_digit_weights_to_hand(index, .95)

    # Reapply the glTF influence cap and normalization after joint redistribution.
    for index, weights in enumerate(smoothed):
        ranked = sorted(weights.items(), key=lambda item: item[1], reverse=True)[:4]
        total = sum(value for _name, value in ranked) or 1.0
        smoothed[index] = {name: value / total for name, value in ranked}

    # Enforce bilateral weight symmetry only across matching anatomical digits.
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
        digit_tokens = ("Thumb", "Index", "Middle", "Ring", "Little")
        own_digits = {
            token for name, weight in left_weights.items()
            if weight > .02 for token in digit_tokens if token in name
        }
        mirror_digits = {
            token for name, weight in right_weights.items()
            if weight > .02 for token in digit_tokens if token in name
        }
        if (
            len(own_digits) > 1
            or len(mirror_digits) > 1
            or own_digits != mirror_digits
        ):
            continue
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

    # Reassert semantic ownership after mirroring. The mirrored-pair
    # averaging above can otherwise restore cross-side pelvis weights.
    left_leg_groups = {
        "LeftUpperLeg", "LeftUpperLegTwist", "LeftLowerLeg", "LeftFoot", "LeftToes"
    }
    right_leg_groups = {
        "RightUpperLeg", "RightUpperLegTwist", "RightLowerLeg", "RightFoot", "RightToes"
    }
    for index, vertex in enumerate(body.data.vertices):
        point = vertex.co
        values = smoothed[index]

        # Reapply the grown head/neck envelope after bilateral averaging.
        # Mirrored-pair averaging must not restore heat outside the head profile.
        total_weight = sum(values.values()) or 1.0
        head_width = head_half_width(point.z)
        head_lateral_factor = 1.0 - _smoothstep(
            (abs(point.x) - head_width * 1.40) / max(head_width * .35, .025)
        )
        head_vertical_factor = _smoothstep((point.z - 1.90) / .20)
        head_factor = head_lateral_factor * head_vertical_factor
        neck_radius = max(spec.RADII["Neck"][gender])
        neck_radial_distance = (point.x * point.x + point.y * point.y) ** .5
        neck_lateral = 1.0 - _smoothstep(
            (neck_radial_distance - neck_radius * .85)
            / max(neck_radius * .45, .02)
        )
        neck_vertical = (
            _smoothstep((point.z - 1.82) / .12)
            * (1.0 - _smoothstep((point.z - 2.02) / .24))
        )
        neck_factor = neck_lateral * neck_vertical
        desired_head = total_weight * head_factor
        desired_neck = total_weight * neck_factor * (1.0 - head_factor)
        desired_rest = max(0.0, total_weight - desired_head - desired_neck)
        rest_weights = {
            name: weight for name, weight in values.items()
            if name not in {"Head", "Neck"}
        }
        rest_total = sum(rest_weights.values())
        if desired_rest > 1e-8:
            if rest_total > 1e-8:
                scale = desired_rest / rest_total
                rest_weights = {
                    name: weight * scale for name, weight in rest_weights.items()
                }
            else:
                rest_weights = {"Chest": desired_rest}
        else:
            rest_weights = {}
        values.clear()
        values.update(rest_weights)
        if desired_head > 1e-8:
            values["Head"] = desired_head
        if desired_neck > 1e-8:
            values["Neck"] = desired_neck

        # Keep the Shoulder bone localized to its canonical joint segment.
        # Its distal heat belongs to UpperArm; above-pivot influence returns to Chest.
        for side in ("Left", "Right"):
            shoulder = Vector(spec.JOINTS[side + "Shoulder"])
            elbow = Vector(spec.JOINTS[side + "Elbow"])
            shoulder_t = _projection_parameter(point, shoulder, elbow)
            shoulder_distance = _segment_distance(point, shoulder, elbow)
            shoulder_keep = (
                soft_window(shoulder_t, -.80, .25, .40)
                * radial_falloff(shoulder_distance, .10, .60)
            )
            shoulder_name = side + "Shoulder"
            current = values.get(shoulder_name, 0.0)
            kept = current * shoulder_keep
            removed = current - kept
            if kept > 1e-8:
                values[shoulder_name] = kept
            else:
                values.pop(shoulder_name, None)
            if removed > 1e-8:
                destination = "Chest" if shoulder_t < 0.0 else side + "UpperArm"
                values[destination] = values.get(destination, 0.0) + removed

        # The narrow neck column belongs to the axial torso chain. Shoulder
        # and upper-arm heat must not rotate the neck's central cross-section.
        neck_region = (
            soft_window(point.z, 1.70, 2.12, .20)
            * radial_falloff((point.x * point.x + point.y * point.y) ** .5, .025, .20)
        )
        removed = 0.0
        for name in (
            "LeftShoulder", "RightShoulder",
            "LeftUpperArm", "RightUpperArm",
            "LeftUpperArmTwist", "RightUpperArmTwist",
        ):
            current = values.get(name, 0.0)
            kept = current * (1.0 - neck_region)
            removed += current - kept
            if kept > 1e-8:
                values[name] = kept
            else:
                values.pop(name, None)
        if removed > 1e-8:
            values["Chest"] = values.get("Chest", 0.0) + removed

        # Palm vertices are close to the wrist-to-palm segment. Keep torso
        # and shoulder groups out of that region; leave digit chains intact.
        for side in ("Left", "Right"):
            wrist = Vector(spec.JOINTS[side + "Wrist"])
            palm = Vector(spec.JOINTS[side + "Palm"])
            hand_t = _projection_parameter(point, wrist, palm)
            hand_distance = _segment_distance(point, wrist, palm)
            hand_region = (
                soft_window(hand_t, -.12, 1.35, .25)
                * radial_falloff(hand_distance, .12, .24)
            )
            forbidden_hand_groups = (
                "Spine", "Chest", "Neck", "Head",
                "LeftShoulder", "RightShoulder",
                "LeftUpperArm", "RightUpperArm",
                "LeftUpperArmTwist", "RightUpperArmTwist",
            )
            transferred = 0.0
            for name in forbidden_hand_groups:
                current = values.get(name, 0.0)
                kept = current * (1.0 - hand_region)
                transferred += current - kept
                if kept > 1e-8:
                    values[name] = kept
                else:
                    values.pop(name, None)
            if transferred > 1e-8:
                hand_name = side + "Hand"
                values[hand_name] = values.get(hand_name, 0.0) + transferred

        # Only upper-thigh groups may transfer into the pelvis at the crotch.
        # LowerLeg, Foot and Toes remain on their own joints.
        pelvis_upper_leg_groups = {
            "LeftUpperLeg", "LeftUpperLegTwist",
            "RightUpperLeg", "RightUpperLegTwist",
        }
        pelvis_midline = (
            soft_window(point.z, .78, 1.05, .20)
            * radial_falloff(abs(point.x), .0, .24)
        )
        transferred = 0.0
        for name in pelvis_upper_leg_groups:
            current = values.get(name, 0.0)
            kept = current * (1.0 - pelvis_midline)
            transferred += current - kept
            if kept > 1e-8:
                values[name] = kept
            else:
                values.pop(name, None)
        if transferred > 1e-8:
            values["Hips"] = values.get("Hips", 0.0) + transferred

        # Enforce left/right leg ownership only after the mirror pass.
        if point.x < -1e-5:
            forbidden = right_leg_groups
        elif point.x > 1e-5:
            forbidden = left_leg_groups
        else:
            forbidden = left_leg_groups | right_leg_groups
        transferred = sum(values.pop(name, 0.0) for name in forbidden)
        if transferred > 1e-8:
            values["Hips"] = values.get("Hips", 0.0) + transferred

        ranked = sorted(values.items(), key=lambda item: item[1], reverse=True)[:4]
        total = sum(value for _name, value in ranked) or 1.0
        smoothed[index] = {name: value / total for name, value in ranked}

    # Every joint override above rewrites weights inside its own mask, so the
    # mask edge is where neighbouring vertices still disagree most, and that
    # disagreement is what the pose battery measures as edge stretch. Three light
    # passes over the real edge graph remove those steps. Digit vertices are
    # skipped so each finger keeps its own chain, the leg side rule is reasserted
    # because averaging crosses the pelvis midline, and the four-influence cap is
    # applied afterwards so smoothing cannot export more than four.
    digit_tokens = ("Thumb", "Index", "Middle", "Ring", "Little")
    for _pass in range(3):
        blended = [dict(row) for row in smoothed]
        for index, own in enumerate(smoothed):
            if any(token in name for name in own for token in digit_tokens):
                continue
            adjacent = neighbours[index]
            if not adjacent:
                continue
            averaged = {}
            for neighbour in adjacent:
                for name, value in smoothed[neighbour].items():
                    averaged[name] = averaged.get(name, 0.0) + value / len(adjacent)
            blended[index] = {
                name: .70 * own.get(name, 0.0) + .30 * averaged.get(name, 0.0)
                for name in set(own) | set(averaged)
            }
        smoothed = blended

    for index, vertex in enumerate(body.data.vertices):
        values = smoothed[index]
        if vertex.co.x < -1e-5:
            forbidden = right_leg_groups
        elif vertex.co.x > 1e-5:
            forbidden = left_leg_groups
        else:
            forbidden = left_leg_groups | right_leg_groups
        transferred = sum(values.pop(name, 0.0) for name in forbidden)
        if transferred > 1e-8:
            values["Hips"] = values.get("Hips", 0.0) + transferred
        ranked = sorted(values.items(), key=lambda item: item[1], reverse=True)[:4]
        total = sum(value for _name, value in ranked) or 1.0
        smoothed[index] = {name: value / total for name, value in ranked}

    # A digit must not share a vertex with another digit. Smoothing spreads one
    # digit's weight into its neighbour across the web, which the isolation
    # report counts, so the nearest chain is kept and the rest moves to that
    # hand. A mirrored pair is resolved together and given mirrored weights,
    # because resolving the two sides independently made them disagree by 0.03.
    handled = set()
    for index, vertex in enumerate(body.data.vertices):
        if index in handled:
            continue
        mirror_index = None
        _co, candidate, distance = mirror_tree.find(
            Vector((-vertex.co.x, vertex.co.y, vertex.co.z))
        )
        if candidate != index and distance <= .02:
            mirror_vertex = body.data.vertices[candidate]
            _back_co, back_index, back_distance = mirror_tree.find(
                Vector((
                    -mirror_vertex.co.x, mirror_vertex.co.y, mirror_vertex.co.z,
                ))
            )
            if back_index == index and back_distance <= .02:
                mirror_index = candidate
        rows = (index,) if mirror_index is None else (index, mirror_index)
        carried = {}
        for row_index in rows:
            for name, weight in smoothed[row_index].items():
                if weight <= 1e-8:
                    continue
                for token in digit_tokens:
                    if token in name:
                        carried[token] = carried.get(token, 0.0) + weight
                        break
        if not carried:
            handled.add(index)
            if mirror_index is not None:
                handled.add(mirror_index)
            continue
        keep = min(
            carried,
            key=lambda token: min(
                _segment_distance(vertex.co, start, end)
                for _side, item_digit, _name, start, end, _item_index
                in finger_segments
                if item_digit == token
            ),
        )
        for row_index in rows:
            values = smoothed[row_index]
            moved = 0.0
            for name in list(values):
                for token in digit_tokens:
                    if token not in name:
                        continue
                    if token != keep:
                        moved += values.pop(name, 0.0)
                    break
            if moved > 1e-8:
                row_side = (
                    "Left" if body.data.vertices[row_index].co.x < 0 else "Right"
                )
                hand_name = row_side + "Hand"
                values[hand_name] = values.get(hand_name, 0.0) + moved
        if mirror_index is not None:
            own = smoothed[index]
            total = sum(own.values()) or 1.0
            smoothed[mirror_index] = {
                mirror_group(name): weight / total for name, weight in own.items()
            }
            handled.add(mirror_index)
        handled.add(index)

    # Welding the sub-millimetre cap edges leaves a matched pair with slightly
    # different weights, and the isolation pass only mirrors the pairs that
    # carry a digit. Every matched pair is mirrored here, so the two sides
    # cannot disagree anywhere on the body.
    for index, vertex in enumerate(body.data.vertices):
        if vertex.co.x >= -1e-5:
            continue
        _co, mirror_index, mirror_distance = mirror_tree.find(
            Vector((-vertex.co.x, vertex.co.y, vertex.co.z))
        )
        if mirror_index == index or mirror_distance > .02:
            continue
        own = smoothed[index]
        total = sum(own.values()) or 1.0
        smoothed[mirror_index] = {
            mirror_group(name): weight / total for name, weight in own.items()
        }

    # Paired vertices were already averaged, limited to four influences and
    # normalized above. The three passes before this point are topology
    # smoothing, so they cannot undo the mirrored tie order the pairs share.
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
    from .head_builder import attach_head
    attach_head(body, gender)
    armature = _create_armature_and_weights(body)
    return body, armature
