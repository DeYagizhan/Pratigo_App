from pratigo.modules.module_page_base import BaseModulePage
from pathlib import Path



class MedicalPage(BaseModulePage):
    """
    Medical module config:
    - Uses BaseModulePage template
    - Injects module key + texts
    """

    def __init__(self, db, go_back_callback, audio=None, parent=None):
        super().__init__(
            db=db,
            module_key="medical",
            module_display_name="Medical",
            subtitle_text=(
                "Practice medical English through levels.\n"
                "First, learn key terms, then test yourself with questions."
            ),
            go_back_callback=go_back_callback,
            audio=audio,   # ✅ NEW
            parent=parent,
            
        )

        # ✅ Background wallpaper (Medical)
        base = Path(__file__).resolve().parents[1]  # .../src/pratigo
        bg_path = base / "assets" / "backgrounds" / "medical_bg.png"
       
    
