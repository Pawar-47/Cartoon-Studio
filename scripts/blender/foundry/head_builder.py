"""Grown head and face surface for the Foundry v3 body.

The head is not a placed object. The body's neck is cut on a plane, and the head
surface is grown ring by ring from that exact cut loop, so the head and the body
share vertices and stay one connected component. Facial features — brow ridge,
eye sockets, lids, nose, lips, ears, cheeks, jaw, chin — are smooth displacement
fields applied to that surface, so no feature floats in front of the skin and no
feature carries its own skin material.

Pure Python at module level: the tables and landmark maths can be tested without
Blender. Blender's ``bpy``/``bmesh`` are imported inside the functions.
"""
from __future__ import annotations

import math

# Chin and crown bound the head height. The body is cut just below the chin so
# the first grown ring reads as jaw rather than as the top of a cone.
CHIN_Z = 2.02
CROWN_Z = 3.05
NECK_CUT_Z = 1.98
HEAD_HEIGHT = CROWN_Z - CHIN_Z
# The neck cut loop is subdivided up to this many segments so the face surface
# has enough resolution for a nose, lips and eyelids.
HEAD_SEGMENT_TARGET = 72
# Twelve transition rings between the neck cut and the first head profile ring.
# Six rings put a 0.31 step of Head weight across one 22 mm edge, which a 70
# degree neck turn measured as a 3.6x stretch; twelve rings halve that step.
HEAD_BRIDGE_FRACTIONS = tuple(index / 12.0 for index in range(1, 13))

# Landmarks as fractions of head height from chin (0) to crown (1); correction
# brief section 4.1.
LANDMARK_FRACTIONS = {
    "eye_line": .59,
    "nose_base": .37,
    "mouth_line": .22,
    "ear_centre": .48,
    "hairline": .86,
}


def landmark_z(name: str) -> float:
    """World Z of a named head landmark."""
    return CHIN_Z + LANDMARK_FRACTIONS[name] * HEAD_HEIGHT


# Head cross-sections from just above the cut upwards:
# (z, half width x, front depth y, back depth y, forward shift y).
# The face is flatter than the skull, so the front depth is consistently
# smaller than the back depth and the whole head sits forward of the neck.
HEAD_PROFILE = (
    (2.04, .175, .130, .175, -.045),
    (2.10, .215, .150, .205, -.050),
    (2.17, .255, .175, .225, -.048),
    (2.25, .295, .205, .240, -.040),
    (2.33, .322, .235, .252, -.032),
    (2.41, .342, .262, .262, -.024),
    (2.50, .355, .268, .285, -.016),
    (2.60, .360, .270, .300, -.010),
    (2.70, .352, .264, .300, -.006),
    (2.80, .335, .250, .295, .0),
    (2.90, .300, .225, .270, .0),
    (2.98, .245, .185, .225, .0),
    (3.02, .160, .125, .155, .0),
    (3.045, .070, .055, .065, .0),
)

EYE_RADIUS = {"male": .054, "female": .052}
# Front-to-back flattening of the eyeball: it is a lens seated in the socket,
# not a ball stuck on the face.
EYE_FLATTEN = .62
# The eyeball has to show a real lens of sclera, iris and pupil inside the lid
# opening. Seated too deep the pack showed one small dark dot; pushed forward it
# showed two balls stuck on the face.
EYE_CENTRE = {"male": (-.145, -.222, 2.615), "female": (-.148, -.220, 2.617)}
EYE_LOOK = (0.0, -1.0, 0.0)
# Sclera, iris and pupil bands as angles from the forward gaze direction.
IRIS_CONE_DEGREES = 26.0
PUPIL_CONE_DEGREES = 12.0


def _field(centre, radii, direction, amplitude):
    return (centre, radii, direction, amplitude)


