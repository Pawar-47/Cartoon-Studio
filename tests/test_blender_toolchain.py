from pathlib import Path

import pytest

from app.blender_toolchain import BlenderToolchain, BlenderUnavailableError


def test_blender_is_optional_and_reports_shared_asset_domains(tmp_path: Path) -> None:
    worker = BlenderToolchain(tmp_path, executable=tmp_path / "missing-blender")
    status = worker.status()

    assert status["available"] is False
    assert status["supported"] is False
    assert status["supported_asset_kinds"] == [
        "building",
        "character",
        "prop",
        "vegetation",
        "vehicle",
        "world",
    ]
    with pytest.raises(BlenderUnavailableError):
        worker.version()


def test_generation_rejects_unknown_asset_kind_and_unsafe_id(tmp_path: Path) -> None:
    worker = BlenderToolchain(tmp_path, executable=tmp_path / "missing-blender")
    project = tmp_path / "project"
    project.mkdir()

    with pytest.raises(ValueError, match="asset_kind"):
        worker.generate(
            project_root=project,
            asset_id="safe",
            asset_kind="spaceship",  # type: ignore[arg-type]
            name="Car",
        )
    with pytest.raises(ValueError, match="asset_id"):
        worker.generate(
            project_root=project,
            asset_id="../escape",
            asset_kind="prop",
            name="Chest",
        )


def test_missing_blender_does_not_write_project_files(tmp_path: Path) -> None:
    worker = BlenderToolchain(tmp_path, executable=tmp_path / "missing-blender")
    project = tmp_path / "project"
    project.mkdir()

    with pytest.raises(BlenderUnavailableError):
        worker.generate(
            project_root=project,
            asset_id="chest-01",
            asset_kind="prop",
            name="Treasure Chest",
        )
    assert not (project / "assets").exists()


def test_factory_contains_domain_generators_and_editable_glb_export() -> None:
    script = (
        Path(__file__).resolve().parents[1] / "scripts" / "blender" / "asset_factory.py"
    )
    source = script.read_text(encoding="utf-8")

    for domain in ("character", "world", "prop", "building", "vehicle", "vegetation"):
        assert domain in source
    assert "def building():" in source
    assert "def vehicle():" in source
    assert "def vegetation():" in source
    assert "pakistani_storybook_v1" in source
    for family in (
        "pakistani_charpai_and_chai_set_v1",
        "lahore_haveli_shopfront_v1",
        "pakistani_auto_rickshaw_v1",
        "pakistani_mango_tree_v1",
    ):
        assert family in source
    assert "export_skins=True" in source
    assert "cartoon-studio.humanoid.v1" in source
    assert "head_width" in source
    for face_control in (
        "GazeLeft", "GazeRight", "GazeUp", "GazeDown",
        "Frown", "BrowRaise", "BrowInnerDown", "BrowDown",
        "EyesWide", "Squint",
    ):
        assert face_control in source
    assert '"eye_surface"' in source
    assert '"eyelids"' in source
    assert "Face | lower eyelid" in source
    assert '"Face | cheek volume.L"' in source
    assert '"Face | cheek volume.R"' in source
    assert "Character | welded head, neck and cheeks" in source
    assert '"Face | upper eyelid."' in source
    assert '"Face | lower eyelid."' in source
    assert "Face | upper lip" in source
    assert "Face | lower lip" in source
    assert "Hand | nail." in source
    assert "Hand | knuckle." in source
    assert "Hand | thumb joint." in source
    assert "finger_lengths" in source
    assert "Sindhi topi crown" in source
    assert "Sindhi topi rosette" in source
    assert "Pakol crown" in source
    assert "Pakol rolled brim" in source
    assert "ShaderNodeTexImage" in source
    assert "image.pack()" in source
    assert "bpy.ops.uv.smart_project" in source
    assert "ajrak_geometric_v1" in source
    assert "def add_foundry_shape_keys" in source
    assert "LeftShoulder" in source
    assert "export_morph=True" in source
    assert '"editable_source":True' in source.replace(" ", "")
    assert "--recipe-json" in source

def test_blender_verification_requires_embedded_character_textures() -> None:
    script = (
        Path(__file__).resolve().parents[1] / "scripts" / "verify_blender_assets.py"
    )
    source = script.read_text(encoding="utf-8")
    assert "def verify_character_textures" in source
    assert 'gltf.get("images", [])' in source
    assert 'gltf.get("textures", [])' in source
    assert "textured_materials" in source


def test_blender_verifier_supports_foundry_v3_and_preserves_legacy_checks() -> None:
    script = (
        Path(__file__).resolve().parents[1] / "scripts" / "verify_blender_assets.py"
    )
    source = script.read_text(encoding="utf-8")
    assert 'generator_path == "blender_foundry_v3"' in source
    assert "passed_body_connectivity" in source
    assert 'verify_character_textures(gltf, "male character")' in source
    assert 'verify_character_textures(female_gltf, "female character")' in source
