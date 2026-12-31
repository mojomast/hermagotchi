"""Hermagotchi Hermes plugin entrypoint.

The SDK ``plugin`` declares the skill and the frozen eight composable
tools. Importing this module is side-effect free and performs no network I/O.
"""

from __future__ import annotations

import sys
from pathlib import Path
from hermes_sdk import Plugin, SetupContext


_ROOT = Path(__file__).resolve().parent
_root_was_on_path = str(_ROOT) in sys.path
if not _root_was_on_path:
    sys.path.insert(0, str(_ROOT))

try:  # Imported as a package (``hermagotchi``).
    from .schemas import TOOL_NAMES, TOOL_SCHEMAS
    from .tools import HANDLERS
except ImportError:  # Imported directly from the plugin root.
    from schemas import TOOL_NAMES, TOOL_SCHEMAS
    import importlib.util

    _tools = sys.modules.get("tools")
    if _tools is None or Path(getattr(_tools, "__file__", "") or "").resolve() != _ROOT / "tools.py":
        _spec = importlib.util.spec_from_file_location("_hermagotchi_local_tools", _ROOT / "tools.py")
        _tools = importlib.util.module_from_spec(_spec)
        sys.modules[_spec.name] = _tools
        _spec.loader.exec_module(_tools)
    HANDLERS = _tools.HANDLERS

if "__path__" in globals():
    from .game_client import hermes_adapter as _sdk
else:
    from game_client import hermes_adapter as _sdk

PLUGIN_ID = "hermagotchi"
SKILL_PATH = _ROOT / "skills" / "hermagotchi" / "SKILL.md"


plugin = Plugin()


def setup(ctx: SetupContext):
    try:
        from . import online_client as _online
    except ImportError:
        import online_client as _online

    def get_setting(key, default=None):
        try:
            current = _sdk.services()
        except ImportError:
            current = ctx.services
        return current.settings.get(key, default)

    _online.install_settings_getter(get_setting)

    def cleanup():
        _online.install_settings_getter(None)

    return cleanup


_sdk.activate(plugin, setup)


for _name in TOOL_NAMES:
    _flat = TOOL_SCHEMAS[_name]
    _sdk.add_tool(
        plugin,
        name=_name,
        toolset=PLUGIN_ID,
        schema={"name": _name, "description": _flat.get("description", _name), "parameters": _flat},
        handler=HANDLERS[_name],
    )
plugin.skill(PLUGIN_ID, "skills/hermagotchi/SKILL.md")


__all__ = [
    "PLUGIN_ID",
    "SKILL_PATH",
    "TOOL_NAMES",
    "TOOL_SCHEMAS",
    "HANDLERS",
    "plugin",
]

# tools.py shares a name with Hermes's tools package. Keep the plugin root
# available for lazy imports, but let the host resolve its own packages first.
if not _root_was_on_path and str(_ROOT) in sys.path:
    sys.path.remove(str(_ROOT))
    sys.path.append(str(_ROOT))
