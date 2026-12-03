"""TabSlate — Lightweight Click-and-Drag N-Panel Tab Organizer for Blender (4.2 LTS - 5.3+)."""

bl_info = {
    "name": "TabSlate",
    "author": "Kris Pruekvimolphan",
    "version": (1, 0, 2),
    "blender": (4, 2, 0),
    "location": "3D Viewport Header > TabSlate Drag Organizer & Preferences",
    "description": "Click-and-drag N-panel tab organizer with persistent ordering and hide/show",
    "category": "Interface",
}

import importlib
import bpy  # type: ignore
from bpy.app.handlers import persistent  # type: ignore

if "engine" in locals():
    importlib.reload(config)
    importlib.reload(engine)
    importlib.reload(updater)
    importlib.reload(icons)
    importlib.reload(preferences)
    importlib.reload(operators)
    importlib.reload(overlay)
    importlib.reload(ui)
else:
    from . import config, engine, icons, operators, overlay, preferences, ui, updater

_CLASSES = (
    preferences.TabSlateItem,
    preferences.TABSLATE_UL_tabs,
    preferences.TabSlatePreferences,
    operators.TABSLATE_OT_scan,
    operators.TABSLATE_OT_apply,
    operators.TABSLATE_OT_restore,
    operators.TABSLATE_OT_move_tab,
    operators.TABSLATE_OT_pin_top,
    operators.TABSLATE_OT_sort_alpha,
    operators.TABSLATE_OT_toggle_hide,
    operators.TABSLATE_OT_open_prefs,
    operators.TABSLATE_OT_check_updates,
    overlay.TABSLATE_OT_drag_organizer,
)


def _apply_saved_layout_timer():
    try:
        cfg = config.load_config()
        ordered_tabs, counts = engine.scan_tabs(cfg)
        prefs = operators.get_prefs()
        if prefs is not None:
            prefs.sync_from_config(cfg, ordered_tabs, counts)
        if cfg.get("auto_apply", True) and (cfg.get("order") or cfg.get("hidden")):
            engine.apply_layout(cfg)
    except Exception:
        pass
    return None


@persistent
def _on_load_post(_dummy):
    bpy.app.timers.register(_apply_saved_layout_timer, first_interval=0.4)


def register():
    icons.register()
    for cls in _CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.VIEW3D_HT_header.append(ui.draw_header_button)
    if _on_load_post not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_on_load_post)
    bpy.app.timers.register(_apply_saved_layout_timer, first_interval=0.8)


def unregister():
    if _on_load_post in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_on_load_post)
    try:
        bpy.types.VIEW3D_HT_header.remove(ui.draw_header_button)
    except Exception:
        pass
    for cls in reversed(_CLASSES):
        try:
            bpy.utils.unregister_class(cls)
        except Exception:
            pass
    icons.unregister()
