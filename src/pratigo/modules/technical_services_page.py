from pathlib import Path
from pratigo.modules.module_page_base import BaseModulePage


class TechnicalServicesPage(BaseModulePage):
    """
    Technical Services module config.
    """

    def __init__(
        self,
        db,
        go_back_callback,
        audio=None,
        open_settings_callback=None,
        open_profile_callback=None,
        get_avatar_path=None,
        go_home_callback=None,
        parent=None,
    ):
        super().__init__(
            db=db,
            module_key="technical_services",
            module_display_name="Technical Services",
            subtitle_text=(
                "Practice English for home and auto technical problems through levels.\n"
                "First, learn key terms, then test yourself with questions."
            ),
            go_back_callback=go_back_callback,
            audio=audio,
            open_settings_callback=open_settings_callback,
            open_profile_callback=open_profile_callback,
            get_avatar_path=get_avatar_path,
            go_home_callback=go_home_callback,
            parent=parent,
        )

        base = Path(__file__).resolve().parents[1]
        _ = base / "assets" / "backgrounds" / "technical_bg.png"
