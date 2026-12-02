"""Core N-panel discovery, topological sorting, reordering, renaming, and hiding engine for TabSlate."""

_ORIG_STATE = {}  # panel_cls -> {"category": str, "has_own_poll": bool, "poll": Any}


def _iter_panel_subclasses(root_cls):
    """Recursively yield all subclasses of `root_cls`."""
    for sub in root_cls.__subclasses__():
        yield sub
        yield from _iter_panel_subclasses(sub)


def _record_original_state(cls):
    """Capture a panel's original bl_category and poll attribute once."""
    if cls in _ORIG_STATE:
        return
    orig_cat = str(getattr(cls, "bl_category", "") or "").strip() or "Misc"
    has_own_poll = "poll" in cls.__dict__
    orig_poll = cls.__dict__.get("poll") if has_own_poll else None
    _ORIG_STATE[cls] = {
        "category": orig_cat,
        "has_own_poll": has_own_poll,
        "poll": orig_poll,
    }


def get_original_category(cls):
    _record_original_state(cls)
    return _ORIG_STATE[cls]["category"]


def discover_addon_panels():
    """Return registered add-on VIEW_3D UI panels (excluding Blender built-in bl_ui panels)."""
    import bpy  # type: ignore

    found = []
    seen = set()
    for cls in _iter_panel_subclasses(bpy.types.Panel):
        if cls in seen:
            continue
        seen.add(cls)
        if not getattr(cls, "is_registered", False):
            continue
        if getattr(cls, "bl_space_type", "") != "VIEW_3D":
            continue
        if getattr(cls, "bl_region_type", "") != "UI":
            continue
        mod = str(getattr(cls, "__module__", "") or "")
        if mod.startswith("bl_ui.") or mod == "bl_ui":
            continue
        _record_original_state(cls)
        found.append(cls)
    return found


def scan_tabs(cfg):
    """Return (ordered_tabs, panel_counts) merging saved order with live discovered tabs."""
    panels = discover_addon_panels()
    counts = {}
    for cls in panels:
        orig_cat = get_original_category(cls)
        counts[orig_cat] = counts.get(orig_cat, 0) + 1

    saved_order = [str(x) for x in (cfg.get("order") or []) if str(x) in counts]
    seen = set(saved_order)
    for cat in counts:
        if cat not in seen:
            saved_order.append(cat)
            seen.add(cat)
    return saved_order, counts


def get_hide_header_tabs():
    """Return set of original tab names that currently have a HIDE_HEADER panel."""
    hide_tabs = set()
    for cls in discover_addon_panels():
        opts = getattr(cls, "bl_options", set()) or set()
        if "HIDE_HEADER" in opts:
            hide_tabs.add(get_original_category(cls))
    return hide_tabs


def _topo_sort_panels(panels):
    """Sort panels so bl_parent_id parents precede children, preserving bl_order."""
    id_map = {}
    for idx, cls in enumerate(panels):
        bl_id = str(getattr(cls, "bl_idname", "") or cls.__name__)
        id_map[bl_id] = cls

    ordered = []
    visited = set()
    orig_index = {cls: i for i, cls in enumerate(panels)}

    def _visit(cls):
        if cls in visited:
            return
        visited.add(cls)
        parent_id = str(getattr(cls, "bl_parent_id", "") or "").strip()
        if parent_id and parent_id in id_map and id_map[parent_id] is not cls:
            _visit(id_map[parent_id])
        ordered.append(cls)

    for cls in sorted(panels, key=lambda c: (getattr(c, "bl_order", 0), orig_index[c])):
        _visit(cls)
    return ordered


def _hidden_poll(cls, context):
    return False


def _restore_poll(cls):
    state = _ORIG_STATE.get(cls)
    if not state:
        return
    if state["has_own_poll"]:
        cls.poll = state["poll"]
    elif "poll" in cls.__dict__:
        try:
            delattr(cls, "poll")
        except Exception:
            pass


def _tag_redraw_view3d():
    try:
        import bpy  # type: ignore

        wm = getattr(bpy.context, "window_manager", None)
        if wm is None:
            return
        for win in wm.windows:
            scr = getattr(win, "screen", None)
            if scr is None:
                continue
            for area in scr.areas:
                if area.type == "VIEW_3D":
                    area.tag_redraw()
    except Exception:
        pass


def apply_layout(cfg):
    """Re-register managed VIEW_3D UI panels in saved order with hide rules."""
    import bpy  # type: ignore

    panels = discover_addon_panels()
    if not panels:
        return 0, 0

    ordered_tabs, _counts = scan_tabs(cfg)
    hidden_set = set(cfg.get("hidden") or [])

    by_orig = {}
    for cls in panels:
        by_orig.setdefault(get_original_category(cls), []).append(cls)

    target_sequence = []
    for orig_cat in ordered_tabs:
        tab_panels = by_orig.get(orig_cat)
        if not tab_panels:
            continue
        is_hidden = orig_cat in hidden_set
        for cls in _topo_sort_panels(tab_panels):
            target_sequence.append((cls, orig_cat, is_hidden))

    # Unregister in reverse order (children before parents)
    for cls, _orig_cat, _is_hidden in reversed(target_sequence):
        if getattr(cls, "is_registered", False):
            try:
                bpy.utils.unregister_class(cls)
            except Exception:
                pass

    # Update bl_category & poll, then re-register in forward order (parents before children)
    registered_count = 0
    for cls, orig_cat, is_hidden in target_sequence:
        try:
            cls.bl_category = orig_cat
            if is_hidden:
                cls.poll = classmethod(_hidden_poll)
            else:
                _restore_poll(cls)
            bpy.utils.register_class(cls)
            registered_count += 1
        except Exception:
            pass

    _tag_redraw_view3d()
    return len(ordered_tabs), registered_count


def restore_defaults(cfg):
    """Clear saved TabSlate overrides and restore all managed panels to original state."""
    import bpy  # type: ignore

    panels = discover_addon_panels()
    cfg["order"] = []
    cfg["hidden"] = []

    all_managed = _topo_sort_panels(list(set(panels) | set(_ORIG_STATE.keys())))
    for cls in reversed(all_managed):
        if getattr(cls, "is_registered", False):
            try:
                bpy.utils.unregister_class(cls)
            except Exception:
                pass

    restored = 0
    for cls in all_managed:
        state = _ORIG_STATE.get(cls)
        if not state:
            continue
        try:
            cls.bl_category = state["category"]
            _restore_poll(cls)
            bpy.utils.register_class(cls)
            restored += 1
        except Exception:
            pass

    _tag_redraw_view3d()
    return restored