def feature_fields(gender: str = "male") -> tuple:
    """Every grown facial feature as (centre, radii, direction, amplitude).

    Amplitudes are linear units along ``direction``; the female variants soften
    the brow ridge and jaw, enlarge the eyes and full the lips as the brief
    requires for a separate female design.
    """
    female = str(gender).lower() == "female"
    fields = []

    def add(centre, radii, direction, male, fem):
        length = math.sqrt(sum(component * component for component in direction))
        unit = tuple(component / length for component in direction)
        fields.append(_field(centre, radii, unit, fem if female else male))

    # Brow ridge. The ridge has to lift the skin enough to read as a brow with no
    # separate brow geometry, because no facial feature may carry its own object
    # or its own skin material. A tight vertical radius keeps the ridge crisp.
    for sign in (-1.0, 1.0):
        add((sign * .150, -.256, 2.702), (.100, .090, .030),
            (0.0, -1.0, .10), .026, .015)
    # Eye sockets pushed inward, with a raised lid ridge above and below. The
    # socket is deep enough that the eyeball's front pole sits in it instead of
    # bulging out of the face, and the lids are tight enough to frame the eye.
    for sign in (-1.0, 1.0):
        add((sign * .145, -.268, 2.618), (.088, .078, .052),
            (0.0, 1.0, 0.0), .032, .030)
        add((sign * .145, -.282, 2.672), (.086, .044, .014),
            (0.0, -1.0, 0.0), .020, .017)
        add((sign * .145, -.280, 2.566), (.080, .044, .012),
            (0.0, -1.0, 0.0), .015, .013)
    # Nose: bridge, tip, wings and nostril dimples.
    add((0.0, -.270, 2.520), (.042, .050, .110), (0.0, -1.0, 0.0), .022, .019)
    add((0.0, -.285, 2.435), (.052, .050, .045), (0.0, -1.0, .18), .045, .038)
    for sign in (-1.0, 1.0):
        add((sign * .048, -.272, 2.425), (.035, .040, .030),
            (sign * .35, -1.0, 0.0), .024, .020)
        add((sign * .030, -.290, 2.415), (.018, .020, .014),
            (0.0, 1.0, 0.0), .012, .011)
    # Philtrum groove, lips and the mouth line between them. The lips are volume
    # raised out of the face surface with a tight depth radius, so mouth width
    # and thickness survive any later smoothing of the head.
    add((0.0, -.286, 2.335), (.016, .028, .035), (0.0, 1.0, 0.0), .009, .008)
    add((0.0, -.285, 2.278), (.062, .034, .016), (0.0, -1.0, 0.0), .024, .027)
    add((0.0, -.282, 2.230), (.056, .034, .016), (0.0, -1.0, 0.0), .025, .029)
    add((0.0, -.288, 2.252), (.068, .032, .010), (0.0, 1.0, 0.0), .013, .012)
    # Cheekbones, jaw corners and chin.
    for sign in (-1.0, 1.0):
        add((sign * .215, -.215, 2.500), (.110, .090, .075),
            (sign * .55, -.85, 0.0), .012, .014)
        add((sign * .235, -.090, 2.280), (.100, .110, .070),
            (sign * .60, -.10, -.35), .012, .007)
    add((0.0, -.235, 2.100), (.095, .095, .075), (0.0, -1.0, -.25), .020, .014)
    # Ears: an outer bump, a raised rim and a hollowed concha.
    for sign in (-1.0, 1.0):
        add((sign * .352, .005, 2.500), (.048, .075, .100),
            (sign * 1.0, 0.0, 0.0), .032, .028)
        add((sign * .372, .008, 2.520), (.030, .055, .085),
            (sign * 1.0, 0.0, 0.0), .012, .010)
        add((sign * .368, -.005, 2.485), (.028, .038, .050),
            (-sign * 1.0, 0.0, 0.0), .015, .013)
    return tuple(fields)


