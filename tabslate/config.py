"""Zero-dependency JSON configuration persistence for TabSlate."""

import copy
import json
import os


def default_config():
    """Return a fresh default TabSlate configuration dictionary."""
    return {
        "order": [],
        "hidden": [],
        "auto_apply": True,
        "show_header_popover": True,
    }


def get_config_path():
    """Resolve persistent JSON config path in Blender's user CONFIG directory."""
    try:
        import bpy  # type: ignore

        cfg_dir = bpy.utils.user_resource("CONFIG")
        if cfg_dir:
            os.makedirs(cfg_dir, exist_ok=True)
            return os.path.join(cfg_dir, "tabslate_config.json")
    except Exception:
        pass
    return os.path.join(os.path.expanduser("~"), ".tabslate_config.json")


def load_config(path=None):
    """Load TabSlate settings from JSON, filling in missing defaults."""
    cfg = default_config()
    cfg_path = path or get_config_path()
    if not os.path.isfile(cfg_path):
        return cfg

    try:
        with open(cfg_path, "r", encoding="utf-8") as fh:
            raw = json.load(fh)
        if not isinstance(raw, dict):
            return cfg

        if isinstance(raw.get("order"), list):
            cfg["order"] = [str(x) for x in raw["order"] if str(x).strip()]
        if isinstance(raw.get("hidden"), list):
            cfg["hidden"] = [str(x) for x in raw["hidden"] if str(x).strip()]
        if "auto_apply" in raw:
            cfg["auto_apply"] = bool(raw["auto_apply"])
        if "show_header_popover" in raw:
            cfg["show_header_popover"] = bool(raw["show_header_popover"])
    except Exception:
        return copy.deepcopy(default_config())

    return cfg


def save_config(cfg, path=None):
    """Persist TabSlate settings atomically to JSON."""
    cfg_path = path or get_config_path()
    parent = os.path.dirname(os.path.abspath(cfg_path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    tmp_path = cfg_path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as fh:
        json.dump(cfg, fh, indent=2, ensure_ascii=False)
    os.replace(tmp_path, cfg_path)
    return cfg_path
