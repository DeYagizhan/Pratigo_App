"""Resolve question image paths based on question type and index."""

from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ImageRule:
    """Image range rule for a question type."""
    start: int  # inclusive
    count: int  # how many images for this type


# Your fixed mapping (1..17)
RULES = {
    "mcq": ImageRule(start=1, count=6),
    "fill_blank": ImageRule(start=7, count=2),
    "word_bank_gap": ImageRule(start=9, count=2),
    "dialogue_mcq": ImageRule(start=11, count=4),
    "tf": ImageRule(start=15, count=3),
}


def resolve_question_image_path(
    assets_dir: Path,
    module_key: str,
    level: int,
    question_type: str,
    index_within_type: int,
) -> Path | None:
    """
    Returns image path for a question, or None if not found / out of range.

    index_within_type: 0-based (0 = first question of that type in this level)
    """
    rule = RULES.get(question_type)
    if not rule:
        return None

    if index_within_type < 0 or index_within_type >= rule.count:
        return None

    image_number = rule.start + index_within_type  # 1..17
    img_path = (
        assets_dir
        / "question_images"
        / module_key
        / str(level)
        / f"{image_number}.png"
    )

    return img_path if img_path.exists() else None