def head_landmarks(gender: str = "male") -> dict:
    """Deterministic landmark snapshot for recipes, tests and diagnostics."""
    eye_x, eye_y, eye_z = EYE_CENTRE[str(gender).lower()
                                    if str(gender).lower() in EYE_CENTRE
                                    else "male"]
    return {
        "chin_z": CHIN_Z,
        "crown_z": CROWN_Z,
        "neck_cut_z": NECK_CUT_Z,
        "head_height": HEAD_HEIGHT,
        "eye_line_z": landmark_z("eye_line"),
        "nose_base_z": landmark_z("nose_base"),
        "mouth_line_z": landmark_z("mouth_line"),
        "ear_centre_z": landmark_z("ear_centre"),
        "hairline_z": landmark_z("hairline"),
        "left_eye_centre": [eye_x, eye_y, eye_z],
        "right_eye_centre": [-eye_x, eye_y, eye_z],
        "eye_radius": EYE_RADIUS.get(str(gender).lower(), EYE_RADIUS["male"]),
        "feature_count": len(feature_fields(gender)),
    }


def _ring_radius(theta: float, half_width: float, front: float, back: float) -> float:
    """Ellipse radius in the direction ``theta`` with a deeper skull than face."""
    direction_x = math.cos(theta)
    direction_y = math.sin(theta)
    blend = max(0.0, min(1.0, (1.0 - direction_y) * .5))
    depth = back + (front - back) * blend ** 1.5
    return 1.0 / math.sqrt(
        (direction_x / half_width) ** 2 + (direction_y / depth) ** 2
    )


