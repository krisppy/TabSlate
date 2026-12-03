"""Cinema Slate (gpu + blf) click-and-drag N-panel tab organizer overlay for TabSlate."""

import blf  # type: ignore
import bpy  # type: ignore
import gpu  # type: ignore
from gpu_extras.batch import batch_for_shader  # type: ignore

from . import config, engine

_SHADER = None


def _get_shader():
    global _SHADER
    if _SHADER is None:
        _SHADER = gpu.shader.from_builtin("UNIFORM_COLOR")
    return _SHADER


def _draw_rect(x, y, w, h, color):
    if w <= 0 or h <= 0:
        return
    gpu.state.blend_set("ALPHA")
    sh = _get_shader()
    verts = ((x, y), (x + w, y), (x + w, y + h), (x, y + h))
    batch = batch_for_shader(sh, "TRIS", {"pos": verts}, indices=((0, 1, 2), (0, 2, 3)))
    sh.bind()
    sh.uniform_float("color", color)
    batch.draw(sh)


def _draw_border(x, y, w, h, color, thickness=1.0):
    _draw_rect(x, y + h - thickness, w, thickness, color)
    _draw_rect(x, y, w, thickness, color)
    _draw_rect(x, y, thickness, h, color)
    _draw_rect(x + w - thickness, y, thickness, h, color)


def _draw_text(text, x, y, size, color):
    blf.size(0, int(size))
    blf.position(0, x, y, 0)
    blf.color(0, *color)
    blf.draw(0, text)


def _text_width(text, size):
    blf.size(0, int(size))
    w, _h = blf.dimensions(0, text)
    return w


