from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BLENDER_SCRIPTS = ROOT / "scripts" / "blender"
if str(BLENDER_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(BLENDER_SCRIPTS))

from foundry import skeleton_spec  # noqa: E402
from foundry.weights import radial_falloff, smooth_weight_maps, soft_window  # noqa: E402


def test_foundry_skeleton_spec_is_deterministic_for_both_templates() -> None:
    for gender in ("male", "female"):
        first = skeleton_spec.skeleton_payload(gender)
        second = skeleton_spec.skeleton_payload(gender)
        assert first == second
        assert first["profile"] == "cartoon-studio.humanoid.v2"
        assert len(first["bones"]) >= 45
        assert len(first["skin_edges"]) == len(skeleton_spec.SKIN_NODES) - 1


def test_foundry_preserves_legacy_humanoid_bone_names() -> None:
    names = {row[0] for row in skeleton_spec.BONES}
    required = {
        "Hips", "Spine", "Chest", "Neck", "Head",
        "LeftShoulder", "RightShoulder",
        "LeftUpperArm", "RightUpperArm", "LeftLowerArm", "RightLowerArm",
        "LeftHand", "RightHand", "LeftUpperLeg", "RightUpperLeg",
        "LeftLowerLeg", "RightLowerLeg", "LeftFoot", "RightFoot",
    }
    assert required <= names


def test_foundry_skin_graph_is_connected_and_acyclic() -> None:
    nodes = set(skeleton_spec.SKIN_NODES)
    adjacency = {node: set() for node in nodes}
    for left, right in skeleton_spec.SKIN_EDGES:
        adjacency[left].add(right)
        adjacency[right].add(left)
    visited, stack = set(), [next(iter(nodes))]
    while stack:
        current = stack.pop()
        if current in visited:
            continue
        visited.add(current)
        stack.extend(adjacency[current] - visited)
    assert visited == nodes
    assert len(skeleton_spec.SKIN_EDGES) == len(nodes) - 1


def test_foundry_has_gender_specific_skin_proportions() -> None:
    male = skeleton_spec.skeleton_payload("male")
    female = skeleton_spec.skeleton_payload("female")
    assert male["radii"]["Neck"] != female["radii"]["Neck"]
    assert male["radii"]["Chest"] != female["radii"]["Chest"]


def test_foundry_weight_pipeline_prefers_bone_heat_and_has_deterministic_fallback() -> None:
    source = (BLENDER_SCRIPTS / "foundry" / "body_builder.py").read_text(encoding="utf-8")
    assert 'bpy.ops.object.parent_set(type="ARMATURE_AUTO")' in source
    assert 'weight_source = "segment_distance_fallback"' in source
    assert "[:4]" in source
    assert "for _pass in range(2)" in source
    assert ".82 * own.get(name, 0.0) + .18 * averaged.get(name, 0.0)" in source


def test_foundry_face_control_bones_do_not_receive_body_skin_weights() -> None:
    deform = {row[0]: row[4] for row in skeleton_spec.BONES}
    assert deform["LeftEye"] is False
    assert deform["RightEye"] is False
    assert deform["Jaw"] is False


def test_foundry_diagnostics_include_full_body_pose_battery_and_weight_metrics() -> None:
    source = (BLENDER_SCRIPTS / "foundry" / "diagnostics.py").read_text(encoding="utf-8")
    for required in (
        "def run_pose_battery(", "left_arm_raise_150", "left_elbow_flex_120",
        "left_knee_flex_120", "finger_isolation_violations", "max_weight_sum_error",
    ):
        assert required in source


def test_foundry_build_exports_pose_battery_in_manifest_details() -> None:
    source = (BLENDER_SCRIPTS / "foundry" / "__init__.py").read_text(encoding="utf-8")
    assert "pose_report = run_pose_battery(body, armature)" in source
    assert '"pose_battery": pose_report' in source


def test_blender_factory_emits_male_female_review_turnarounds_and_pose_report() -> None:
    factory = (BLENDER_SCRIPTS / "asset_factory.py").read_text(encoding="utf-8")
    verifier = (ROOT / "scripts" / "verify_blender_assets.py").read_text(encoding="utf-8")
    for view in (
        "turnaround-front", "turnaround-side", "turnaround-back",
        "turnaround-three-quarter", "hands-closeup", "feet-closeup",
    ):
        assert view in factory
    assert '"pose-battery.json"' in factory
    assert "shutil.copytree(" in verifier
    assert "early_review" in verifier
    assert "pose battery missing or failed" in verifier


def test_foundry_verifier_enforces_weight_normalization_and_finger_isolation() -> None:
    source = (ROOT / "scripts" / "verify_blender_assets.py").read_text(encoding="utf-8")
    assert "vertices_over_four_influences" in source
    assert "vertices_with_non_normalized_weights" in source
    assert "finger_isolation_violations" in source
    assert "max_weight_sum_error" in source


def test_foundry_body_weights_are_mirrored_before_vertex_group_assignment() -> None:
    source = (BLENDER_SCRIPTS / "foundry" / "body_builder.py").read_text(encoding="utf-8")
    assert "mirror_tree = KDTree" in source
    assert "mirrored_pairs += 1" in source
    assert 'body["cartoon_studio_mirrored_weight_pairs"]' in source