def attach_head(body, gender: str = "male"):
    """Cut the neck and grow the head from that loop, inside the body mesh."""
    import bmesh
    from mathutils import Vector

    if str(gender).lower() not in {"male", "female"}:
        raise ValueError("gender must be 'male' or 'female'")

    bm = bmesh.new()
    try:
        bm.from_mesh(body.data)
        bm.verts.ensure_lookup_table()
        # Cut only the neck tube. The plane is below the shoulder surface, but
        # the smoothed shoulder blend reaches close to it, and anything the cut
        # opened there arrived at the head bridge as a second boundary loop. The
        # cut geometry is therefore restricted to faces that lie wholly inside
        # the neck cylinder, so the opening is exactly one loop.
        cut_geometry = [
            face for face in bm.faces
            if max(
                (vertex.co.x * vertex.co.x + vertex.co.y * vertex.co.y) ** .5
                for vertex in face.verts
            ) <= .26
        ]
        cut_vertices = {vertex for face in cut_geometry for vertex in face.verts}
        cut_edges = {edge for face in cut_geometry for edge in face.edges}
        bmesh.ops.bisect_plane(
            bm, geom=list(cut_vertices) + list(cut_edges) + cut_geometry,
            dist=1e-4,
            plane_co=(0.0, 0.0, NECK_CUT_Z), plane_no=(0.0, 0.0, 1.0),
            clear_outer=True, clear_inner=False,
        )
        boundary = [edge for edge in bm.edges if edge.is_boundary]
        if not boundary:
            raise RuntimeError("Neck cut left no boundary loop to grow from")
        # A plane crossing an almost parallel edge leaves two vertices 1e-5 apart.
        # That edge is degenerate in the rest pose and reads as a huge stretch
        # ratio once the neck moves, so the cut loop is welded first.
        bmesh.ops.remove_doubles(
            bm, verts=list({vertex for edge in boundary for vertex in edge.verts}),
            dist=1e-4,
        )
        boundary = [edge for edge in bm.edges if edge.is_boundary]
        # The skin surface is coarse around the neck. Subdivide the open loop so
        # the face has enough surface resolution for a nose, lips and lids, then
        # collect it again in angular order.
        cuts = max(1, int(math.ceil(float(HEAD_SEGMENT_TARGET) / len(boundary)))) - 1
        if cuts > 0:
            bmesh.ops.subdivide_edges(
                bm, edges=boundary, cuts=cuts, use_grid_fill=False,
            )
        neck_loop_edges = [edge for edge in bm.edges if edge.is_boundary]
        ring_zero = []
        for edge in neck_loop_edges:
            for vertex in edge.verts:
                if not any(vertex is existing for existing in ring_zero):
                    ring_zero.append(vertex)
        ring_zero.sort(key=lambda vertex: math.atan2(vertex.co.y, vertex.co.x))
        if len(ring_zero) < 24:
            raise RuntimeError(
                "Neck cut produced too few boundary vertices: %d" % len(ring_zero)
            )
        count = len(ring_zero)
        if len(neck_loop_edges) != count:
            raise RuntimeError("Neck opening is not one simple closed edge loop")
        angles = [math.atan2(vertex.co.y, vertex.co.x) for vertex in ring_zero]

        first_z, first_width, first_front, first_back, first_forward = HEAD_PROFILE[0]
        target_coords = []
        for theta in angles:
            radius = _ring_radius(theta, first_width, first_front, first_back)
            target_coords.append(Vector((
                radius * math.cos(theta),
                radius * math.sin(theta) + first_forward,
                first_z,
            )))

        def close_ring(lower_ring, ring, ring_label):
            # Both loops are in the same angular order, so pairing them by index
            # closes the band with exactly one quad per segment. Searching the
            # edges for pairs gave an unpredictable face count on the generated
            # surface, which stopped the character from being produced at all.
            faces = []
            for index in range(count):
                following = (index + 1) % count
                faces.append(bm.faces.new((
                    lower_ring[index], lower_ring[following],
                    ring[following], ring[index],
                )))
            if len(faces) != count:
                raise RuntimeError(
                    "Neck/head bridge %s created an unexpected face count" % ring_label
                )

        head_rings = []
        lower_ring = ring_zero
        for fraction in HEAD_BRIDGE_FRACTIONS:
            ring = [
                bm.verts.new(
                    tuple(ring_zero[index].co.copy().lerp(target_coords[index], fraction))
                )
                for index in range(count)
            ]
            close_ring(lower_ring, ring, "transition")
            lower_ring = ring
            head_rings.append(ring)

        for z, half_width, front, back, forward in HEAD_PROFILE[1:]:
            ring = []
            for theta in angles:
                radius = _ring_radius(theta, half_width, front, back)
                ring.append(bm.verts.new((
                    radius * math.cos(theta),
                    radius * math.sin(theta) + forward,
                    z,
                )))
            close_ring(lower_ring, ring, "profile")
            lower_ring = ring
            head_rings.append(ring)

        apex = bm.verts.new((0.0, 0.0, CROWN_Z))
        top = head_rings[-1]
        for index in range(count):
            following = (index + 1) % count
            bm.faces.new((top[index], top[following], apex))

        head_vertices = [vertex for ring in head_rings for vertex in ring]
        head_vertices.append(apex)
        fields = feature_fields(gender)
        for vertex in head_vertices:
            offset = Vector((0.0, 0.0, 0.0))
            for centre, radii, direction, amplitude in fields:
                dx = (vertex.co.x - centre[0]) / radii[0]
                dy = (vertex.co.y - centre[1]) / radii[1]
                dz = (vertex.co.z - centre[2]) / radii[2]
                falloff = dx * dx + dy * dy + dz * dz
                if falloff > 9.0:
                    continue
                offset += Vector(direction) * (amplitude * math.exp(-falloff))
            vertex.co += offset

        # Cutting and welding the neck, and mirroring the surface, can leave an
        # edge with no face on it near the shoulder. A wire edge is reported as
        # a non-manifold edge, so it is removed before the mesh is written.
        wire_edges = [edge for edge in bm.edges if not edge.link_faces]
        if wire_edges:
            bmesh.ops.delete(bm, geom=wire_edges, context="EDGES")
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.normal_update()
        bm.to_mesh(body.data)
        body.data.update()
    finally:
        bm.free()

    for polygon in body.data.polygons:
        polygon.use_smooth = True
    body["cartoon_studio_head_rule"] = "grown_from_neck_cut_loop"
    body["cartoon_studio_head_vertices"] = len(head_vertices)
    body["cartoon_studio_head_feature_count"] = len(fields)
    body["cartoon_studio_head_landmarks"] = repr(head_landmarks(gender))
    return head_vertices


