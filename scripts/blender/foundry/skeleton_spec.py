"""Shared character skeleton and Skin-modifier graph specification.

This is deliberately pure Python: tests and non-Blender tooling can inspect it.
Coordinates are Z-up, with the character facing -Y. Positions and radii are
the single source used by both the generated skin graph and armature.
"""
from __future__ import annotations

GENERATOR_VERSION = "3.0.0"
RIG_PROFILE_ID = "cartoon-studio.humanoid.v2"

# Joint positions are authored once. Bone endpoints and skin graph nodes refer
# to these keys; no second coordinate table is maintained in the mesh builder.
JOINTS = {
    "HipsStart": (0.0, 0.0, 0.85),
    "Hips": (0.0, 0.0, 1.02),
    "Spine": (0.0, 0.0, 1.43),
    "Chest": (0.0, 0.0, 1.78),
    "Neck": (0.0, 0.0, 2.16),
    "HeadBase": (0.0, 0.0, 2.28),
    "HeadMid": (0.0, 0.0, 2.61),
    "Head": (0.0, 0.0, 2.96),
    "LeftShoulder": (-0.40, 0.0, 1.80),
    "LeftUpperArm": (-0.56, 0.0, 1.56),
    "LeftElbow": (-0.68, 0.0, 1.31),
    "LeftWrist": (-0.73, 0.0, 1.03),
    "LeftPalm": (-0.73, 0.0, 0.90),
    # The hand hangs at the side with its palm facing the thigh, so the knuckle
    # row runs front-to-back and the digits hang down. A row across the body put
    # the four digits on the palm's outer rim, where they read as the teeth of a
    # comb, and left the thumb standing beside the forearm like a second bone.
    "LeftKnuckle1": (-0.715, -0.084, 0.836),
    "LeftKnuckle2": (-0.715, -0.028, 0.840),
    "LeftKnuckle3": (-0.715, 0.028, 0.840),
    "LeftKnuckle4": (-0.715, 0.084, 0.836),
    "LeftThumbBase": (-0.688, -0.090, 0.888),
    "RightShoulder": (0.40, 0.0, 1.80),
    "RightUpperArm": (0.56, 0.0, 1.56),
    "RightElbow": (0.68, 0.0, 1.31),
    "RightWrist": (0.73, 0.0, 1.03),
    "RightPalm": (0.73, 0.0, 0.90),
    "RightKnuckle1": (0.715, -0.084, 0.836),
    "RightKnuckle2": (0.715, -0.028, 0.840),
    "RightKnuckle3": (0.715, 0.028, 0.840),
    "RightKnuckle4": (0.715, 0.084, 0.836),
    "RightThumbBase": (0.688, -0.090, 0.888),
    "LeftHip": (-0.19, 0.0, 0.95),
    "LeftKnee": (-0.19, 0.0, 0.50),
    "LeftAnkle": (-0.19, 0.0, 0.10),
    "LeftHeel": (-0.19, 0.075, 0.075),
    "LeftFootBall": (-0.19, -0.20, 0.065),
    "LeftToe": (-0.19, -0.38, 0.055),
    "RightHip": (0.19, 0.0, 0.95),
    "RightKnee": (0.19, 0.0, 0.50),
    "RightAnkle": (0.19, 0.0, 0.10),
    "RightHeel": (0.19, 0.075, 0.075),
    "RightFootBall": (0.19, -0.20, 0.065),
    "RightToe": (0.19, -0.38, 0.055),
    "LeftUpperArmTwistHead": (-0.48, 0.0, 1.66),
    "LeftUpperArmTwistTail": (-0.61, 0.0, 1.42),
    "LeftLowerArmTwistHead": (-0.69, 0.0, 1.25),
    "LeftLowerArmTwistTail": (-0.715, 0.0, 1.10),
    "LeftUpperLegTwistHead": (-0.19, 0.0, 0.82),
    "LeftUpperLegTwistTail": (-0.19, 0.0, 0.62),
    "RightUpperArmTwistHead": (0.48, 0.0, 1.66),
    "RightUpperArmTwistTail": (0.61, 0.0, 1.42),
    "RightLowerArmTwistHead": (0.69, 0.0, 1.25),
    "RightLowerArmTwistTail": (0.715, 0.0, 1.10),
    "RightUpperLegTwistHead": (0.19, 0.0, 0.82),
    "RightUpperLegTwistTail": (0.19, 0.0, 0.62),
    "LeftEyeJoint": (-0.14, -0.285, 2.64),
    "RightEyeJoint": (0.14, -0.285, 2.64),
    "JawJoint": (0.0, -0.12, 2.42),
}

