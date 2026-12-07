"""Folders that can come from the environment.

Imported while the settings load, so it uses only the standard library.
"""

import os
from pathlib import Path


def env_path(name, default):
    """The folder in environment variable `name` ("~" expanded), or `default`."""
    value = os.environ.get(name, "").strip()
    return Path(os.path.expanduser(value)) if value else Path(default)
