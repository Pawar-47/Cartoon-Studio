"""Shared Blender character foundry package, version 3."""
from __future__ import annotations

from .diagnostics import mesh_integrity, rig_integrity, run_pose_battery, weight_integrity
from .skeleton_spec import GENERATOR_VERSION, RIG_PROFILE_ID, skeleton_payload


def build_character(recipe=None):
    recipe = recipe if isinstance(recipe, dict) else {}
    template_id = str(recipe.get("master_template_id", "cartoon-studio.stylized-adult.v1"))
    gender = "female" if "female" in template_id.lower() else "male"
    from .body_builder import build_body
    body, armature = build_body(gender)
    skin = None
    try:
        import bpy
        skin = bpy.data.materials.new("Foundry v3 | warm skin base")
        skin.diffuse_color = (0.66, 0.36, 0.25, 1.0)
        skin.use_nodes = True
        shader = skin.node_tree.nodes.get("Principled BSDF")
        if shader:
            shader.inputs["Base Color"].default_value = (0.66, 0.36, 0.25, 1.0)
            shader.inputs["Roughness"].default_value = 0.72
        body.data.materials.append(skin)
    except Exception:
        raise
    integrity = mesh_integrity(body)
    integrity.update(weight_integrity(body))
    pose_report = run_pose_battery(body, armature)
    rig_report = rig_integrity(armature)
    from .head_builder import build_eyes, head_landmarks
    eyes = build_eyes(gender, armature)
    whitelisted_parts = [{
        "object": eyes.name,
        "rule": "eyeballs_on_head_bone",
        "islands": 2,
        "material_slots": len(eyes.data.materials),
    }]
    # Garments are body-derived and built last. They are held back until the
    # anatomy is accepted: a kameez over an unaccepted body hides the very
    # shoulders, hands and hips that review has to judge, and the garment
    # surface itself is not finished. The builders stay in garments.py and run
    # as soon as a recipe asks for them.
    garment_status = {"status": "deferred_until_anatomy_acceptance"}
    garments = []
    if recipe.get("garments"):
        try:
            from .garments import build_garments
            garments = build_garments(body, gender, armature)
            garment_status = {
                "status": "built",
                "parts": [garment.name for garment in garments],
            }
        except Exception as error:
            garment_status = {"status": "failed", "error": repr(error)}
            print("FOUNDRY_GARMENT_FAILURE " + repr(error))
    return {
        "generator_path": "blender_foundry_v3",
        "generator_version": GENERATOR_VERSION,
        "rig_profile_id": "cartoon-studio.humanoid.v1",
        "rig_profile_v2": RIG_PROFILE_ID,
        "rig": armature.name,
        "bone_count": len(armature.data.bones),
        "mesh_count": 2 + len(garments),
        "template_id": template_id,
        "gender_design": gender,
        "body_builder": "Blender Skin modifier graph + subdivision",
        "head_builder": "grown from the neck cut loop, features as displacement fields",
        "head_landmarks": head_landmarks(gender),
        "whitelisted_parts": whitelisted_parts,
        "garment_status": garment_status,
        "weight_source": body.get("cartoon_studio_weight_source", "unknown"),
        "body_integrity": integrity,
        "pose_battery": pose_report,
        "rig_integrity": rig_report,
        "skeleton_spec": skeleton_payload(gender),
        "status": "batch_3_body_derived_garments_visual_acceptance_pending",
        "not_yet_implemented": [
            "production hair and headwear",
            "full expression and Urdu viseme system",
            "modular kit review pack",
            "cloth drape pass",
        ],
    }
