"""Tests for config/secret.py: where the app's secret key comes from."""

import os
import tempfile
from pathlib import Path
from unittest import mock

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase

from config.secret import KEY_FILE_NAME, load_secret_key


class LoadSecretKeyTests(SimpleTestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.base_dir = Path(folder.name)
        self.key_file = self.base_dir / KEY_FILE_NAME

        # Every test starts with no key in the environment, whatever the
        # machine running the tests has set.
        patcher = mock.patch.dict(os.environ)
        patcher.start()
        self.addCleanup(patcher.stop)
        os.environ.pop("DJANGO_SECRET_KEY", None)

    def test_key_file_name(self):
        # .gitignore lists this exact name. If it changes here, it must change there.
        self.assertEqual(KEY_FILE_NAME, ".secret_key")

    def test_env_var_wins(self):
        os.environ["DJANGO_SECRET_KEY"] = "from-env"
        self.assertEqual(load_secret_key(self.base_dir), "from-env")
        self.assertFalse(self.key_file.exists())

    def test_env_var_wins_over_key_file(self):
        self.key_file.write_text("from-file", encoding="utf-8")
        os.environ["DJANGO_SECRET_KEY"] = "from-env"
        self.assertEqual(load_secret_key(self.base_dir), "from-env")

    def test_blank_env_var_is_ignored(self):
        os.environ["DJANGO_SECRET_KEY"] = "   "
        key = load_secret_key(self.base_dir)
        self.assertGreaterEqual(len(key), 50)
        self.assertTrue(self.key_file.exists())

    def test_creates_key_file(self):
        key = load_secret_key(self.base_dir)
        self.assertGreaterEqual(len(key), 50)
        self.assertEqual(self.key_file.read_text(encoding="utf-8"), key)

    def test_reuses_key_file(self):
        first = load_secret_key(self.base_dir)
        second = load_secret_key(self.base_dir)
        self.assertEqual(first, second)

    def test_new_keys_differ(self):
        with tempfile.TemporaryDirectory() as other:
            self.assertNotEqual(
                load_secret_key(self.base_dir), load_secret_key(Path(other))
            )

    def test_key_file_whitespace_is_stripped(self):
        self.key_file.write_text("  from-file\n", encoding="utf-8")
        self.assertEqual(load_secret_key(self.base_dir), "from-file")

    def test_blank_key_file_is_replaced(self):
        self.key_file.write_text("\n", encoding="utf-8")
        key = load_secret_key(self.base_dir)
        self.assertGreaterEqual(len(key), 50)
        self.assertEqual(self.key_file.read_text(encoding="utf-8"), key)

    def test_key_file_with_byte_order_mark(self):
        # Notepad and PowerShell 5 put an invisible mark at the start of a
        # UTF-8 file. It must not become part of the key.
        self.key_file.write_bytes(b"\xef\xbb\xbffrom-file")
        self.assertEqual(load_secret_key(self.base_dir), "from-file")

    def test_key_file_in_wrong_encoding_gives_clear_error(self):
        # PowerShell 5's `echo key > .secret_key` writes UTF-16, not UTF-8.
        self.key_file.write_bytes("from-file".encode("utf-16"))
        with self.assertRaisesMessage(ImproperlyConfigured, "DJANGO_SECRET_KEY"):
            load_secret_key(self.base_dir)

    def test_unwritable_folder_gives_clear_error(self):
        missing = self.base_dir / "no-such-folder"
        with self.assertRaisesMessage(ImproperlyConfigured, "DJANGO_SECRET_KEY"):
            load_secret_key(missing)


class EnvPathTests(SimpleTestCase):
    """config.paths.env_path: a folder from the environment, ~ expanded, or a default."""

    def test_default_when_unset(self):
        from config.paths import env_path

        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("SOME_TEST_DIR", None)
            self.assertEqual(env_path("SOME_TEST_DIR", Path("/base/demo/x")), Path("/base/demo/x"))

    def test_env_wins_and_home_is_expanded(self):
        from config.paths import env_path

        with mock.patch.dict(os.environ, {"SOME_TEST_DIR": "~/MemoryRoom/sprint/x"}):
            self.assertEqual(env_path("SOME_TEST_DIR", Path("/d")), Path(os.path.expanduser("~/MemoryRoom/sprint/x")))

    def test_blank_env_is_ignored(self):
        from config.paths import env_path

        with mock.patch.dict(os.environ, {"SOME_TEST_DIR": "  "}):
            self.assertEqual(env_path("SOME_TEST_DIR", Path("/d")), Path("/d"))

    def test_settings_use_it(self):
        from django.conf import settings

        for name in ("TRY_THESE_DIR", "DEMO_RESULTS_DIR"):
            self.assertIsInstance(getattr(settings, name), Path, name)


class DeployHelperTests(SimpleTestCase):
    """config.deploy: host names and HTTPS settings from the environment (for the hosted demo)."""

    def test_hosts_from_env(self):
        from config.deploy import allowed_hosts

        self.assertEqual(allowed_hosts({}), [])
        self.assertEqual(allowed_hosts({"DJANGO_ALLOWED_HOSTS": "a.example, b.example"}), ["a.example", "b.example"])
        # Render names the service's own host in RENDER_EXTERNAL_HOSTNAME.
        self.assertEqual(
            allowed_hosts({"DJANGO_ALLOWED_HOSTS": "a.example", "RENDER_EXTERNAL_HOSTNAME": "memroom.onrender.com"}),
            ["a.example", "memroom.onrender.com"],
        )

    def test_trusted_origins_follow_the_hosts(self):
        from config.deploy import csrf_trusted_origins

        self.assertEqual(csrf_trusted_origins({}), [])
        self.assertEqual(
            csrf_trusted_origins({"RENDER_EXTERNAL_HOSTNAME": "memroom.onrender.com"}),
            ["https://memroom.onrender.com"],
        )

    def test_https_settings_only_when_asked(self):
        from config.deploy import https_settings

        self.assertEqual(https_settings({}), {})
        on = https_settings({"DJANGO_HTTPS": "1"})
        self.assertTrue(on["SESSION_COOKIE_SECURE"])
        self.assertTrue(on["CSRF_COOKIE_SECURE"])
        self.assertEqual(on["SECURE_PROXY_SSL_HEADER"], ("HTTP_X_FORWARDED_PROTO", "https"))
        self.assertGreater(on["SECURE_HSTS_SECONDS"], 0)

    def test_render_blueprint_puts_the_real_room_online(self):
        # The hosted demo shows the builder's real room from demo/ (their decision,
        # 11 Dec): no folder is pointed elsewhere and load_demo loads every package.
        text = (Path(__file__).resolve().parent.parent / "render.yaml").read_text(encoding="utf-8")
        for name in ("ROOM_PACKAGES_SOURCE", "TRY_THESE_DIR", "DEMO_RESULTS_DIR"):
            self.assertNotIn(f"key: {name}", text)
        self.assertNotIn("--sample-only", text)
        self.assertIn("python manage.py load_demo &&", text)
        self.assertIn("DJANGO_DEBUG", text)
        self.assertIn("--workers 1", text)  # jobs are tracked in one process
        # The viewer's developer page and its tests aren't published (cross-review B, X4).
        self.assertIn("collectstatic --noinput --ignore dev.html --ignore tests", text)
        # The public demo: the shared demo user can't delete or rename (U9), and uploads stay small.
        for line in ("key: DEMO_PROTECTED", "key: MAX_VIDEO_BYTES", "key: MAX_MEMORY_VIDEO_BYTES",
                     "key: MAX_CLOSEUP_VIDEO_BYTES"):
            self.assertIn(line, text)
