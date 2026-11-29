from __future__ import annotations

import argparse
import json
import shutil
import struct
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.blender_toolchain import BlenderToolchain
from app.character_foundry import (
    FEMALE_MASTER_TEMPLATE_ID,
    MORPH_TARGETS,
    default_character_recipe,
    validate_character_recipe,
)
from app.engine import GodotEngineAdapter
from app.rig_analysis import REQUIRED_HUMANOID_BONES, analyze_rig


def read_glb(path: Path) -> dict:
    data = path.read_bytes()
    if len(data) < 20 or data[:4] != b"glTF":
        raise RuntimeError(f"{path.name}: invalid GLB header")
    version, total = struct.unpack_from("<II", data, 4)
    if version != 2 or total != len(data):
        raise RuntimeError(f"{path.name}: invalid GLB version or declared length")
    chunk_length, chunk_type = struct.unpack_from("<I4s", data, 12)
    if chunk_type != b"JSON" or 20 + chunk_length > len(data):
        raise RuntimeError(f"{path.name}: missing JSON chunk")
    return json.loads(data[20:20 + chunk_length].decode("utf-8"))

def verify_character_textures(gltf: dict, label: str) -> None:
    textured_materials = [
        material
        for material in gltf.get("materials", [])
        if material.get("pbrMetallicRoughness", {}).get("baseColorTexture")
    ]
    if len(gltf.get("images", [])) < 2 or len(gltf.get("textures", [])) < 2:
        raise RuntimeError(f"{label}: Pakistani fabric images were not embedded in GLB")
    if len(textured_materials) < 2:
        raise RuntimeError(f"{label}: kurta and shalwar materials are not image-textured")



def verify_foundry_v3(gltf: dict, inspection: dict, manifest: dict, label: str) -> dict:
    """Validate Foundry v3 Blender measurements and the Godot-imported rig."""
    if not inspection.get("ok"):
        raise RuntimeError(f"{label}: Godot 4.7.2 could not import the Blender GLB: {inspection}")
    details = manifest.get("details", {})
    integrity = details.get("body_integrity", {})
    if not integrity.get("passed_body_connectivity") or integrity.get("island_count") != 1:
        raise RuntimeError(
            f"{label}: Foundry v3 body connectivity failed: " + json.dumps(integrity)
        )
    invalid_counts = (
        "non_manifold_edges", "loose_vertices", "zero_area_faces",
        "zero_weight_vertices", "vertices_over_four_influences",
        "vertices_with_non_normalized_weights", "finger_isolation_violations",
        "cross_side_leg_violations", "upper_body_leg_weight_violations",
        "twist_weight_share_violations",
    )
    if any(integrity.get(key, 0) for key in invalid_counts):
        raise RuntimeError(
            f"{label}: Foundry v3 topology/weight integrity failed: "
            + json.dumps(integrity)
        )
    if (integrity.get("max_influences", 99) > 4
            or integrity.get("max_weight_sum_error", 1.0) > 1e-4
            or integrity.get("mirror_weight_max_error", 1.0) > .02
            or integrity.get("mirrored_vertex_pairs", 0) < 1
            or not gltf.get("skins")):
        raise RuntimeError(
            f"{label}: Foundry v3 skin, symmetry or influence gate failed: "
            + json.dumps(integrity)
        )
    rig = details.get("rig_integrity", {})
    if not rig.get("passed_rig_structure"):
        raise RuntimeError(
            f"{label}: Foundry v3 armature endpoint/hierarchy/symmetry failed: "
            + json.dumps(rig)
        )
    pose = details.get("pose_battery", {})
    if not pose.get("poses") or not pose.get("passed"):
        raise RuntimeError(
            f"{label}: Foundry v3 pose battery missing or failed: " + json.dumps(pose)
        )
    if not pose.get("passed_limb_centerline_alignment"):
        raise RuntimeError(
            f"{label}: mesh centre-line to bone distance exceeds 0.02: "
            + json.dumps(pose.get("limb_centerline_metrics", {}))
        )
    if not pose.get("passed_joint_pivot_containment"):
        raise RuntimeError(
            f"{label}: joint pivot exceeds the 0.25-radius cross-section limit: "
            + json.dumps(pose.get("rest_joint_pivot_offset_radius_ratios", {}))
        )
    if inspection.get("skeleton_count", 0) != 1:
        raise RuntimeError(f"{label}: Godot did not import exactly one Foundry v3 skeleton")
    imported_bones = {
        str(bone.get("name", ""))
        for skeleton in inspection.get("skeletons", [])
        for bone in skeleton.get("bones", [])
    }
    missing = set(REQUIRED_HUMANOID_BONES) - imported_bones
    if missing:
        raise RuntimeError(
            f"{label}: Godot rig is missing canonical bones "
            + ", ".join(sorted(missing))
        )
    if not any(mesh.get("skin_bound") for mesh in inspection.get("mesh_inventory", [])):
        raise RuntimeError(f"{label}: Godot imported no Foundry v3 skinned mesh")
    return {"integrity": integrity, "rig": rig, "pose_battery": pose}