def test_foundry_weight_diagnostics_measure_bilateral_symmetry() -> None:
    source = (BLENDER_SCRIPTS / "foundry" / "diagnostics.py").read_text(encoding="utf-8")
    assert "mirror_weight_max_error" in source
    assert "vertices_without_mirror" in source


def test_foundry_fallback_uses_smoothstep_and_finger_weights_are_isolated() -> None:
    source = (BLENDER_SCRIPTS / "foundry" / "body_builder.py").read_text(encoding="utf-8")
    assert "falloff * falloff * (3.0 - 2.0 * falloff)" in source
    assert "finger_segments = []" in source
    assert "side + \"Hand\"" in source
    assert "side + \"LowerArm\"" in source


def test_blender_review_pack_renders_pose_cases_and_contact_sheet() -> None:
    factory = (BLENDER_SCRIPTS / "asset_factory.py").read_text(encoding="utf-8")
    assert "from foundry.diagnostics import _pose_cases" in factory
    assert "for case in _pose_cases():" in factory
    assert "review/poses/" in factory
    assert "contact-sheet.png" in factory
    assert "image.pixels.foreach_get(tile_pixels)" in factory


def test_foundry_rig_integrity_measures_shared_joint_endpoints_hierarchy_and_symmetry() -> None:
    diagnostics = (BLENDER_SCRIPTS / "foundry" / "diagnostics.py").read_text(encoding="utf-8")
    foundry = (BLENDER_SCRIPTS / "foundry" / "__init__.py").read_text(encoding="utf-8")
    verifier = (ROOT / "scripts" / "verify_blender_assets.py").read_text(encoding="utf-8")
    assert "def rig_integrity(" in diagnostics
    assert "joint_endpoint_max_error" in diagnostics
    assert "rig_symmetry_max_error" in diagnostics
    assert "rig_report = rig_integrity(armature)" in foundry
    assert "passed_rig_structure" in verifier


def test_foundry_weight_diagnostics_compare_mirrored_vertex_group_weights() -> None:
    source = (BLENDER_SCRIPTS / "foundry" / "diagnostics.py").read_text(encoding="utf-8")
    assert "mirror_tree.find(" in source
    assert "mirror_unmatched += 1" in source
    assert "mirror_max_error = max(mirror_max_error, error)" in source


def test_foundry_verifier_runs_generation_and_both_godot_imports_before_v3_gates() -> None:
    source = (ROOT / "scripts" / "verify_blender_assets.py").read_text(encoding="utf-8")
    assert source.index("result = worker.generate(") < source.index(
        "godot_inspection = godot.inspect_glb("
    )
    assert source.index("godot_inspection = godot.inspect_glb(") < source.index(
        "foundry_v3_report = None"
    )
    assert "female_inspection = godot.inspect_glb(" in source
    assert "def verify_foundry_v3(" in source
    assert "female_foundry_v3_report = verify_foundry_v3(" in source


def test_foundry_verifier_checks_female_godot_import_before_female_rig_access() -> None:
    source = (ROOT / "scripts" / "verify_blender_assets.py").read_text(encoding="utf-8")
    assert source.index("female_inspection = godot.inspect_glb(") < source.index(
        'if not female_inspection.get("ok")'
    ) < source.index("female_bones = {")


def test_foundry_left_right_finger_joint_tables_are_mirrored() -> None:
    for index in range(1, 5):
        left = skeleton_spec.JOINTS[f"LeftKnuckle{index}"]
        right = skeleton_spec.JOINTS[f"RightKnuckle{index}"]
        assert right == (-left[0], left[1], left[2])
    for side_key in skeleton_spec.JOINTS:
        if not side_key.startswith("Left"):
            continue
        counterpart = "Right" + side_key[4:]
        if counterpart in skeleton_spec.JOINTS:
            left = skeleton_spec.JOINTS[side_key]
            right = skeleton_spec.JOINTS[counterpart]
            assert right == (-left[0], left[1], left[2]), side_key


def test_foundry_pose_battery_measures_elbow_wrist_and_knee_cross_sections() -> None:
    source = (BLENDER_SCRIPTS / "foundry" / "diagnostics.py").read_text(encoding="utf-8")
    assert "def _joint_cross_section_radius(" in source
    assert '"LeftLowerArm", "RightLowerArm", "LeftHand", "RightHand"' in source
    assert '"LeftLowerLeg", "RightLowerLeg"' in source
    assert '"passed_cross_section_retention"' in source
    assert ">= .70" in source


def test_foundry_pose_battery_enforces_cross_section_retention_floor() -> None:
    source = (BLENDER_SCRIPTS / "foundry" / "diagnostics.py").read_text(encoding="utf-8")
    assert "rest_joint_cross_section_radii" in source
    assert "passed_cross_section_retention" in source
    assert ">= .70" in source


def test_foundry_pose_battery_fails_if_any_joint_cross_section_is_unmeasured() -> None:
    source = (BLENDER_SCRIPTS / "foundry" / "diagnostics.py").read_text(encoding="utf-8")
    assert "value is not None and value >= .70" in source
    assert "for value in cross_section_ratios.values()" in source


def test_foundry_pose_battery_includes_rest_a_pose_t_pose_and_full_wrist_ankle_ranges() -> None:
    source = (BLENDER_SCRIPTS / "foundry" / "diagnostics.py").read_text(encoding="utf-8")
    for case in (
        'add("rest_a_pose")', '"t_pose"', 'right_wrist_extend_60',
        'left_ankle_extend_40', 'right_ankle_extend_40',
    ):
        assert case in source