class TABSLATE_OT_drag_organizer(bpy.types.Operator):
    """Open the Cinema Slate click-and-drag N-panel tab organizer."""

    bl_idname = "tabslate.drag_organizer"
    bl_label = "TabSlate Drag Organizer"
    bl_description = "Drag N-panel tabs to reorder them, toggle visibility, or reset"

    _handle = None
    _area = None
    _active_token = 0

    def _ui_scale(self, context):
        try:
            return max(0.85, float(context.preferences.system.ui_scale))
        except Exception:
            return 1.0

    def _reload_state(self, context):
        self._cfg = config.load_config()
        ordered, counts = engine.scan_tabs(self._cfg)
        self._tabs = list(ordered)
        self._counts = dict(counts)
        self._hidden = set(self._cfg.get("hidden") or [])
        self._top_tabs = engine.get_hide_header_tabs()

        addon = context.preferences.addons.get(__package__)
        if addon is not None:
            addon.preferences.sync_from_config(self._cfg, self._tabs, self._counts)

    def _save_and_apply(self, context):
        self._cfg["order"] = list(self._tabs)
        self._cfg["hidden"] = [t for t in self._tabs if t in self._hidden]
        config.save_config(self._cfg)
        engine.apply_layout(self._cfg)
        addon = context.preferences.addons.get(__package__)
        if addon is not None:
            addon.preferences.sync_from_config(self._cfg, self._tabs, self._counts)
        self._top_tabs = engine.get_hide_header_tabs()

    def _compute_layout(self, region, scale):
        card_w = int(round(270 * scale))
        row_h = int(round(26 * scale))
        hdr_h = int(round(36 * scale))
        ftr_h = int(round(24 * scale))
        pad = int(round(10 * scale))

        n_rows = max(1, len(self._tabs))
        max_body_h = max(row_h * 4, int(region.height - hdr_h - ftr_h - 90 * scale))
        body_h = min(n_rows * row_h, max_body_h)
        card_h = hdr_h + body_h + ftr_h

        n_panel_w = 0
        if self._area is not None:
            for r in self._area.regions:
                if r.type == "UI" and r.width > 1:
                    n_panel_w = r.width
                    break

        margin_r = int(round(14 * scale)) + n_panel_w
        if margin_r + card_w > region.width - 12:
            margin_r = max(12, region.width - card_w - 12)
        cx = max(12, region.width - card_w - margin_r)
        cy = max(16, int(region.height - card_h - 46 * scale))

        total_body_h = n_rows * row_h
        max_scroll = max(0, total_body_h - body_h)
        self._scroll_px = max(0, min(self._scroll_px, max_scroll))

        return {
            "x": cx,
            "y": cy,
            "w": card_w,
            "h": card_h,
            "hdr_h": hdr_h,
            "body_h": body_h,
            "ftr_h": ftr_h,
            "row_h": row_h,
            "pad": pad,
            "max_scroll": max_scroll,
        }

    def _hit_header_buttons(self, mx, my, lay, scale):
        cx, cy, cw, ch = lay["x"], lay["y"], lay["w"], lay["h"]
        hdr_y0 = cy + ch - lay["hdr_h"]
        btn_h = int(round(20 * scale))
        btn_y0 = hdr_y0 + (lay["hdr_h"] - btn_h) // 2
        if not (btn_y0 <= my <= btn_y0 + btn_h):
            return None

        close_w = int(round(22 * scale))
        rst_w = int(round(44 * scale))
        az_w = int(round(32 * scale))
        gap = int(round(4 * scale))
        pad = lay["pad"]

        close_x0 = cx + cw - pad - close_w
        rst_x0 = close_x0 - gap - rst_w
        az_x0 = rst_x0 - gap - az_w

        if close_x0 <= mx <= close_x0 + close_w:
            return "CLOSE"
        if rst_x0 <= mx <= rst_x0 + rst_w:
            return "RESET"
        if az_x0 <= mx <= az_x0 + az_w:
            return "SORT_AZ"
        return None

    def _hit_row(self, mx, my, lay, scale):
        cx, cy, cw = lay["x"], lay["y"], lay["w"]
        body_y0 = cy + lay["ftr_h"]
        body_y1 = body_y0 + lay["body_h"]
        if not (cx <= mx <= cx + cw and body_y0 <= my <= body_y1):
            return -1, False

        rel_from_top = (body_y1 - my) + self._scroll_px
        idx = int(rel_from_top // lay["row_h"])
        if not (0 <= idx < len(self._tabs)):
            return -1, False

        eye_w = int(round(34 * scale))
        eye_x0 = cx + cw - lay["pad"] - eye_w
        on_eye = mx >= eye_x0
        return idx, on_eye

    def _drop_index_from_y(self, my, lay):
        body_y1 = lay["y"] + lay["ftr_h"] + lay["body_h"]
        rel_from_top = (body_y1 - my) + self._scroll_px
        idx = int(round(rel_from_top / max(1, lay["row_h"])))
        return max(0, min(len(self._tabs), idx))

    def _draw_callback(self, context):
        region = context.region
        if region is None or (self._area is not None and context.area != self._area):
            return
        scale = self._ui_scale(context)
        lay = self._compute_layout(region, scale)
        cx, cy, cw, ch = lay["x"], lay["y"], lay["w"], lay["h"]
        pad = lay["pad"]

        gpu.state.blend_set("ALPHA")
        # Card background & border (Charcoal Slate)
        _draw_rect(cx, cy, cw, ch, (0.09, 0.11, 0.13, 0.96))
        _draw_border(cx, cy, cw, ch, (0.24, 0.28, 0.32, 1.0), 1.0)
        # 2px Warm Amber -> Electric Cyan top accent bar
        half_w = cw // 2
        _draw_rect(cx, cy + ch - 2, half_w, 2, (1.0, 0.59, 0.21, 1.0))
        _draw_rect(cx + half_w, cy + ch - 2, cw - half_w, 2, (0.27, 0.86, 0.92, 1.0))

        # Header
        hdr_y0 = cy + ch - lay["hdr_h"]
        _draw_rect(cx + 1, hdr_y0, cw - 2, lay["hdr_h"] - 2, (0.12, 0.15, 0.17, 0.98))
        _draw_text("TABSLATE", cx + pad, hdr_y0 + int(round(11 * scale)), 12 * scale, (0.90, 0.93, 0.95, 1.0))

        btn_h = int(round(20 * scale))
        btn_y0 = hdr_y0 + (lay["hdr_h"] - btn_h) // 2
        close_w = int(round(22 * scale))
        rst_w = int(round(44 * scale))
        az_w = int(round(32 * scale))
        gap = int(round(4 * scale))
        close_x0 = cx + cw - pad - close_w
        rst_x0 = close_x0 - gap - rst_w
        az_x0 = rst_x0 - gap - az_w

        for bx, bw, lbl, col in (
            (az_x0, az_w, "A-Z", (0.20, 0.25, 0.29, 1.0)),
            (rst_x0, rst_w, "Reset", (0.20, 0.25, 0.29, 1.0)),
            (close_x0, close_w, "X", (0.30, 0.16, 0.16, 1.0)),
        ):
            _draw_rect(bx, btn_y0, bw, btn_h, col)
            tw = _text_width(lbl, 10 * scale)
            _draw_text(lbl, bx + (bw - tw) * 0.5, btn_y0 + int(round(6 * scale)), 10 * scale, (0.90, 0.93, 0.95, 1.0))

        # Body rows (manual scissor-style clip)
        body_y0 = cy + lay["ftr_h"]
        body_y1 = body_y0 + lay["body_h"]
        row_h = lay["row_h"]

        for idx, tab in enumerate(self._tabs):
            ry1 = body_y1 - (idx * row_h) + self._scroll_px
            ry0 = ry1 - row_h
            if ry1 <= body_y0 + 2 or ry0 >= body_y1 - 2:
                continue

            is_dragged = self._dragging and idx == self._drag_idx
            is_hover = (not self._dragging) and idx == self._hover_idx
            is_hidden = tab in self._hidden

            if is_dragged:
                _draw_rect(cx + 4, ry0 + 1, cw - 8, row_h - 2, (0.27, 0.86, 0.92, 0.22))
            elif is_hover:
                _draw_rect(cx + 4, ry0 + 1, cw - 8, row_h - 2, (1.0, 1.0, 1.0, 0.06))

            text_y = ry0 + int(round(8 * scale))
            _draw_text("::", cx + pad, text_y, 11 * scale, (0.45, 0.52, 0.58, 1.0))

            name_col = (0.48, 0.53, 0.58, 1.0) if is_hidden else (0.90, 0.93, 0.95, 1.0)
            disp_tab = tab if len(tab) <= 20 else tab[:19] + "…"
            _draw_text(disp_tab, cx + pad + int(round(16 * scale)), text_y, 11 * scale, name_col)

            eye_w = int(round(32 * scale))
            eye_h = int(round(16 * scale))
            eye_x0 = cx + cw - pad - eye_w
            eye_y0 = ry0 + (row_h - eye_h) // 2

            if tab in self._top_tabs:
                top_w = int(round(28 * scale))
                top_x0 = eye_x0 - int(round(6 * scale)) - top_w
                _draw_rect(top_x0, eye_y0, top_w, eye_h, (1.0, 0.59, 0.21, 0.16))
                _draw_text("TOP", top_x0 + int(round(4 * scale)), text_y, 9 * scale, (1.0, 0.59, 0.21, 0.95))

            pill_bg = (0.18, 0.20, 0.22, 0.95) if is_hidden else (0.14, 0.34, 0.38, 0.95)
            pill_fg = (0.55, 0.60, 0.65, 1.0) if is_hidden else (0.27, 0.86, 0.92, 1.0)
            pill_txt = "OFF" if is_hidden else "ON"
            _draw_rect(eye_x0, eye_y0, eye_w, eye_h, pill_bg)
            ptw = _text_width(pill_txt, 9 * scale)
            _draw_text(pill_txt, eye_x0 + (eye_w - ptw) * 0.5, text_y, 9 * scale, pill_fg)

        # Drag insertion indicator line
        if self._dragging and self._drop_idx >= 0:
            line_y = body_y1 - (self._drop_idx * row_h) + self._scroll_px
            line_y = max(body_y0 + 1, min(body_y1 - 1, line_y))
            _draw_rect(cx + 6, line_y - 1, cw - 12, 2, (0.27, 0.86, 0.92, 1.0))

        # Footer
        _draw_rect(cx + 1, cy + 1, cw - 2, lay["ftr_h"] - 1, (0.07, 0.09, 0.11, 0.98))
        _draw_text(
            "Drag :: to reorder · Click ON/OFF to hide · Esc close",
            cx + pad,
            cy + int(round(7 * scale)),
            9.5 * scale,
            (0.58, 0.64, 0.70, 1.0),
        )
        gpu.state.blend_set("NONE")

    def _cleanup(self):
        if TABSLATE_OT_drag_organizer._handle is not None:
            try:
                bpy.types.SpaceView3D.draw_handler_remove(TABSLATE_OT_drag_organizer._handle, "WINDOW")
            except Exception:
                pass
            TABSLATE_OT_drag_organizer._handle = None
        TABSLATE_OT_drag_organizer._active_token += 1
        if self._area is not None:
            try:
                self._area.tag_redraw()
            except Exception:
                pass

    def invoke(self, context, event):
        if context.area is None or context.area.type != "VIEW_3D":
            return {"CANCELLED"}
        if TABSLATE_OT_drag_organizer._handle is not None:
            self._cleanup()
            return {"CANCELLED"}
        self._cleanup()
        TABSLATE_OT_drag_organizer._active_token += 1
        self._token = TABSLATE_OT_drag_organizer._active_token
        self._area = context.area
        self._scroll_px = 0
        self._hover_idx = -1
        self._dragging = False
        self._drag_idx = -1
        self._drop_idx = -1
        self._reload_state(context)

        TABSLATE_OT_drag_organizer._handle = bpy.types.SpaceView3D.draw_handler_add(
            self._draw_callback, (context,), "WINDOW", "POST_PIXEL"
        )
        context.window_manager.modal_handler_add(self)
        context.area.tag_redraw()
        return {"RUNNING_MODAL"}

    def modal(self, context, event):
        if (
            TABSLATE_OT_drag_organizer._handle is None
            or getattr(self, "_token", -1) != TABSLATE_OT_drag_organizer._active_token
        ):
            return {"CANCELLED", "PASS_THROUGH"}
        if self._area is None:
            self._cleanup()
            return {"CANCELLED"}

        win_region = next((r for r in self._area.regions if r.type == "WINDOW"), None)
        if win_region is None:
            self._cleanup()
            return {"CANCELLED"}

        if event.type in ("ESC", "RIGHTMOUSE") and event.value == "PRESS":
            self._cleanup()
            return {"FINISHED"}

        scale = self._ui_scale(context)
        lay = self._compute_layout(win_region, scale)
        mx = event.mouse_x - win_region.x
        my = event.mouse_y - win_region.y
        in_card = (
            lay["x"] <= mx <= lay["x"] + lay["w"]
            and lay["y"] <= my <= lay["y"] + lay["h"]
        )

        if event.type == "MOUSEMOVE":
            if self._dragging:
                self._drop_idx = self._drop_index_from_y(my, lay)
            else:
                self._hover_idx, _ = self._hit_row(mx, my, lay, scale)
            self._area.tag_redraw()
            return {"RUNNING_MODAL"}

        if event.type in ("WHEELUPMOUSE", "WHEELDOWNMOUSE") and in_card:
            step = int(round(lay["row_h"] * 1.5))
            if event.type == "WHEELUPMOUSE":
                self._scroll_px = max(0, self._scroll_px - step)
            else:
                self._scroll_px = min(lay["max_scroll"], self._scroll_px + step)
            self._area.tag_redraw()
            return {"RUNNING_MODAL"}

        if event.type == "LEFTMOUSE" and event.value == "PRESS":
            if not in_card:
                self._cleanup()
                return {"FINISHED"}

            hdr_btn = self._hit_header_buttons(mx, my, lay, scale)
            if hdr_btn == "CLOSE":
                self._cleanup()
                return {"FINISHED"}
            if hdr_btn == "SORT_AZ":
                self._tabs.sort(key=lambda s: s.lower())
                self._save_and_apply(context)
                self._area.tag_redraw()
                return {"RUNNING_MODAL"}
            if hdr_btn == "RESET":
                engine.restore_defaults(self._cfg)
                config.save_config(self._cfg)
                self._reload_state(context)
                self._area.tag_redraw()
                return {"RUNNING_MODAL"}

            idx, on_eye = self._hit_row(mx, my, lay, scale)
            if idx >= 0:
                if on_eye:
                    tab = self._tabs[idx]
                    if tab in self._hidden:
                        self._hidden.remove(tab)
                    else:
                        self._hidden.add(tab)
                    self._save_and_apply(context)
                else:
                    self._dragging = True
                    self._drag_idx = idx
                    self._drop_idx = idx
                self._area.tag_redraw()
            return {"RUNNING_MODAL"}

        if event.type == "LEFTMOUSE" and event.value == "RELEASE" and self._dragging:
            src_i = self._drag_idx
            dst_i = self._drop_idx
            self._dragging = False
            self._drag_idx = -1
            self._drop_idx = -1

            if 0 <= src_i < len(self._tabs) and 0 <= dst_i <= len(self._tabs):
                tab = self._tabs.pop(src_i)
                if dst_i > src_i:
                    dst_i -= 1
                dst_i = max(0, min(len(self._tabs), dst_i))
                self._tabs.insert(dst_i, tab)
                self._save_and_apply(context)
            self._area.tag_redraw()
            return {"RUNNING_MODAL"}

        return {"RUNNING_MODAL"}

    def cancel(self, context):
        self._cleanup()
