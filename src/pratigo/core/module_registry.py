"""Central registry for module metadata and asset names."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class ModuleSpec:
    """Static metadata for a learning module."""

    key: str
    display_name: str
    subtitle: str
    background_image: str
    mascot_skin: str
    learn_text_image: str
    questions_text_image: str
    main_menu_button_image: str
    profile_header_image: str


_MODULE_SPECS = [
    ModuleSpec(
        key="medical",
        display_name="Medical",
        subtitle=(
            "Practice medical English through levels.\n"
            "First, learn key terms, then test yourself with questions."
        ),
        background_image="medical_bg.png",
        mascot_skin="medical_skin.png",
        learn_text_image="medical_learn_text.png",
        questions_text_image="medical_questions_text.png",
        main_menu_button_image="medical_button.png",
        profile_header_image="medical_image.png",
    ),
    ModuleSpec(
        key="law",
        display_name="Law",
        subtitle=(
            "Practice legal English through levels.\n"
            "First, learn key terms, then test yourself with questions."
        ),
        background_image="law_bg.png",
        mascot_skin="law_skin.png",
        learn_text_image="law_learn_text.png",
        questions_text_image="law_questions_text.png",
        main_menu_button_image="law_button.png",
        profile_header_image="law_image.png",
    ),
    ModuleSpec(
        key="technical_services",
        display_name="Technical Services",
        subtitle=(
            "Practice English for home and auto technical problems through levels.\n"
            "First, learn key terms, then test yourself with questions."
        ),
        background_image="technical_bg.png",
        mascot_skin="technical_services_skin.png",
        learn_text_image="technical_services_learn_text.png",
        questions_text_image="technical_services_questions_text.png",
        main_menu_button_image="technical_services_button.png",
        profile_header_image="technical_services_image.png",
    ),
]

MODULE_SPECS = {spec.key: spec for spec in _MODULE_SPECS}


def iter_module_specs() -> Iterable[ModuleSpec]:
    """Return module specs in display order."""
    return list(_MODULE_SPECS)


def get_module_spec(key: str) -> ModuleSpec:
    """Return the module spec for a key or raise KeyError."""
    return MODULE_SPECS[key]