def test_foundry_weights_distribute_twist_bones_and_enforce_finger_chains() -> None:
    body_builder = (
        BLENDER_SCRIPTS / "foundry" / "body_builder.py"
    ).read_text(encoding="utf-8")
    diagnostics = (
        BLENDER_SCRIPTS / "foundry" / "diagnostics.py"
    ).read_text(encoding="utf-8")
    verifier = (
        ROOT / "scripts" / "verify_blender_assets.py"
    ).read_text(encoding="utf-8")
    assert '("UpperArm", "UpperArmTwist")' in body_builder
    assert '("LowerArm", "LowerArmTwist")' in body_builder
    assert '("UpperLeg", "UpperLegTwist")' in body_builder
    assert "ramp = ramp * ramp * (3.0 - 2.0 * ramp)" in body_builder
    assert "if name not in digit_bones" in body_builder
    assert "passed_limb_centerline_alignment" in diagnostics
    assert "passed_joint_pivot_containment" in diagnostics
    assert "mesh centre-line to bone distance exceeds 0.02" in verifier



def test_browser_acceptance_preserves_canonical_rig_with_extended_bone_count() -> None:
    source = (
        ROOT / "scripts" / "character_studio_visual_acceptance.mjs"
    ).read_text(encoding="utf-8")
    assert "requiredHumanoidBones" in source
    assert "!hasCanonicalRig(femaleBones)" in source
    assert "femaleBones.length!==19" not in source
    assert "maleBones.length!==19" not in source



def test_foundry_mirror_weights_are_not_retruncated_after_pair_averaging() -> None:
    body_builder = (
        BLENDER_SCRIPTS / "foundry" / "body_builder.py"
    ).read_text(encoding="utf-8")
    diagnostics = (
        BLENDER_SCRIPTS / "foundry" / "diagnostics.py"
    ).read_text(encoding="utf-8")
    verifier = (
        ROOT / "scripts" / "verify_blender_assets.py"
    ).read_text(encoding="utf-8")
    assert "Paired vertices were already averaged" in body_builder
    assert '"mirror_vertex_coverage_ratio"' in diagnostics
    assert '"vertices_without_mirror",' not in verifier
    assert 'integrity.get("mirror_weight_max_error", 1.0) > .02' in verifier



def test_foundry_mirror_diagnostics_require_mutual_nearest_vertex_pairs() -> None:
    body_builder = (
        BLENDER_SCRIPTS / "foundry" / "body_builder.py"
    ).read_text(encoding="utf-8")
    diagnostics = (
        BLENDER_SCRIPTS / "foundry" / "diagnostics.py"
    ).read_text(encoding="utf-8")
    assert "reverse_index != vertex.index" in body_builder
    assert "reverse_index != vertex.index" in diagnostics
    assert '"mirror_pair_match_policy"' in diagnostics
    assert "mutual_nearest_within_0.02" in diagnostics



def test_pose_battery_uses_world_axis_quaternions_and_local_limb_samples() -> None:
    diagnostics = (
        BLENDER_SCRIPTS / "foundry" / "diagnostics.py"
    ).read_text(encoding="utf-8")
    assert 'pose_bone.rotation_mode = "QUATERNION"' in diagnostics
    assert "armature.data.bones[bone_name].matrix_local" in diagnostics
    assert "radial < expected_radius * .25" in diagnostics
    assert "radial > radial_limit" in diagnostics
    assert '2.0 if bone_name.endswith("UpperLeg") else 1.55' in diagnostics
    assert '.08 if bone_name.endswith("UpperLeg")' in diagnostics
    assert ".08 if bone_name.endswith(\"UpperLeg\")" in diagnostics
    assert "for fraction in (.80, .85, .90)" in diagnostics
    assert "expected_radius = max(spec.RADII[head_key][gender])" in diagnostics
    assert "radius_limit = expected_radius * (" in diagnostics



def test_review_pack_uses_the_same_world_axis_pose_applier_as_numeric_battery() -> None:
    diagnostics = (
        BLENDER_SCRIPTS / "foundry" / "diagnostics.py"
    ).read_text(encoding="utf-8")
    factory = (
        BLENDER_SCRIPTS / "asset_factory.py"
    ).read_text(encoding="utf-8")
    assert "def apply_pose_case(armature, case)" in diagnostics
    assert "apply_pose_case(armature, case)" in diagnostics
    assert "apply_pose_case(rig_object, case)" in factory
    assert "rotation_euler = tuple(math.radians(value) for value in degrees)" not in factory



def test_pose_battery_reports_worst_edge_and_bone_weight_coverage() -> None:
    diagnostics = (
        BLENDER_SCRIPTS / "foundry" / "diagnostics.py"
    ).read_text(encoding="utf-8")
    verifier = (
        ROOT / "scripts" / "verify_blender_assets.py"
    ).read_text(encoding="utf-8")
    assert '"worst_edge": worst_edge' in diagnostics
    assert '"bone_weight_coverage"' in diagnostics
    assert "early_review" in verifier
    assert "early_female_review" in verifier