def _finger_joints(side: str, sign: float) -> None:
    knuckles = [f"{side}Knuckle{i}" for i in range(1, 5)]
    # The knuckle row already runs front-to-back, so every digit owns its lane
    # and no extra sideways spread is needed. The digits hang down (-Z) and curl
    # slightly forward (-Y), which is a relaxed hand at the side.
    lengths = (0.145, 0.165, 0.155, 0.125)
    for index, (knuckle, length) in enumerate(zip(knuckles, lengths), start=1):
        x, y, z = JOINTS[knuckle]
        JOINTS[f"{side}Finger{index}Intermediate"] = (
            x, y - 0.004, z - length * 0.50
        )
        JOINTS[f"{side}Finger{index}Distal"] = (
            x, y - 0.010, z - length * 0.95
        )
        JOINTS[f"{side}Finger{index}Tip"] = (
            x, y - 0.014, z - length * 1.05
        )
    x, y, z = JOINTS[f"{side}ThumbBase"]
    # The thumb leaves the front-inner corner of the palm and points forward,
    # inward and down. Its chain stays in the palm plane so it cannot stand
    # beside the forearm.
    JOINTS[f"{side}ThumbIntermediate"] = (
        x - sign * 0.020, y - 0.028, z - 0.048
    )
    JOINTS[f"{side}ThumbDistal"] = (
        x - sign * 0.034, y - 0.048, z - 0.082
    )
    JOINTS[f"{side}ThumbTip"] = (
        x - sign * 0.040, y - 0.058, z - 0.100
    )

_finger_joints("Left", -1.0)
_finger_joints("Right", 1.0)

# Bone rows: (bone name, head joint, tail joint, parent bone, deform).
BONES = [
    ("Hips", "HipsStart", "Hips", None, True),
    ("Spine", "Hips", "Spine", "Hips", True),
    ("Chest", "Spine", "Chest", "Spine", True),
    ("Neck", "Chest", "Neck", "Chest", True),
    ("Head", "Neck", "Head", "Neck", True),
    ("LeftShoulder", "Chest", "LeftShoulder", "Chest", True),
    ("LeftUpperArm", "LeftShoulder", "LeftElbow", "LeftShoulder", True),
    ("LeftLowerArm", "LeftElbow", "LeftWrist", "LeftUpperArm", True),
    ("LeftHand", "LeftWrist", "LeftPalm", "LeftLowerArm", True),
    ("RightShoulder", "Chest", "RightShoulder", "Chest", True),
    ("RightUpperArm", "RightShoulder", "RightElbow", "RightShoulder", True),
    ("RightLowerArm", "RightElbow", "RightWrist", "RightUpperArm", True),
    ("RightHand", "RightWrist", "RightPalm", "RightLowerArm", True),
    ("LeftUpperLeg", "LeftHip", "LeftKnee", "Hips", True),
    ("LeftLowerLeg", "LeftKnee", "LeftAnkle", "LeftUpperLeg", True),
    ("LeftFoot", "LeftAnkle", "LeftToe", "LeftLowerLeg", True),
    ("RightUpperLeg", "RightHip", "RightKnee", "Hips", True),
    ("RightLowerLeg", "RightKnee", "RightAnkle", "RightUpperLeg", True),
    ("RightFoot", "RightAnkle", "RightToe", "RightLowerLeg", True),
    ("LeftToes", "LeftFootBall", "LeftToe", "LeftFoot", True),
    ("RightToes", "RightFootBall", "RightToe", "RightFoot", True),
    ("LeftEye", "LeftEyeJoint", "LeftEyeJoint", "Head", False),
    ("RightEye", "RightEyeJoint", "RightEyeJoint", "Head", False),
    ("Jaw", "JawJoint", "Neck", "Head", False),
]
for side in ("Left", "Right"):
    for finger in range(1, 5):
        previous = "LeftHand" if side == "Left" else "RightHand"
        chain = (
            f"{side}Finger{finger}Intermediate",
            f"{side}Finger{finger}Distal",
            f"{side}Finger{finger}Tip",
        )
        start = f"{side}Knuckle{finger}"
        for segment, endpoint in enumerate(chain):
            digit_name = ("Index", "Middle", "Ring", "Little")[finger - 1]
            segment_name = ("Proximal", "Intermediate", "Distal")[segment]
            name = f"{side}{digit_name}{segment_name}"
            BONES.append((name, start, endpoint, previous, True))
            previous, start = name, endpoint
    previous = f"{side}Hand"
    start = f"{side}ThumbBase"
    thumb_chain = (
        f"{side}ThumbIntermediate",
        f"{side}ThumbDistal",
        f"{side}ThumbTip",
    )
    for segment, endpoint in enumerate(thumb_chain):
        segment_name = ("Proximal", "Intermediate", "Distal")[segment]
        name = f"{side}Thumb{segment_name}"
        BONES.append((name, start, endpoint, previous, True))
        previous, start = name, endpoint
    BONES.extend([
        (
            f"{side}UpperArmTwist", f"{side}UpperArmTwistHead",
            f"{side}UpperArmTwistTail", f"{side}UpperArm", True,
        ),
        (
            f"{side}LowerArmTwist", f"{side}LowerArmTwistHead",
            f"{side}LowerArmTwistTail", f"{side}LowerArm", True,
        ),
        (
            f"{side}UpperLegTwist", f"{side}UpperLegTwistHead",
            f"{side}UpperLegTwistTail", f"{side}UpperLeg", True,
        ),
    ])

