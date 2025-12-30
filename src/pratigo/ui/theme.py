"""Application-wide Qt stylesheet builder."""

from __future__ import annotations

TEXT = "#1f1f1f"
MUTED = "rgba(31,31,31,160)"

MODULE_BG_RGB = {
    "law": (255, 233, 221),
    "medical": (197, 246, 227),
    "technical_services": (238, 222, 251),
}
DEFAULT_BG_RGB = (245, 240, 230)


def module_bg_rgb(module_key: str) -> tuple[int, int, int]:
    """Return the module background RGB values."""
    return MODULE_BG_RGB.get(module_key, DEFAULT_BG_RGB)


def module_tint_rgba(module_key: str, alpha: int) -> str:
    """Return a tinted RGBA string using the module background color."""
    r, g, b = module_bg_rgb(module_key)
    a = max(0, min(255, int(alpha)))
    return f"rgba({r}, {g}, {b}, {a})"


def module_accent_color(module_key: str) -> str:
    """Return a darker accent color derived from the module background."""
    r, g, b = module_bg_rgb(module_key)
    def darken(value: int) -> int:
        return max(0, min(255, int(value * 0.45)))
    return f"rgb({darken(r)}, {darken(g)}, {darken(b)})"


def get_app_stylesheet() -> str:
    """Return the full QSS stylesheet string for the app."""
    # Card (glass)
    CARD_BG = "rgba(255,255,255,200)"
    CARD_BORDER = "rgba(0,0,0,28)"

    # Buttons (3D / embossed look)
    BTN_BG = "rgba(255,255,255,230)"
    BTN_BG_HOVER = "rgba(255,255,255,245)"
    BTN_BG_PRESSED = "rgba(240,240,240,255)"

    BTN_BORDER = "rgba(0,0,0,55)"
    BTN_SHADOW_DARK = "rgba(0,0,0,28)"
    BTN_HIGHLIGHT = "rgba(255,255,255,200)"

    # Module page background colors (your exact values)
    # Use alpha 255 for Qt consistency.
    LAW_BG = "rgba(255, 233, 221, 255)"
    MED_BG = "rgba(197, 246, 227, 255)"
    TECH_BG = "rgba(238, 222, 251, 255)"

    # Default background for screens that are NOT module colored (main menu, profile, settings etc.)
    DEFAULT_BG = "rgba(245, 240, 230, 255)"

    return f"""
    /* --------------------
       GLOBAL BASE
       -------------------- */

    /* IMPORTANT:
       Use background-color (not background) for stability.
       Keep global background, but allow module roots to override.
    */
    QWidget {{
        color: {TEXT};
        background-color: {DEFAULT_BG};
        font-size: 14px;
    }}

    QLabel {{
        background-color: transparent;
    }}

    /* --------------------
       MODULE BACKGROUNDS
       These MUST win over QWidget default.
       -------------------- */

    QWidget#ModuleRoot_law,
    QWidget#QuestionsRoot_law {{
        background-color: {LAW_BG};
    }}
    QWidget#ModuleRoot_medical,
    QWidget#QuestionsRoot_medical {{
        background-color: {MED_BG};
    }}
    QWidget#ModuleRoot_technical_services,
    QWidget#QuestionsRoot_technical_services {{
        background-color: {TECH_BG};
    }}

    /* --------------------
       TOP BAR
       -------------------- */

    QPushButton#TopBarCenter {{
        background-color: transparent;
        border: none;
        font-size: 18px;
        font-weight: 900;
        padding: 6px 10px;
    }}

    QPushButton#TopBarBack,
    QPushButton#TopBarAvatar,
    QPushButton#TopBarSettings {{
        background-color: {BTN_BG};
        border: 1px solid {BTN_BORDER};
        border-radius: 18px;

        /* Emboss illusion (top highlight + bottom shadow) */
        padding: 0px 10px;
    }}

    QPushButton#TopBarBack:hover,
    QPushButton#TopBarAvatar:hover,
    QPushButton#TopBarSettings:hover {{
        background-color: {BTN_BG_HOVER};
    }}

    QPushButton#TopBarBack:pressed,
    QPushButton#TopBarAvatar:pressed,
    QPushButton#TopBarSettings:pressed {{
        background-color: {BTN_BG_PRESSED};
        padding-top: 2px;   /* pressed illusion */
        padding-left: 2px;
    }}

    /* --------------------
       BUTTONS (GLOBAL)
       -------------------- */

    QPushButton {{
        background-color: {BTN_BG};
        border: 1px solid {BTN_BORDER};
        border-radius: 22px;
        padding: 12px 16px;
        font-weight: 800;

        /* Emboss illusion */
        /* Qt QSS doesn't support box-shadow,
           so we mimic depth with borders & gradients.
        */
    }}

    QPushButton:hover {{
        background-color: {BTN_BG_HOVER};
    }}

    QPushButton:pressed {{
        background-color: {BTN_BG_PRESSED};
        padding-top: 14px;   /* slight down feel */
        padding-left: 18px;
    }}

    QPushButton:disabled {{
        color: rgba(31,31,31,120);
        background-color: rgba(255,255,255,160);
        border: 1px solid rgba(0,0,0,25);
    }}

    /* --------------------
       MAIN MENU SECONDARY BUTTONS
       -------------------- */

    QPushButton#MainMenuSecondary {{
        background-color: #F7D58B;
        color: #4A2F1C;
        border: 2px solid rgba(0,0,0,40);
        border-radius: 22px;
        padding: 10px 16px;
        font-weight: 900;
    }}

    QPushButton#MainMenuSecondary:hover {{
        background-color: #FBE2A6;
    }}

    QPushButton#MainMenuSecondary:pressed {{
        background-color: #E9BE6E;
        padding-top: 12px;
        padding-left: 18px;
    }}

    QPushButton#MainMenuSecondary:disabled {{
        color: rgba(74,47,28,120);
        background-color: rgba(247,213,139,120);
        border: 2px solid rgba(0,0,0,20);
    }}

    /* --------------------
       INPUTS
       -------------------- */

    QLineEdit {{
        background-color: rgba(255,255,255,230);
        border: 1px solid rgba(0,0,0,35);
        border-radius: 18px;
        padding: 10px 14px;
        selection-background-color: rgba(90, 140, 255, 120);
        font-weight: 600;
    }}

    /* --------------------
       CARDS
       QWidget with property class="Card"
       -------------------- */

    QWidget[class~="Card"] {{
        background-color: {CARD_BG};
        border: 1px solid {CARD_BORDER};
        border-radius: 26px;
    }}

    /* --------------------
       PROGRESS BAR
       -------------------- */

    QProgressBar {{
        border: 1px solid rgba(0,0,0,25);
        background-color: rgba(255,255,255,160);
        border-radius: 10px;
        text-align: center;
    }}
    QProgressBar::chunk {{
        border-radius: 10px;
        background-color: rgba(120, 170, 255, 200);
    }}
    """