def test_foundry_twist_share_leg_side_and_finger_palm_blending() -> None:
    body_builder = (
        BLENDER_SCRIPTS / "foundry" / "body_builder.py"
    ).read_text(encoding="utf-8")
    diagnostics = (
        BLENDER_SCRIPTS / "foundry" / "diagnostics.py"
    ).read_text(encoding="utf-8")
    skeleton = (
        BLENDER_SCRIPTS / "foundry" / "skeleton_spec.py"
    ).read_text(encoding="utf-8")
    verifier = (
        ROOT / "scripts" / "verify_blender_assets.py"
    ).read_text(encoding="utf-8")
    assert "twist_share = .35 * ramp" in body_builder
    assert "target_hand_share = (0.55, 0.12, 0.18)[segment_index]" in body_builder
    assert "right_leg_groups" in body_builder and "left_leg_groups" in body_builder
    assert "lengths = (0.145, 0.165, 0.155, 0.125)" in skeleton
    assert "cross_side_leg_violations" in diagnostics
    assert "twist_weight_share_violations" in diagnostics
    assert '"cross_side_leg_violations"' in verifier
    assert '"twist_weight_share_violations"' in verifier





def test_foundry_surface_is_symmetrized_before_weight_generation() -> None:
    body = (BLENDER_SCRIPTS / "foundry" / "body_builder.py").read_text(encoding="utf-8")
    assert "def _symmetrize_surface(body" in body
    assert "_symmetrize_surface(body)" in body
    assert "bmesh.ops.symmetrize(" in body
    assert 'direction="-X"' in body
    assert "cartoon_studio_geometry_mirror_pairs" in body


def test_foundry_head_weight_mask_uses_grown_head_profile() -> None:
    body = (BLENDER_SCRIPTS / "foundry" / "body_builder.py").read_text(encoding="utf-8")
    assert "from .head_builder import HEAD_PROFILE" in body
    assert "def head_half_width(z)" in body
    assert "head_lateral_factor" in body
    assert "head_vertical_factor" in body





def test_joint_pivot_measurement_samples_just_inside_the_joint() -> None:
    diagnostics = (BLENDER_SCRIPTS / "foundry" / "diagnostics.py").read_text(encoding="utf-8")
    assert "pose_bone.matrix.translation" in diagnostics
    assert "bone_length * .08" in diagnostics
    assert "coordinate - sample_center" in diagnostics





def test_foundry_foot_weights_are_reassigned_to_foot_and_toes() -> None:
    body = (BLENDER_SCRIPTS / "foundry" / "body_builder.py").read_text(encoding="utf-8")
    assert "foot_factor = (" in body
    assert "radial_falloff(point.z, .06, .24)" in body
    assert "toe_share = _smoothstep" in body
    assert "values[foot_name]" in body
    assert "values[toe_name]" in body


def test_foundry_joint_masks_use_continuous_falloff() -> None:
    body = (BLENDER_SCRIPTS / "foundry" / "body_builder.py").read_text(encoding="utf-8")
    assert "soft_window(shoulder_t, -.80, .25, .40)" in body
    assert "radial_falloff(shoulder_distance, .10, .60)" in body
    assert "soft_window(elbow_t, -.12, .75, .25)" in body
    assert "soft_window(hip_t, -.18, .32, .12)" in body
    assert "soft_window(knee_t, -.15, .20, .22)" in body
    assert "head_vertical_factor = _smoothstep((point.z - 1.98) / .10)" in body
    assert "midline_factor = _smoothstep(abs(vertex.co.x) / .04)" in body
    assert "x_limit" not in body and "z_min=" not in body and "z_max=" not in body
    assert body.index(
        "# Midline fade only affects upper-thigh groups"
    ) < body.index("mirrored_pairs = 0")
    assert body.index("Reassert semantic ownership after mirroring") > body.index(
        "mirrored_pairs += 1"
    )
    assert "pelvis_midline = (" in body


def test_foundry_joint_transitions_are_smoothed_on_the_mesh_graph() -> None:
    body = (BLENDER_SCRIPTS / "foundry" / "body_builder.py").read_text(encoding="utf-8")
    assert "def smooth_weight_transition(" in body
    assert '"Head"' in body
    assert 'spec.JOINTS[side + "Elbow"]' in body
    assert 'spec.JOINTS[side + "Wrist"]' in body
    assert 'spec.JOINTS[side + "Hip"]' in body
    assert 'spec.JOINTS[side + "Knee"]' in body
    assert 'spec.JOINTS[side + "Ankle"]' in body
    assert "soft_window" in body
    assert "radial_falloff" in body
    assert "smooth_weight_maps(" in body
    assert "z_min=" not in body and "z_max=" not in body and "x_limit" not in body
    assert '"LeftShoulder", "RightShoulder"' in body
    assert 'spec.JOINTS["Spine"], .30, passes=3, blend=.25' in body
    assert 'spec.JOINTS["Neck"], .34, passes=4, blend=.28' in body
    assert 'spec.JOINTS[side + "Shoulder"], .42, passes=4, blend=.30' in body
    assert 'spec.JOINTS[side + "Elbow"], .28, passes=3, blend=.25' in body
    assert 'spec.JOINTS[side + "Wrist"], .24, passes=3, blend=.25' in body
    assert 'spec.JOINTS[side + "Hip"], .25, passes=3, blend=.25' in body
    assert 'spec.JOINTS[side + "Knee"], .22, passes=3, blend=.25' in body
    assert 'for _pass in range(2):' in body
    assert '.82 * own.get(name, 0.0) + .18 * averaged.get(name, 0.0)' in body