# Tree graph for the Blender Skin modifier. The same joint coordinates drive
# the armature; intermediate graph vertices only exist where topology needs them.
SKIN_EDGES = [
    ("HipsStart", "Hips"), ("Hips", "Spine"), ("Spine", "Chest"),
    ("Chest", "Neck"), ("Neck", "HeadBase"), ("HeadBase", "HeadMid"), ("HeadMid", "Head"),
]
for side in ("Left", "Right"):
    SKIN_EDGES.extend([
        ("Chest", f"{side}Shoulder"), (f"{side}Shoulder", f"{side}UpperArm"),
        (f"{side}UpperArm", f"{side}Elbow"), (f"{side}Elbow", f"{side}Wrist"),
        (f"{side}Wrist", f"{side}Palm"),
        (f"{side}Palm", f"{side}Knuckle1"), (f"{side}Knuckle1", f"{side}Knuckle2"),
        (f"{side}Knuckle2", f"{side}Knuckle3"), (f"{side}Knuckle3", f"{side}Knuckle4"),
        (f"{side}Palm", f"{side}ThumbBase"),
        (f"{side}Hip", f"{side}Knee"), (f"{side}Knee", f"{side}Ankle"),
        (f"{side}Ankle", f"{side}Heel"), (f"{side}Heel", f"{side}FootBall"),
        (f"{side}FootBall", f"{side}Toe"),
    ])
    for finger in range(1, 5):
        SKIN_EDGES.extend([
            (f"{side}Knuckle{finger}", f"{side}Finger{finger}Intermediate"),
            (f"{side}Finger{finger}Intermediate", f"{side}Finger{finger}Distal"),
            (f"{side}Finger{finger}Distal", f"{side}Finger{finger}Tip"),
        ])
    SKIN_EDGES.extend([
        (f"{side}ThumbBase", f"{side}ThumbIntermediate"),
        (f"{side}ThumbIntermediate", f"{side}ThumbDistal"),
        (f"{side}ThumbDistal", f"{side}ThumbTip"),
    ])
    # Hip branches attach to the pelvis, not to the upper torso.
    SKIN_EDGES.append(("Hips", f"{side}Hip"))

def _radius_pair(rx: float, ry: float, female_scale: float = 1.0):
    return {"male": (rx, ry), "female": (rx * female_scale, ry * female_scale)}

