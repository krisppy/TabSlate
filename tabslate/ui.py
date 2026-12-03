"""3D Viewport header button for TabSlate (launches Cinema Slate click-and-drag overlay)."""

from . import icons
from .operators import get_prefs


def draw_header_button(self, context):
    prefs = get_prefs(context)
    if prefs is not None and not prefs.show_header_popover:
        return
    icon_id = icons.get_icon_id("tabslate_menu")
    if icon_id:
        self.layout.operator("tabslate.drag_organizer", text="", icon_value=icon_id)
    else:
        self.layout.operator("tabslate.drag_organizer", text="", icon="COLLAPSEMENU")
