from pratigo.modules.module_page_base import BaseModulePage
from pathlib import Path



class TechnicalServicesPage(BaseModulePage):
    """
    Technical Services module config:
    - Uses the same Pattern-Based template as Medical/Law
    - module_key must match DB + progress key: technical_services
    """

    def __init__(self, db, go_back_callback, audio=None, parent=None):
        super().__init__(
            db=db,
            module_key="technical_services",
            module_display_name="Technical Services",
            subtitle_text=(
                "Practice English for home and auto technical problems through levels.\n"
                "First, learn key terms, then test yourself with questions."
            ),
            go_back_callback=go_back_callback,
            audio=audio,   # ✅ NEW
            parent=parent,
        )
        
        
        # ✅ Background wallpaper (Technical Services)
        base = Path(__file__).resolve().parents[1]  # .../src/pratigo
        bg_path = base / "assets" / "backgrounds" / "technical_bg.png"
