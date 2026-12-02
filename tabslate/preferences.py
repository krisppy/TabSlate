"""AddonPreferences and UIList for TabSlate."""

import bpy  # type: ignore
from bpy.props import BoolProperty, CollectionProperty, IntProperty, StringProperty  # type: ignore

from . import updater


class TabSlateItem(bpy.types.PropertyGroup):
    """Single N-panel tab entry managed by TabSlate."""

    orig_name: StringProperty(name="Tab", default="")
    hidden: BoolProperty(
        name="Hide",
        description="Hide this tab from the 3D Viewport N-panel without disabling its add-on",
        default=False,
    )
    panel_count: IntProperty(name="Panels", default=1)


class TABSLATE_UL_tabs(bpy.types.UIList):
    """Custom list row for reordering and hiding N-panel tabs."""

    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index=0):
        row = layout.row(align=True)
        eye_icon = "HIDE_ON" if item.hidden else "HIDE_OFF"
        op_hide = row.operator("tabslate.toggle_hide", text="", icon=eye_icon, emboss=False)
        op_hide.index = index
        row.label(text=f"{item.orig_name} ({item.panel_count})")


class TabSlatePreferences(bpy.types.AddonPreferences):
    """TabSlate Add-on Preferences."""

    bl_idname = __package__

    tabs: CollectionProperty(type=TabSlateItem)
    active_tab_index: IntProperty(default=0)
    auto_apply: BoolProperty(
        name="Auto-Apply Saved Order on Startup",
        description="Automatically apply your saved N-panel order and hidden tabs after Blender starts",
        default=True,
    )
    show_header_popover: BoolProperty(
        name="Show 3D Viewport Header Button",
        description="Show the TabSlate click-and-drag button in the 3D Viewport header (zero N-panel clutter)",
        default=True,
    )

    def sync_from_config(self, cfg, ordered_tabs, counts):
        """Populate `self.tabs` from scanned tabs + config."""
        self.tabs.clear()
        hidden_set = set(cfg.get("hidden") or [])
        for orig in ordered_tabs:
            item = self.tabs.add()
            item.orig_name = orig
            item.hidden = orig in hidden_set
            item.panel_count = int(counts.get(orig, 1))
        self.auto_apply = bool(cfg.get("auto_apply", True))
        self.show_header_popover = bool(cfg.get("show_header_popover", True))
        if self.active_tab_index >= len(self.tabs):
            self.active_tab_index = max(0, len(self.tabs) - 1)

    def to_config(self):
        """Serialize current Preferences state into a config dict."""
        order = []
        hidden = []
        for item in self.tabs:
            orig = item.orig_name.strip()
            if not orig:
                continue
            order.append(orig)
            if item.hidden:
                hidden.append(orig)
        return {
            "order": order,
            "hidden": hidden,
            "auto_apply": bool(self.auto_apply),
            "show_header_popover": bool(self.show_header_popover),
        }

    def draw(self, context):
        layout = self.layout

        top = layout.row(align=True)
        top.operator("tabslate.scan", text="Scan Tabs", icon="FILE_REFRESH")
        top.operator("tabslate.apply", text="Apply Order", icon="CHECKMARK")
        top.operator("tabslate.restore", text="Restore Defaults", icon="LOOP_BACK")

        row = layout.row()
        row.template_list("TABSLATE_UL_tabs", "", self, "tabs", self, "active_tab_index", rows=8)

        side = row.column(align=True)
        op_up = side.operator("tabslate.move_tab", text="", icon="TRIA_UP")
        op_up.direction = "UP"
        op_dn = side.operator("tabslate.move_tab", text="", icon="TRIA_DOWN")
        op_dn.direction = "DOWN"
        side.separator()
        side.operator("tabslate.pin_top", text="", icon="PINNED")
        side.operator("tabslate.sort_alpha", text="", icon="SORTALPHA")

        layout.label(
            text="Tip: Click the TabSlate icon in the 3D Viewport header for live click-and-drag reordering.",
            icon="INFO",
        )

        opts = layout.box()
        opts.prop(self, "auto_apply")
        opts.prop(self, "show_header_popover")

        upd_box = layout.box()
        upd_row = upd_box.row(align=True)
        st = updater.get_state()
        if st.get("update_available"):
            upd_row.label(
                text=f"Update available: v{st['latest_version']} (current v{updater.get_current_version_str()})",
                icon="INFO",
            )
            op = upd_row.operator("wm.url_open", text="Open Release")
            op.url = st.get("latest_url") or updater.RELEASES_URL
        elif st.get("checking"):
            upd_row.label(text="Checking GitHub Releases...", icon="TIME")
        else:
            upd_row.label(
                text=f"TabSlate v{updater.get_current_version_str()} (up to date)"
                if st.get("checked") and not st.get("error")
                else f"TabSlate v{updater.get_current_version_str()}",
                icon="CHECKMARK" if st.get("checked") and not st.get("error") else "PREFERENCES",
            )
            upd_row.operator("tabslate.check_updates", text="Check Updates", icon="URL")
