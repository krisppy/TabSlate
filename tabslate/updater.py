"""Zero-dependency GitHub Releases update checker for TabSlate."""

import json
import os
import re
import threading
import time
import urllib.request

GITHUB_REPO = "krisppy/TabSlate"
RELEASES_URL = f"https://github.com/{GITHUB_REPO}/releases/latest"
API_LATEST_URL = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
_CHECK_TTL_SEC = 24 * 3600

_state = {
    "checking": False,
    "checked": False,
    "last_check": 0.0,
    "latest_version": "",
    "latest_url": RELEASES_URL,
    "update_available": False,
    "error": "",
}


def get_current_version_tuple():
    """Read version from blender_manifest.toml (fallback (1, 0, 0))."""
    manifest = os.path.join(os.path.dirname(__file__), "blender_manifest.toml")
    try:
        with open(manifest, "r", encoding="utf-8") as fh:
            for line in fh:
                m = re.match(r'^\s*version\s*=\s*"([^"]+)"', line)
                if m:
                    return _parse_ver(m.group(1))
    except Exception:
        pass
    return (1, 0, 0)


def get_current_version_str():
    return ".".join(str(x) for x in get_current_version_tuple())


def _parse_ver(ver_str):
    nums = re.findall(r"\d+", str(ver_str or ""))
    return tuple(int(n) for n in nums[:3]) if nums else (0, 0, 0)


def get_state():
    return dict(_state)


def check_for_updates_async(force=False):
    """Check GitHub Releases in a background thread (respects bpy.app.online_access)."""
    try:
        import bpy  # type: ignore

        if hasattr(bpy.app, "online_access") and not bpy.app.online_access:
            _state["error"] = "Blender online access is disabled."
            return
    except Exception:
        pass

    now = time.monotonic()
    if _state["checking"]:
        return
    if not force and _state["checked"] and (now - _state["last_check"]) < _CHECK_TTL_SEC:
        return

    _state["checking"] = True
    _state["error"] = ""

    def _worker():
        try:
            req = urllib.request.Request(
                API_LATEST_URL,
                headers={"User-Agent": "TabSlate-Updater/1.0", "Accept": "application/vnd.github+json"},
            )
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="replace"))
            tag = str(data.get("tag_name") or "").lstrip("vV").strip()
            html_url = str(data.get("html_url") or RELEASES_URL)
            cur = get_current_version_tuple()
            lat = _parse_ver(tag)
            _state["latest_version"] = tag
            _state["latest_url"] = html_url
            _state["update_available"] = bool(tag and lat > cur)
            _state["checked"] = True
            _state["last_check"] = time.monotonic()
        except Exception as exc:
            _state["error"] = str(exc)[:120]
        finally:
            _state["checking"] = False

    threading.Thread(target=_worker, daemon=True, name="TabSlateUpdater").start()
