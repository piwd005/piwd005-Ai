"""Backward-compatible module alias to piwd005_core.security."""

import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
for _src_dir in (
    os.path.join(_ROOT, "src"),
    os.path.expanduser("~/.local/share/piwd005-ai/src"),
):
    if os.path.isdir(_src_dir) and _src_dir not in sys.path:
        sys.path.insert(0, _src_dir)

from piwd005_core import security as _canonical_security

sys.modules[__name__] = _canonical_security