def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run real Blender asset generation and inspect exported GLBs."
    )
    parser.add_argument("--blender", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="cartoon-studio-blender-") as temporary:
        project = Path(temporary) / "project"
        project.mkdir()
        worker = BlenderToolchain(args.output, executable=args.blender, timeout_seconds=900)
        status = worker.status()
        if not status["supported"]:
            raise RuntimeError(f"Blender runtime is not supported: {status}")
        godot = GodotEngineAdapter(data_dir=args.output, timeout_seconds=180)
        godot_status = godot.ping()
        summary = []
        for kind, name in (("character", "Pakistani Shalwar Kameez Character"),
                           ("world", "Lahore Bazaar Lane"),
                           ("prop", "Charpai and Chai Set"),
                           ("building", "Lahore Haveli Shopfront"),
                           ("vehicle", "Pakistani Auto Rickshaw"),
                           ("vegetation", "Mango Tree")):
            asset_id = f"ci-{kind}-proof"
            recipe = None
            if kind == "character":
                recipe = default_character_recipe("ci-character-proof")
                recipe["parameters"].update({
                    "head_width": 0.35, "jaw_width": 0.25,
                    "eye_spacing": 0.20, "torso_width": 0.15,
                })
                recipe["hair_style"] = "spiky"
                recipe["cap_style"] = "sindhi_topi"
                recipe = validate_character_recipe(recipe)
            result = worker.generate(
                project_root=project, asset_id=asset_id,
                asset_kind=kind, name=name, recipe=recipe, timeout_seconds=900
            )
            target = args.output / kind
            target.mkdir(parents=True, exist_ok=True)
            early_sources = [
                result.source_path, result.glb_path,
                result.manifest_path, result.preview_path,
            ]
            early_recipe = result.glb_path.parent / "recipe-input.json"
            if early_recipe.is_file():
                early_sources.append(early_recipe)
            for diagnostic_name in ("integrity.json", "pose-battery.json"):
                diagnostic_file = result.glb_path.parent / diagnostic_name
                if diagnostic_file.is_file():
                    early_sources.append(diagnostic_file)
            for source in early_sources:
                shutil.copy2(source, target / source.name)
            early_review = result.glb_path.parent / "review"
            if early_review.is_dir():
                shutil.copytree(early_review, target / "review", dirs_exist_ok=True)
            gltf = read_glb(result.glb_path)
            if result.manifest.get("culture_profile") != "pakistani_storybook_v1":
                raise RuntimeError(f"{kind}: Pakistani culture profile was not recorded")
            meshes = gltf.get("meshes", [])
            nodes = gltf.get("nodes", [])
            if not meshes or not nodes:
                raise RuntimeError(f"{kind}: exported GLB has no mesh or scene nodes")
            godot_inspection = godot.inspect_glb(
                result.glb_path, allowed_root=project, timeout_seconds=180
            )
            if not godot_inspection.get("ok"):
                raise RuntimeError(
                    f"{kind}: Godot 4.7.2 could not import the Blender GLB: "
                    + str(godot_inspection)
                )
            foundry_v3_report = None
            if kind == "character":
                generator_path = result.manifest.get("details", {}).get("generator_path")
                if generator_path == "blender_foundry_v3":
                    foundry_v3_report = verify_foundry_v3(
                        gltf, godot_inspection, result.manifest, "male character"
                    )
                else:
                    verify_character_textures(gltf, "male character")
                    if not gltf.get("skins"):
                        raise RuntimeError("character: exported GLB has no skin")
                    target_names = {
                        name
                        for mesh in meshes
                        for name in mesh.get("extras", {}).get("targetNames", [])
                    }
                    required_targets = set(MORPH_TARGETS) | {
                        "GazeLeft", "GazeRight", "GazeUp", "GazeDown",
                        "Frown", "BrowRaise", "BrowInnerDown", "BrowDown",
                        "EyesWide", "Squint", "Smile", "JawOpen", "Blink", "Open",
                        "Phoneme_A", "Phoneme_O"
                    }
                    if not required_targets.issubset(target_names):
                        raise RuntimeError(
                            "character: missing facial morph targets "
                            + ", ".join(sorted(required_targets - target_names))
                        )
                    if godot_inspection.get("skeleton_count", 0) != 1:
                        raise RuntimeError(
                            "character: Godot did not import exactly one Blender skeleton"
                        )
                    imported_bones = {
                        str(bone.get("name", ""))
                        for skeleton in godot_inspection.get("skeletons", [])
                        for bone in skeleton.get("bones", [])
                    }
                    missing_bones = set(REQUIRED_HUMANOID_BONES) - imported_bones
                    if len(imported_bones) != 19:
                        raise RuntimeError(
                            f"character: expected 19 rig bones, imported {len(imported_bones)}"
                        )
                    if missing_bones:
                        raise RuntimeError(
                            "character: Blender rig is missing canonical bones "
                            + ", ".join(sorted(missing_bones))
                        )
                    rig_analysis = analyze_rig(godot_inspection)
                    if (
                        rig_analysis.get("matched_bone_count")
                        != rig_analysis.get("required_bone_count")
                        or rig_analysis.get("hierarchy_validation", {}).get("status") != "valid"
                    ):
                        raise RuntimeError(
                            "character: canonical humanoid rig mapping/hierarchy is invalid"
                        )
                    imported_targets = {
                        str(target.get("name", ""))
                        for target in godot_inspection.get("morph_targets", [])
                    }
                    if not required_targets.issubset(imported_targets):
                        raise RuntimeError(
                            "character: Godot did not import facial targets "
                            + ", ".join(sorted(required_targets - imported_targets))
                        )
                    if not any(
                        mesh.get("skin_bound")
                        for mesh in godot_inspection.get("mesh_inventory", [])
                    ):
                        raise RuntimeError("character: Godot imported no skinned mesh")
    
            for extra_name in ("integrity.json", "pose-battery.json"):
                extra_file = result.glb_path.parent / extra_name
                if extra_file.is_file():
                    shutil.copy2(extra_file, target / extra_name)
            summary.append({
                "kind": kind, "name": name, "blender_version": result.blender_version,
                "elapsed_seconds": result.elapsed_seconds, "mesh_count": len(meshes),
                "node_count": len(nodes), "skin_count": len(gltf.get("skins", [])),
                "preview": str((target / result.preview_path.name).as_posix()),
                "godot_mesh_count": godot_inspection.get("mesh_count", 0),
                "godot_skeleton_count": godot_inspection.get("skeleton_count", 0),
                "godot_morph_target_count": godot_inspection.get("morph_target_count", 0),
                "rig_ready": True,
                "rig_hierarchy_verified": True,
                "foundry_v3_pose_count": (
                    len(foundry_v3_report["pose_battery"]["poses"])
                    if foundry_v3_report else 0
                ),
                "review_file_count": len(result.manifest.get("review_files", [])),
            })
        female_recipe = default_character_recipe(
            "ci-character-female-proof", FEMALE_MASTER_TEMPLATE_ID
        )
        female_recipe["hair_style"] = "long"
        female_recipe["hair_color"] = "#4a2419"
        female_recipe["cap_style"] = "pakol"
        female_recipe = validate_character_recipe(female_recipe)
        female_result = worker.generate(
            project_root=project, asset_id="ci-character-female-proof",
            asset_kind="character", name="Pakistani Female Character",
            recipe=female_recipe, timeout_seconds=900,
        )
        female_target = args.output / "character-female"
        female_target.mkdir(parents=True, exist_ok=True)
        early_female_sources = (
            female_result.source_path, female_result.glb_path,
            female_result.manifest_path, female_result.preview_path,
            female_result.glb_path.parent / "recipe-input.json",
        )
        for source in early_female_sources:
            if source.is_file():
                shutil.copy2(source, female_target / source.name)
        for diagnostic_name in ("integrity.json", "pose-battery.json"):
            diagnostic_file = female_result.glb_path.parent / diagnostic_name
            if diagnostic_file.is_file():
                shutil.copy2(diagnostic_file, female_target / diagnostic_name)
        early_female_review = female_result.glb_path.parent / "review"
        if early_female_review.is_dir():
            shutil.copytree(
                early_female_review, female_target / "review", dirs_exist_ok=True
            )
        female_gltf = read_glb(female_result.glb_path)
        female_inspection = godot.inspect_glb(
            female_result.glb_path, allowed_root=project, timeout_seconds=180
        )
        if not female_inspection.get("ok"):
            raise RuntimeError(
                "female character: Godot 4.7.2 could not import the Blender GLB: "
                + str(female_inspection)
            )
        female_path = female_result.manifest.get("details", {}).get("generator_path")
        female_foundry_v3_report = None
        if female_path == "blender_foundry_v3":
            female_foundry_v3_report = verify_foundry_v3(
                female_gltf, female_inspection, female_result.manifest, "female character"
            )
            female_rig_analysis = {
                "matched_bone_count": len(REQUIRED_HUMANOID_BONES),
                "required_bone_count": len(REQUIRED_HUMANOID_BONES),
            }
        else:
            verify_character_textures(female_gltf, "female character")
            female_bones = {
                str(bone.get("name", ""))
                for skeleton in female_inspection.get("skeletons", [])
                for bone in skeleton.get("bones", [])
            }
            if len(female_bones) != 19 or set(REQUIRED_HUMANOID_BONES) - female_bones:
                raise RuntimeError("female character: canonical 19-bone rig failed import")
            female_rig_analysis = analyze_rig(female_inspection)
            if (
                female_rig_analysis.get("matched_bone_count")
                != female_rig_analysis.get("required_bone_count")
                or female_rig_analysis.get("hierarchy_validation", {}).get("status") != "valid"
            ):
                raise RuntimeError(
                    "female character: canonical humanoid rig mapping/hierarchy is invalid"
                )
            female_targets = {
                str(target.get("name", ""))
                for target in female_inspection.get("morph_targets", [])
            }
            required_face_targets = {
                "GazeLeft", "GazeRight", "GazeUp", "GazeDown",
                "Frown", "BrowRaise", "BrowInnerDown", "BrowDown",
                "EyesWide", "Squint", "Smile", "JawOpen", "Blink", "Open",
                "Phoneme_A", "Phoneme_O",
            }
            if not required_face_targets.issubset(female_targets):
                raise RuntimeError(
                    "female character: Godot did not import facial controls "
                    + ", ".join(sorted(required_face_targets - female_targets))
                )
            expected_morph_count = len(MORPH_TARGETS) + len(required_face_targets)
            imported_morph_count = female_inspection.get("morph_target_count", 0)
            if imported_morph_count < expected_morph_count:
                raise RuntimeError("female character: complete facial morph set failed import")
    
        for extra_name in ("integrity.json", "pose-battery.json"):
            extra_file = female_result.glb_path.parent / extra_name
            if extra_file.is_file():
                shutil.copy2(extra_file, female_target / extra_name)
        summary.append({
            "kind": "character-female", "name": "Pakistani Female Character",
            "blender_version": female_result.blender_version,
            "elapsed_seconds": female_result.elapsed_seconds,
            "godot_skeleton_count": female_inspection.get("skeleton_count", 0),
            "godot_morph_target_count": female_inspection.get("morph_target_count", 0),
            "rig_ready": True,
            "rig_hierarchy_verified": True,
            "foundry_v3_pose_count": (
                len(female_foundry_v3_report["pose_battery"]["poses"])
                if female_foundry_v3_report else 0
            ),
            "review_file_count": len(female_result.manifest.get("review_files", [])),
            "matched_bone_count": female_rig_analysis.get("matched_bone_count", 0),
            "required_bone_count": female_rig_analysis.get("required_bone_count", 0),
        })
        report = {"blender": status, "godot": godot_status, "assets": summary}
        (args.output / "blender-runtime-report.json").write_text(
            json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())