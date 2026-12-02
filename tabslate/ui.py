"""3D Viewport header button for TabSlate (launches Cinema Slate click-and-drag overlay)."""

from .operators import get_prefs


def draw_header_button(self, context):
    prefs = get_prefs(context)
    if prefs is not None and not prefs.show_header_popover:
        return
    self.layout.operator(
        "tabslate.drag_organizer",
        text="",
        icon="COLLAPSEMENU",
    )