def test_foundry_finger_webbing_and_palm_boundaries_use_hand_weights() -> None:
    body = (BLENDER_SCRIPTS / "foundry" / "body_builder.py").read_text(encoding="utf-8")
    assert "cross_digit_vertices" in body
    assert "finger_boundary_vertices" in body
    assert "transfer_digit_weights_to_hand(index, 1.0)" in body
    assert "transfer_digit_weights_to_hand(index, .95)" in body
    assert 'left_hand >= .45 and right_digit_total >= .35' in body
    assert 'right_hand >= .45 and left_digit_total >= .35' in body
    assert body.index("# Finger webbing is shared hand surface") < body.index("mirrored_pairs = 0")
    assert "for edge in body.data.edges:" in body
    assert "cartoon_studio_finger_boundary_vertex_count" in body
    assert "finger_boundary_vertex_count" in (
        BLENDER_SCRIPTS / "foundry" / "diagnostics.py"
    ).read_text(encoding="utf-8")
    assert "for vertex in body.data.vertices:" in body
    assert "palm_band_factor = front_factor * height_factor" in body
    assert "front_factor = 1.0 - _smoothstep(((-point.y) - .22) / .10)" in body
    assert "height_factor = _smoothstep((point.z - .70) / .08)" in body
    assert "max(0.0, .95 - current_hand) * palm_band_factor" in body
    assert body.index("Apply the adjacency-derived boundary correction last") > body.index(
        "palm_band_factor = front_factor * height_factor"
    )






def test_foundry_final_segment_projection_runs_after_joint_smoothing() -> None:
    body = (BLENDER_SCRIPTS / "foundry" / "body_builder.py").read_text(encoding="utf-8")
    assert "Final segment projection after topology smoothing" in body
    assert "upper_end_falloff = _smoothstep((upper_t - 1.0) / .35)" in body
    assert "lower_end_falloff = _smoothstep((lower_t - 1.15) / .35)" in body
    assert "soft_window(upper_t, 0.0, 1.0, .35)" in body
    assert "soft_window(lower_t, 0.0, 1.15, .35)" in body
    assert "desired_neck = total_weight * neck_factor * (1.0 - head_factor)" in body
    assert "shoulder_zone = (" in body and "wrist_zone = (" in body
    assert "wrist_hand_factor = (" in body
    assert "soft_window(lower_t, .80, 1.45, .35)" in body
    assert "elbow_mask = (" in body
    assert "soft_window(elbow_t, -.20, .20, .25)" in body
    assert "shoulder_keep = (" in body
    assert "destination = " in body
    assert "head_vertical_factor = _smoothstep((point.z - 1.98) / .10)" in body
    assert "head_factor = head_lateral_factor * head_vertical_factor" in body
    assert "head_lateral_factor = 1.0 - _smoothstep" in body
    assert ".20 + .55 * _smoothstep((hip_t + .10) / .80)" in body
    assert ".45 + .15 * _smoothstep((knee_t + .15) / .75)" in body
    assert body.index("Final segment projection after topology smoothing") < body.index(
        "mirrored_pairs = 0"
    )


def test_foundry_centerline_samples_use_interior_limb_sections() -> None:
    diagnostics = (BLENDER_SCRIPTS / "foundry" / "diagnostics.py").read_text(encoding="utf-8")
    assert "for fraction in (.80, .85, .90)" in diagnostics


def test_foundry_verifier_rejects_cross_side_leg_and_twist_share_violations() -> None:
    source = (ROOT / "scripts" / "verify_blender_assets.py").read_text(encoding="utf-8")
    assert '"cross_side_leg_violations"' in source
    assert '"twist_weight_share_violations"' in source


def test_foundry_hand_knuckle_radii_and_spacing_avoid_branch_overlap() -> None:
    for index in range(1, 5):
        left = skeleton_spec.JOINTS[f"LeftKnuckle{index}"]
        right = skeleton_spec.JOINTS[f"RightKnuckle{index}"]
        assert right == (-left[0], left[1], left[2])
        assert max(skeleton_spec.RADII[f"LeftKnuckle{index}"]["male"]) <= .026
    left_y = [skeleton_spec.JOINTS[f"LeftKnuckle{index}"][1] for index in range(1, 5)]
    assert all(abs(left_y[index + 1] - left_y[index]) >= .05 for index in range(3))


def test_foundry_fist_pose_uses_finger_flexion_axis() -> None:
    source = (BLENDER_SCRIPTS / "foundry" / "diagnostics.py").read_text(encoding="utf-8")
    assert 'fist[side + digit + segment] = ((1, 0, 0), degrees)' in source
    assert 'spread[side + digit + "Proximal"]' in source
    assert '(0, 1, 0), (digit_index - 2) * 8 * sign' in source


def test_foundry_integrity_report_records_non_manifold_edge_evidence() -> None:
    source = (BLENDER_SCRIPTS / "foundry" / "diagnostics.py").read_text(encoding="utf-8")
    assert '"non_manifold_edge_samples": non_manifold_samples' in source
    assert '"linked_face_count": len(edge.link_faces)' in source


def test_foundry_joint_weight_cleanup_redistributes_shoulder_hip_elbow_and_knee() -> None:
    source = (BLENDER_SCRIPTS / "foundry" / "body_builder.py").read_text(encoding="utf-8")
    assert "def _redistribute_joint_pair(" in source
    assert 'side + "Shoulder"' in source
    assert 'side + "UpperLeg"' in source
    assert 'side + "LowerArm"' in source
    assert 'side + "LowerLeg"' in source
    assert "for side, leg_group_names in (" in source
    assert '("Left", left_leg_groups), ("Right", right_leg_groups)' in source
    assert 'leg_factor = _smoothstep((hip_z + .12 - vertex.co.z) / .28)' in source


