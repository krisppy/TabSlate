"""Custom Cinema Slate header icon loader for TabSlate."""

import os
import bpy.utils.previews  # type: ignore

_pcoll = None


def register():
    global _pcoll
    unregister()
    pcoll = bpy.utils.previews.new()
    icons_dir = os.path.join(os.path.dirname(__file__), "icons")
    if os.path.isdir(icons_dir):
        for fn in sorted(os.listdir(icons_dir)):
            if fn.lower().endswith(".png"):
                key = os.path.splitext(fn)[0]
                pcoll.load(key, os.path.join(icons_dir, fn), "IMAGE")
    _pcoll = pcoll


def unregister():
    global _pcoll
    if _pcoll is not None:
        try:
            bpy.utils.previews.remove(_pcoll)
        except Exception:
            pass
        _pcoll = None


def get_icon_id(name):
    if _pcoll is None:
        return 0
    item = _pcoll.get(name)
    return int(item.icon_id) if item is not None else 0
