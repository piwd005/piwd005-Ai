"""Backward-compatible module alias to piwd005_core.security."""

import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_LOCAL_SRC = os.path.join(_ROOT, "src")
if os.path.isdir(_LOCAL_SRC):
    if _LOCAL_SRC in sys.path:
        sys.path.remove(_LOCAL_SRC)
    sys.path.insert(0, _LOCAL_SRC)
_FB_SRC = os.path.expanduser("~/.local/share/piwd005-ai/src")
if os.path.isdir(_FB_SRC) and _FB_SRC not in sys.path:
    sys.path.append(_FB_SRC)

from piwd005_core import security as _canonical_security

sys.modules[__name__] = _canonical_security