RADII = {
    "HipsStart": _radius_pair(.28, .20),
    "Hips": {"male": (.32, .235), "female": (.35, .245)},
    "Spine": {"male": (.27, .19), "female": (.235, .17)},
    "Chest": {"male": (.46, .27), "female": (.41, .25)},
    "Neck": {"male": (.13,.12), "female": (.105,.10)},
    "HeadBase": {"male": (.19,.20), "female": (.185,.195)},
    "HeadMid": {"male": (.36,.34), "female": (.35,.33)},
    "Head": {"male": (.20,.19), "female": (.195,.185)},
}
for side in ("Left", "Right"):
    RADII.update({
        f"{side}Shoulder": {"male": (.175,.17), "female": (.15,.15)},
        f"{side}UpperArm": {"male": (.105,.10), "female": (.093,.088)},
        f"{side}Elbow": {"male": (.083,.078), "female": (.074,.07)},
        f"{side}Wrist": {"male": (.055,.052), "female": (.048,.046)},
        # The palm is wide front-to-back and thin across the body, not the
        # other way round: with the width across X the hand read as a paddle
        # standing edge-on to the thigh.
        f"{side}Palm": {"male": (.075,.115), "female": (.065,.10)},
        f"{side}Knuckle1": {"male": (.026,.025), "female": (.023,.022)},
        f"{side}Knuckle2": {"male": (.026,.025), "female": (.023,.022)},
        f"{side}Knuckle3": {"male": (.026,.025), "female": (.023,.022)},
        f"{side}Knuckle4": {"male": (.026,.025), "female": (.023,.022)},
        f"{side}ThumbBase": {"male": (.05,.045), "female": (.043,.04)},
        f"{side}Hip": {"male": (.20,.19), "female": (.22,.20)},
        f"{side}Knee": {"male": (.125,.118), "female": (.12,.112)},
        f"{side}Ankle": {"male": (.072,.068), "female": (.065,.062)},
        f"{side}Heel": {"male": (.098,.115), "female": (.088,.105)},
        f"{side}FootBall": {"male": (.098,.19), "female": (.088,.17)},
        f"{side}Toe": {"male": (.068,.14), "female": (.062,.128)},
    })
    for finger in range(1, 5):
        RADII[f"{side}Finger{finger}Intermediate"] = {"male": (.024,.024), "female": (.021,.021)}
        RADII[f"{side}Finger{finger}Distal"] = {"male": (.019,.019), "female": (.017,.017)}
        RADII[f"{side}Finger{finger}Tip"] = {"male": (.014,.014), "female": (.013,.013)}
    for key, pair in (
        ("ThumbIntermediate", (.034,.032)), ("ThumbDistal", (.026,.025)), ("ThumbTip", (.018,.018))
    ):
        RADII[f"{side}{key}"] = {"male": pair, "female": (pair[0]*.92,pair[1]*.92)}

SKIN_NODES = tuple(RADII.keys())

def skeleton_payload(gender: str = "male") -> dict:
    """Return a deterministic, JSON-compatible snapshot for recipes/tests."""
    if gender not in {"male", "female"}:
        raise ValueError("gender must be 'male' or 'female'")
    return {
        "profile": RIG_PROFILE_ID,
        "gender": gender,
        "joints": {name: list(position) for name, position in sorted(JOINTS.items())},
        "radii": {name: list(RADII[name][gender]) for name in sorted(RADII)},
        "bones": [list(row) for row in BONES],
        "skin_edges": [list(edge) for edge in SKIN_EDGES],
    }

def validate_spec() -> None:
    for name in SKIN_NODES:
        if name not in JOINTS or name not in RADII:
            raise ValueError(f"Skin node {name} has no joint coordinate or radius")
        for gender in ("male", "female"):
            if min(RADII[name][gender]) <= 0:
                raise ValueError(f"Skin node {name} has a non-positive radius")
    known = set(JOINTS)
    for left, right in SKIN_EDGES:
        if left not in known or right not in known or left == right:
            raise ValueError(f"Invalid skin edge: {left} -> {right}")
    for name, head, tail, parent, _deform in BONES:
        if head not in known or tail not in known:
            raise ValueError(f"Bone {name} references an unknown joint")
        if parent is not None and parent not in {row[0] for row in BONES}:
            raise ValueError(f"Bone {name} has an unknown parent {parent}")
    # Graph must be a single tree: connected and acyclic.
    adjacency = {name: set() for name in SKIN_NODES}
    for left, right in SKIN_EDGES:
        adjacency[left].add(right)
        adjacency[right].add(left)
    seen, stack = set(), [SKIN_NODES[0]]
    while stack:
        node = stack.pop()
        if node in seen:
            continue
        seen.add(node)
        stack.extend(adjacency[node] - seen)
    if seen != set(SKIN_NODES):
        missing = sorted(set(SKIN_NODES) - seen)
        raise ValueError("Skin graph is disconnected: " + ", ".join(missing))
    if len(SKIN_EDGES) != len(SKIN_NODES) - 1:
        raise ValueError("Skin graph must be a tree (one edge fewer than nodes)")

validate_spec()


# The body skin stops at the top-of-neck opening. The detailed head is grown
# from this opening by head_builder.attach_head(), not from placeholder Skin
# nodes; keeping the placeholder edges here would widen the neck cut into the
# shoulder/chest cross-section.
_HEAD_PLACEHOLDER_NODES = {"HeadBase", "HeadMid", "Head"}
BODY_SKIN_NODES = tuple(name for name in SKIN_NODES if name not in _HEAD_PLACEHOLDER_NODES)
BODY_SKIN_EDGES = [
    edge for edge in SKIN_EDGES
    if edge[0] not in _HEAD_PLACEHOLDER_NODES
    and edge[1] not in _HEAD_PLACEHOLDER_NODES
]