def _material(name: str, colour, roughness: float = .5):
    import bpy

    material = bpy.data.materials.new(name)
    material.diffuse_color = (*colour, 1.0)
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    if shader:
        shader.inputs["Base Color"].default_value = (*colour, 1.0)
        shader.inputs["Roughness"].default_value = roughness
    return material


def build_eyes(gender: str = "male", armature=None):
    """Two eyeballs as one whitelisted object, rigid on the Head bone.

    The sclera is a flattened eyeball lens. The iris and the pupil are round
    discs in front of it, because painting them onto the sphere as material
    bands gave a blocky square: a cone that small covers only a handful of the
    sphere's polygons around the pole.
    """
    import bpy

    key = str(gender).lower() if str(gender).lower() in EYE_RADIUS else "male"
    radius = EYE_RADIUS[key]
    centre_x, centre_y, centre_z = EYE_CENTRE[key]
    sclera = _material("Eyes | ivory sclera", (.97, .95, .90), .28)
    iris = _material("Eyes | amber iris", (.30, .16, .05), .24)
    pupil = _material("Eyes | pupil", (.012, .008, .006), .18)
    bpy.ops.object.select_all(action="DESELECT")
    pieces = []
    # Front pole of the flattened eyeball: the discs sit just in front of it.
    front = centre_y - radius * EYE_FLATTEN
    for sign in (-1.0, 1.0):
        bpy.ops.mesh.primitive_uv_sphere_add(
            segments=96, ring_count=64, radius=radius,
            location=(sign * centre_x, centre_y, centre_z),
        )
        ball = bpy.context.object
        ball.name = "Eye | ball " + ("L" if sign < 0 else "R")
        # An eyeball is a lens, not a ball. Flattened front-to-back it sits in
        # the socket instead of bulging out of the face.
        ball.scale = (1.0, EYE_FLATTEN, 1.0)
        bpy.ops.object.transform_apply(
            location=False, rotation=False, scale=True,
        )
        ball.data.materials.append(sclera)
        for polygon in ball.data.polygons:
            polygon.use_smooth = True
        pieces.append(ball)
        for cone, offset, material in (
            (IRIS_CONE_DEGREES, .0015, iris),
            (PUPIL_CONE_DEGREES, .0035, pupil),
        ):
            bpy.ops.mesh.primitive_circle_add(
                vertices=48,
                radius=radius * math.sin(math.radians(cone)),
                location=(sign * centre_x, front - offset, centre_z),
                rotation=(math.pi / 2.0, 0.0, 0.0),
                fill_type="NGON",
            )
            disc = bpy.context.object
            disc.name = "Eye | disc " + ("L" if sign < 0 else "R")
            disc.data.materials.append(material)
            pieces.append(disc)

    bpy.ops.object.select_all(action="DESELECT")
    for piece in pieces:
        piece.select_set(True)
    bpy.context.view_layer.objects.active = pieces[0]
    bpy.ops.object.join()
    eyes = bpy.context.object
    eyes.name = "Eyes | whitelisted eyeballs"
    eyes["cartoon_studio_part_rule"] = "whitelisted_eyeballs_on_head"
    # Skinned rigidly to the Head bone so the eyes travel with the head in every
    # pose and export inside the same skeleton.
    group = eyes.vertex_groups.new(name="Head")
    group.add(list(range(len(eyes.data.vertices))), 1.0, "REPLACE")
    if armature is not None:
        for modifier in list(eyes.modifiers):
            eyes.modifiers.remove(modifier)
        modifier = eyes.modifiers.new("Foundry v3 | eye head binding", "ARMATURE")
        modifier.object = armature
        eyes.parent = armature
    return eyes