def test_foundry_pose_battery_measures_volume_with_bmesh() -> None:
    source = (BLENDER_SCRIPTS / "foundry" / "diagnostics.py").read_text(encoding="utf-8")
    assert "volume_mesh.calc_volume(signed=True)" in source
    assert "rest_volume_mesh.calc_volume(signed=True)" in source


def test_foundry_joint_pivot_containment_covers_shoulders_hips_and_ankles() -> None:
    source = (BLENDER_SCRIPTS / "foundry" / "diagnostics.py").read_text(encoding="utf-8")
    for bone in (
        "LeftUpperArm", "RightUpperArm", "LeftUpperLeg",
        "RightUpperLeg", "LeftFoot", "RightFoot",
    ):
        assert '"' + bone + '"' in source


def test_foundry_finger_spread_rotates_digits_outward() -> None:
    source = (BLENDER_SCRIPTS / "foundry" / "diagnostics.py").read_text(encoding="utf-8")
    assert "(digit_index - 2) * 8 * sign" in source


def test_foundry_leg_influences_fade_out_above_the_hip_cap() -> None:
    source = (BLENDER_SCRIPTS / "foundry" / "body_builder.py").read_text(encoding="utf-8")
    assert 'hip_z = spec.JOINTS[side + "Hip"][2]' in source
    assert "leg_factor = _smoothstep((hip_z + .12 - vertex.co.z) / .28)" in source


def test_foundry_joint_pivot_uses_canonical_skeleton_head() -> None:
    source = (BLENDER_SCRIPTS / "foundry" / "diagnostics.py").read_text(encoding="utf-8")
    assert "joint_world = armature.matrix_world @ pose_bone.matrix.translation" in source


def test_foundry_leg_weights_leave_the_pelvis_midline_to_the_hips() -> None:
    source = (BLENDER_SCRIPTS / "foundry" / "body_builder.py").read_text(encoding="utf-8")
    assert "for group in leg_group_names:" in source
    assert 'groups[name].add([index], weight, "REPLACE")' in source
    assert "pelvis_midline = (" in source
    pelvis = source[source.index("pelvis_midline = ("):source.index(
        "# Enforce left/right leg ownership", source.index("pelvis_midline = (")
    )]
    assert "pelvis_upper_leg_groups = {" in source
    assert "for name in pelvis_upper_leg_groups:" in pelvis
    assert "soft_window(point.z, .78, 1.05, .20)" in pelvis
    assert "radial_falloff(abs(point.x), .0, .24)" in pelvis
    assert "for name in left_leg_groups | right_leg_groups:" not in pelvis


def test_ci_publishes_the_generated_review_pack_into_the_repository() -> None:
    workflow = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    script = (ROOT / "scripts" / "publish_review_pack.py").read_text(encoding="utf-8")
    assert "permissions:\n      contents: write" in workflow
    assert "python scripts/publish_review_pack.py" in workflow
    assert 'git push origin "HEAD:${GITHUB_REF_NAME}"' in workflow
    assert "git add docs/review-pack" in workflow
    for name in (
        "turnaround-front.png", "turnaround-three-quarter.png",
        "hands-closeup.png", "feet-closeup.png", "contact-sheet.png",
        "integrity.json", "pose-battery.json",
    ):
        assert name in script
    assert '("character", "male"), ("character-female", "female")' in script


def test_foundry_verifier_rejects_upper_body_leg_weight_leakage() -> None:
    diagnostics = (BLENDER_SCRIPTS / "foundry" / "diagnostics.py").read_text(encoding="utf-8")
    verifier = (ROOT / "scripts" / "verify_blender_assets.py").read_text(encoding="utf-8")
    assert '"upper_body_leg_weight_violations"' in diagnostics
    assert '"upper_body_leg_weight_violations"' in verifier


def test_foundry_mirror_pairs_preserve_digit_identity() -> None:
    body = (BLENDER_SCRIPTS / "foundry" / "body_builder.py").read_text(encoding="utf-8")
    diagnostics = (BLENDER_SCRIPTS / "foundry" / "diagnostics.py").read_text(encoding="utf-8")
    assert "own_digits != mirror_digits" in body
    assert "len(own_digits) > 1" in body
    assert "own_digits != other_digits" in diagnostics
    assert "matching_digit_identity" in diagnostics


def test_foundry_joint_pivot_sampling_is_sector_balanced() -> None:
    source = (BLENDER_SCRIPTS / "foundry" / "diagnostics.py").read_text(encoding="utf-8")
    assert "samples_by_sector = {}" in source
    assert "sector = int(((angle + math.pi) / (2.0 * math.pi)) * 8) % 8" in source
    assert '"rest_joint_pivot_offset_vectors":' in source
    assert '"rest_joint_pivot_sample_counts":' in source


def test_foundry_head_builder_is_pure_python_and_deterministic() -> None:
    from foundry import head_builder

    for gender in ("male", "female"):
        first = head_builder.head_landmarks(gender)
        second = head_builder.head_landmarks(gender)
        assert first == second
        assert first["feature_count"] == len(head_builder.feature_fields(gender))
    male = head_builder.head_landmarks("male")
    female = head_builder.head_landmarks("female")
    assert male["eye_radius"] > female["eye_radius"]
    assert male["left_eye_centre"] != female["left_eye_centre"]


