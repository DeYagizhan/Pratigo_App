from pratigo.modules.module_page_base import BaseModulePage
from pathlib import Path


class LawPage(BaseModulePage):
    """
    Law module config:
    - Uses the same Pattern-Based template as other modules
    """

    def __init__(self, db, go_back_callback, audio=None, parent=None):
        super().__init__(
            db=db,
            module_key="law",
            module_display_name="Law",
            subtitle_text=(
                "Practice legal English through levels.\n"
                "First, learn key terms, then test yourself with questions."
            ),
            go_back_callback=go_back_callback,
            audio=audio,   # ✅ NEW
            parent=parent,
        )
        
        
        # ✅ Background wallpaper (Law)
        base = Path(__file__).resolve().parents[1]  # .../src/pratigo
        bg_path = base / "assets" / "backgrounds" / "law_bg.png"
