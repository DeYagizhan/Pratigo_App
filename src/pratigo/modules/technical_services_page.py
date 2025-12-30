"""Module config wrapper for the Technical Services section."""

from pratigo.core.module_registry import get_module_spec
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
        """Configure the Technical Services module page."""
        super().__init__(
            db=db,
            module_spec=get_module_spec("technical_services"),
            go_back_callback=go_back_callback,
            audio=audio,
            open_settings_callback=open_settings_callback,
            open_profile_callback=open_profile_callback,
            get_avatar_path=get_avatar_path,
            go_home_callback=go_home_callback,
            parent=parent,
        )