def test_foundry_head_landmarks_follow_the_brief_fractions() -> None:
    from foundry import head_builder

    height = head_builder.HEAD_HEIGHT
    eye = head_builder.landmark_z("eye_line")
    mouth = head_builder.landmark_z("mouth_line")
    nose = head_builder.landmark_z("nose_base")
    assert head_builder.CHIN_Z < mouth < nose < eye < head_builder.CROWN_Z
    for name, fraction in head_builder.LANDMARK_FRACTIONS.items():
        expected = head_builder.CHIN_Z + fraction * height
        assert abs(head_builder.landmark_z(name) - expected) < 1e-9


def test_foundry_head_profile_rises_and_stays_inside_the_head_box() -> None:
    from foundry import head_builder

    profile = head_builder.HEAD_PROFILE
    heights = [row[0] for row in profile]
    assert heights == sorted(heights)
    assert head_builder.NECK_CUT_Z < heights[0] < heights[-1]
    assert heights[-1] < head_builder.CROWN_Z
    widths = [row[1] for row in profile]
    assert max(widths) == widths[7]
    assert abs(max(widths) * 2 - 0.72) < 0.01
    for _z, _half_width, front, back, _forward in profile:
        assert front > 0 and back > 0
    # Above the jaw the face is flatter than the skull it belongs to.
    assert profile[7][2] < profile[7][3]


def test_foundry_grown_features_are_bilateral_and_inside_the_head() -> None:
    from foundry import head_builder

    fields = head_builder.feature_fields("male")
    centres = [row[0] for row in fields]
    for (x, _y, _z) in centres:
        if abs(x) < 1e-9:
            continue
        mirror = (-x, _y, _z)
        assert any(
            abs(row[0] - mirror[0]) < 1e-9
            and abs(row[1] - mirror[1]) < 1e-9
            and abs(row[2] - mirror[2]) < 1e-9
            for row in centres
        ), (x, _y, _z)
    for centre, _radii, _direction, amplitude in fields:
        assert head_builder.NECK_CUT_Z < centre[2] < head_builder.CROWN_Z
        assert abs(amplitude) <= .05


def test_foundry_head_is_wired_before_weighting_and_has_whitelisted_eyes() -> None:
    body = (BLENDER_SCRIPTS / "foundry" / "body_builder.py").read_text(encoding="utf-8")
    foundry = (BLENDER_SCRIPTS / "foundry" / "__init__.py").read_text(encoding="utf-8")
    head = (BLENDER_SCRIPTS / "foundry" / "head_builder.py").read_text(encoding="utf-8")
    assert "from .head_builder import attach_head" in body
    build_body = body[body.index("def build_body("):]
    assert build_body.index("attach_head(body, gender)") < build_body.index(
        "_create_armature_and_weights(body)"
    )
    assert "def attach_head(" in head
    assert "bmesh.ops.bisect_plane(" in head
    assert "def close_ring(lower_ring, ring, ring_label)" in head
    assert (
        "HEAD_BRIDGE_FRACTIONS = (1.0 / 6.0, 2.0 / 6.0, 3.0 / 6.0, "
        "4.0 / 6.0, 5.0 / 6.0, 1.0)" in head
    )
    assert "Neck opening is not one simple closed edge loop" in head
    assert "cartoon_studio_head_rule" in head
    assert "from .head_builder import build_eyes, head_landmarks" in foundry
    assert '"whitelisted_parts": whitelisted_parts' in foundry


def test_review_pack_carries_the_face_renders() -> None:
    factory = (BLENDER_SCRIPTS / "asset_factory.py").read_text(encoding="utf-8")
    publisher = (ROOT / "scripts" / "publish_review_pack.py").read_text(encoding="utf-8")
    for name in ("face-front", "face-three-quarter"):
        assert '"' + name + '"' in factory
        assert name + ".png" in publisher


def test_foundry_palm_radius_preserves_manifold_knuckle_branches() -> None:
    for side in ("Left", "Right"):
        assert skeleton_spec.RADII[side + "Palm"]["male"] == (.075, .115)
        assert skeleton_spec.RADII[side + "Palm"]["female"] == (.065, .10)




def test_weight_falloffs_are_continuous_at_region_boundaries() -> None:
    assert soft_window(-.38, -.20, .70, .18) == 0.0
    assert soft_window(-.20, -.20, .70, .18) == 1.0
    assert soft_window(.70, -.20, .70, .18) == 1.0
    assert soft_window(.88, -.20, .70, .18) == 0.0
    assert radial_falloff(.12, .12, .32) == 1.0
    assert radial_falloff(.32, .12, .32) == 0.0


def test_weight_graph_smoothing_preserves_each_vertex_group_total() -> None:
    weights = [{"A": 1.0}, {"B": 1.0}, {"A": .25, "B": .75}]
    adjacency = [{1, 2}, {0, 2}, {0, 1}]
    result = smooth_weight_maps(
        weights, adjacency, ("A", "B"), factor=.5, repeat=4
    )
    assert all(abs(sum(row.values()) - 1.0) < 1e-8 for row in result)
    before = abs(weights[0].get("A", 0.0) - weights[1].get("A", 0.0))
    after = abs(result[0].get("A", 0.0) - result[1].get("A", 0.0))
    assert after < before


