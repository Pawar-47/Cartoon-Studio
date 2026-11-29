"""Publish the Blender-generated character review pack into the repository.

CI writes the generated images and measurements into ``build/``. Actions
artifacts are not reachable from the owner's device, so the same files are
copied into ``docs/review-pack/`` where the project's Files view, the browser
preview and any review chat can open them directly. The files are generated
output; they are published for the owner's visual acceptance and never edited
by hand.
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

# Turnaround and close-up views every published pack must carry.
CORE_VIEWS = (
    "turnaround-front.png",
    "turnaround-side.png",
    "turnaround-back.png",
    "turnaround-three-quarter.png",
    "face-front.png",
    "face-three-quarter.png",
    "hands-closeup.png",
    "feet-closeup.png",
)
# Measurements generated next to the asset rather than inside review/.
ASSET_DIAGNOSTICS = ("integrity.json", "pose-battery.json")
# Index written by the factory inside review/.
REVIEW_INDEX = "review-pack.json"
CONTACT_SHEET = "contact-sheet.png"
# (verify_blender_assets output directory, published folder name).
SOURCES = (("character", "male"), ("character-female", "female"))


def publish(source_dir: Path, destination_dir: Path) -> list[str]:
    """Copy every available generated review file; return the published paths."""
    published: list[str] = []
    for source_name, slug in SOURCES:
        asset_dir = source_dir / source_name
        review_dir = asset_dir / "review"
        if not asset_dir.is_dir():
            continue
        target = destination_dir / slug
        target.mkdir(parents=True, exist_ok=True)
        for name in CORE_VIEWS + (CONTACT_SHEET,):
            source = review_dir / name
            if source.is_file():
                shutil.copy2(source, target / name)
                published.append(f"{slug}/{name}")
        if (review_dir / REVIEW_INDEX).is_file():
            shutil.copy2(review_dir / REVIEW_INDEX, target / REVIEW_INDEX)
            published.append(f"{slug}/{REVIEW_INDEX}")
        for name in ASSET_DIAGNOSTICS:
            source = asset_dir / name
            if source.is_file():
                shutil.copy2(source, target / name)
                published.append(f"{slug}/{name}")
    return published


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Publish the generated Blender character review pack."
    )
    parser.add_argument(
        "--source", type=Path, default=Path("build/blender-assets"),
        help="Directory written by scripts/verify_blender_assets.py.",
    )
    parser.add_argument(
        "--destination", type=Path, default=Path("docs/review-pack"),
        help="In-repository directory the owner reviews.",
    )
    arguments = parser.parse_args(argv)
    published = publish(arguments.source, arguments.destination)
    if not published:
        print(
            "No generated review pack was found in "
            f"{arguments.source}; the repository copy was left unchanged."
        )
        return 0
    print(json.dumps({"published": published}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
