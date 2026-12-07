"""Run the browser tests with a per-run SQLite file for concurrent HTTP requests."""

import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from django.conf import settings
from django.core.management import execute_from_command_line


if __name__ == "__main__":
    test_directory = Path(__file__).resolve().parent
    sys.path.insert(0, str(test_directory.parents[1]))
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    with TemporaryDirectory(prefix="memory-room-e2e-") as directory:
        # LiveServer's threaded requests need separate SQLite connections.
        settings.DATABASES["default"]["TEST"] = {"NAME": str(Path(directory) / "browser.sqlite3")}
        execute_from_command_line(["manage.py", "test", str(test_directory), *sys.argv[1:]])