def test_foundry_body_skin_ends_at_neck_and_head_is_built_from_opening() -> None:
    from foundry import head_builder, skeleton_spec

    placeholder = {"HeadBase", "HeadMid", "Head"}
    assert not (set(skeleton_spec.BODY_SKIN_NODES) & placeholder)
    assert ("Chest", "Neck") in skeleton_spec.BODY_SKIN_EDGES
    assert all(not (set(edge) & placeholder) for edge in skeleton_spec.BODY_SKIN_EDGES)
    assert head_builder.NECK_CUT_Z < head_builder.HEAD_PROFILE[0][0]
    expected_bridge = (1.0 / 6.0, 2.0 / 6.0, 3.0 / 6.0, 4.0 / 6.0, 5.0 / 6.0, 1.0)
    assert head_builder.HEAD_BRIDGE_FRACTIONS == expected_bridge


def test_foundry_body_skin_graph_remains_a_connected_tree() -> None:
    nodes = set(skeleton_spec.BODY_SKIN_NODES)
    adjacency = {node: set() for node in nodes}
    for left, right in skeleton_spec.BODY_SKIN_EDGES:
        adjacency[left].add(right)
        adjacency[right].add(left)
    seen, stack = set(), [next(iter(nodes))]
    while stack:
        current = stack.pop()
        if current in seen:
            continue
        seen.add(current)
        stack.extend(adjacency[current] - seen)
    assert seen == nodes
    assert len(skeleton_spec.BODY_SKIN_EDGES) == len(nodes) - 1


def test_foundry_neutral_fingers_extend_downward_with_index_next_to_thumb() -> None:
    for side, _sign in (("Left", -1), ("Right", 1)):
        thumb_y = skeleton_spec.JOINTS[f"{side}ThumbBase"][1]
        index = skeleton_spec.JOINTS[f"{side}Knuckle1"]
        little = skeleton_spec.JOINTS[f"{side}Knuckle4"]
        tip = skeleton_spec.JOINTS[f"{side}Finger1Tip"]
        # The knuckle row runs front-to-back, so the index lane sits beside the
        # thumb's lane and the little finger is the rearmost digit on both hands.
        assert abs(index[1] - thumb_y) < .02
        assert little[1] - index[1] > .12
        assert tip[2] < index[2] - .08
        assert abs(tip[1] - index[1]) < .02


def test_foundry_hand_knuckle_chain_remains_the_brief_required_row() -> None:
    source = (BLENDER_SCRIPTS / "foundry" / "skeleton_spec.py").read_text(encoding="utf-8")
    assert '(f"{side}Palm", f"{side}Knuckle1")' in source
    assert '(f"{side}Knuckle1", f"{side}Knuckle2")' in source
    assert '(f"{side}Knuckle2", f"{side}Knuckle3")' in source
    assert '(f"{side}Knuckle3", f"{side}Knuckle4")' in source



def test_foundry_head_base_is_above_neck_opening_and_keeps_original_height() -> None:
    from foundry import head_builder

    assert head_builder.NECK_CUT_Z == 1.98
    assert head_builder.CHIN_Z == 2.02
    assert head_builder.HEAD_PROFILE[0][0] == 2.04
    assert abs(head_builder.HEAD_HEIGHT - 1.03) < 1e-9
    assert head_builder.HEAD_PROFILE[-1][0] < head_builder.CROWN_Z


def test_foundry_fist_curl_is_limited_to_100_degrees_total() -> None:
    source = (BLENDER_SCRIPTS / "foundry" / "diagnostics.py").read_text(encoding="utf-8")
    assert '("Proximal", 30)' in source
    assert '("Intermediate", 40)' in source
    assert '("Distal", 30)' in source


def test_foundry_wrist_hand_surface_uses_bmesh_bridge_loops() -> None:
    source = (BLENDER_SCRIPTS / "foundry" / "body_builder.py").read_text(encoding="utf-8")
    assert "def _bridge_wrist_hands(body)" in source
    assert "bmesh.ops.bridge_loops(bm, edges=arm_loop + palm_loop)" in source
    assert "_bridge_wrist_hands(body)" in source


def test_foundry_symmetry_cleanup_removes_wire_edges() -> None:
    source = (BLENDER_SCRIPTS / "foundry" / "body_builder.py").read_text(encoding="utf-8")
    assert "wire_edges = [edge for edge in bm.edges if not edge.link_faces]" in source
    assert 'context="EDGES"' in source


def test_foundry_wrist_bridge_selects_distinct_axial_caps() -> None:
    source = (BLENDER_SCRIPTS / "foundry" / "body_builder.py").read_text(encoding="utf-8")
    assert "def connected_components()" in source
    assert "body_component = max(components, key=len)" in source
    assert "hand_component = closest_component(palm, hand_candidates)" in source
    assert "def cap_patch(component, point, axis)" in source
    assert "bmesh.ops.bridge_loops(bm, edges=arm_loop + palm_loop)" in source


def test_foundry_wrist_bridge_reuses_existing_boundary_loops_before_cap_removal() -> None:
    source = (BLENDER_SCRIPTS / "foundry" / "body_builder.py").read_text(encoding="utf-8")
    assert "arm_loop = closest_loop(wrist, .22, body_component)" in source
    assert "if not arm_loop:" in source
    assert "if not palm_loop:" in source
    assert "arm_faces={arm_diagnostics} palm_faces={palm_diagnostics}" in source
