"""Operators for scanning, reordering, hiding, and restoring N-panel tabs."""

import bpy  # type: ignore
from bpy.props import EnumProperty, IntProperty  # type: ignore

from . import config, engine, updater


def get_prefs(context=None):
    ctx = context or bpy.context
    addon = ctx.preferences.addons.get(__package__)
    return addon.preferences if addon else None


def _save_and_apply(prefs):
    cfg = prefs.to_config()
    config.save_config(cfg)
    return engine.apply_layout(cfg)


class TABSLATE_OT_scan(bpy.types.Operator):
    bl_idname = "tabslate.scan"
    bl_label = "Scan N-Panel Tabs"
    bl_description = "Discover all active 3D Viewport add-on N-panel tabs"

    def execute(self, context):
        prefs = get_prefs(context)
        if prefs is None:
            return {"CANCELLED"}
        cfg = config.load_config()
        ordered_tabs, counts = engine.scan_tabs(cfg)
        prefs.sync_from_config(cfg, ordered_tabs, counts)
        self.report({"INFO"}, f"Found {len(ordered_tabs)} add-on tab(s)")
        return {"FINISHED"}


class TABSLATE_OT_apply(bpy.types.Operator):
    bl_idname = "tabslate.apply"
    bl_label = "Apply Tab Order"
    bl_description = "Apply current tab order and visibility to the 3D Viewport N-panel"

    def execute(self, context):
        prefs = get_prefs(context)
        if prefs is None:
            return {"CANCELLED"}
        if not prefs.tabs:
            cfg = config.load_config()
            ordered_tabs, counts = engine.scan_tabs(cfg)
            prefs.sync_from_config(cfg, ordered_tabs, counts)
        tab_cnt, panel_cnt = _save_and_apply(prefs)
        self.report({"INFO"}, f"Applied {tab_cnt} tab(s) ({panel_cnt} panel(s))")
        return {"FINISHED"}


class TABSLATE_OT_restore(bpy.types.Operator):
    bl_idname = "tabslate.restore"
    bl_label = "Restore Defaults"
    bl_description = "Clear all TabSlate hidden flags and ordering overrides"

    def execute(self, context):
        cfg = config.load_config()
        restored = engine.restore_defaults(cfg)
        config.save_config(cfg)
        prefs = get_prefs(context)
        if prefs is not None:
            ordered_tabs, counts = engine.scan_tabs(cfg)
            prefs.sync_from_config(cfg, ordered_tabs, counts)
        self.report({"INFO"}, f"Restored {restored} panel(s) to default tabs")
        return {"FINISHED"}


class TABSLATE_OT_move_tab(bpy.types.Operator):
    bl_idname = "tabslate.move_tab"
    bl_label = "Move Tab"
    bl_description = "Move the selected tab up or down in the N-panel"

    direction: EnumProperty(
        items=[("UP", "Up", ""), ("DOWN", "Down", "")],
        default="UP",
    )
    index: IntProperty(default=-1)

    def execute(self, context):
        prefs = get_prefs(context)
        if prefs is None or len(prefs.tabs) < 2:
            return {"CANCELLED"}
        idx = self.index if self.index >= 0 else prefs.active_tab_index
        if not (0 <= idx < len(prefs.tabs)):
            return {"CANCELLED"}
        target = idx - 1 if self.direction == "UP" else idx + 1
        if not (0 <= target < len(prefs.tabs)):
            return {"CANCELLED"}
        prefs.tabs.move(idx, target)
        prefs.active_tab_index = target
        _save_and_apply(prefs)
        return {"FINISHED"}


class TABSLATE_OT_pin_top(bpy.types.Operator):
    bl_idname = "tabslate.pin_top"
    bl_label = "Pin to Top"
    bl_description = "Move the selected tab to the very top of the N-panel"

    def execute(self, context):
        prefs = get_prefs(context)
        if prefs is None or not prefs.tabs:
            return {"CANCELLED"}
        idx = prefs.active_tab_index
        if not (0 < idx < len(prefs.tabs)):
            return {"CANCELLED"}
        prefs.tabs.move(idx, 0)
        prefs.active_tab_index = 0
        _save_and_apply(prefs)
        return {"FINISHED"}


class TABSLATE_OT_sort_alpha(bpy.types.Operator):
    bl_idname = "tabslate.sort_alpha"
    bl_label = "Sort A–Z"
    bl_description = "Sort all N-panel tabs alphabetically"

    def execute(self, context):
        prefs = get_prefs(context)
        if prefs is None or len(prefs.tabs) < 2:
            return {"CANCELLED"}
        items = [
            {
                "orig_name": it.orig_name,
                "hidden": it.hidden,
                "panel_count": it.panel_count,
            }
            for it in prefs.tabs
        ]
        items.sort(key=lambda d: d["orig_name"].lower())
        prefs.tabs.clear()
        for d in items:
            it = prefs.tabs.add()
            it.orig_name = d["orig_name"]
            it.hidden = d["hidden"]
            it.panel_count = d["panel_count"]
        prefs.active_tab_index = 0
        _save_and_apply(prefs)
        return {"FINISHED"}


class TABSLATE_OT_toggle_hide(bpy.types.Operator):
    bl_idname = "tabslate.toggle_hide"
    bl_label = "Toggle Hide Tab"
    bl_description = "Show or hide this tab in the 3D Viewport N-panel"

    index: IntProperty(default=0)

    def execute(self, context):
        prefs = get_prefs(context)
        if prefs is None or not (0 <= self.index < len(prefs.tabs)):
            return {"CANCELLED"}
        prefs.tabs[self.index].hidden = not prefs.tabs[self.index].hidden
        _save_and_apply(prefs)
        return {"FINISHED"}


class TABSLATE_OT_open_prefs(bpy.types.Operator):
    bl_idname = "tabslate.open_prefs"
    bl_label = "TabSlate Preferences"
    bl_description = "Open TabSlate Preferences"

    def execute(self, context):
        bpy.ops.screen.userpref_show("INVOKE_DEFAULT")
        context.preferences.active_section = "ADDONS"
        bpy.ops.preferences.addon_show(module=__package__)
        return {"FINISHED"}


class TABSLATE_OT_check_updates(bpy.types.Operator):
    bl_idname = "tabslate.check_updates"
    bl_label = "Check Updates"
    bl_description = "Check GitHub Releases for a newer version of TabSlate"

    def execute(self, context):
        updater.check_for_updates_async(force=True)
        self.report({"INFO"}, "Checking GitHub Releases...")
        return {"FINISHED"}
