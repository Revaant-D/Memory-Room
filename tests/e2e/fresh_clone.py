"""Time the README's local setup against a fresh clone of shell-and-things."""

import os
import re
import socket
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter, sleep
from urllib.error import URLError
from urllib.request import urlopen

from playwright.sync_api import sync_playwright
from sample_journey import CHROME_ARGS, PAGE_OPTIONS, browser_errors, sample_journey, sign_in_sample


HOST = "127.0.0.1"
PORT = int(os.environ.get("E2E_PORT", "8803"))
BRANCH = os.environ.get("E2E_BRANCH", "shell-and-things")
URL = f"http://{HOST}:{PORT}"
WINDOWS = os.name == "nt"
GIT = r"C:\Program Files\Git\cmd\git.exe" if WINDOWS else "git"
REPO = Path(__file__).resolve().parents[2]


class StepFailed(RuntimeError):
    pass


def timed(label, step):
    start = perf_counter()
    print(label, flush=True)
    try:
        value = step()
    except Exception as error:
        print(f"  FAIL in {perf_counter() - start:.2f} s", flush=True)
        raise StepFailed(f"{label}\n{error}") from error
    print(f"  OK in {perf_counter() - start:.2f} s", flush=True)
    return value


def source_repository():
    command = [GIT, "-C", str(REPO), "rev-parse", "--path-format=absolute", "--git-common-dir"]
    return Path(subprocess.check_output(command, text=True).strip()).parent


def launcher():
    versions = ""
    if WINDOWS:
        try:
            versions = subprocess.check_output(["py", "-0p"], text=True)
        except (FileNotFoundError, subprocess.CalledProcessError):
            pass
    for version in ("3.12", "3.14"):
        commands = [["py", f"-{version}"]] if WINDOWS else [[f"python{version}"]]
        for tag in re.findall(r"^\s*(-V:\S+)", versions, re.MULTILINE):
            if re.search(rf"(?<![\d.]){re.escape(version)}(?:\.|\[|$)", tag):
                commands.append(["py", tag])
        for command in commands:
            try:
                result = subprocess.run([*command, "--version"], check=True, capture_output=True, text=True)
            except (FileNotFoundError, subprocess.CalledProcessError):
                continue
            print(f"  {result.stdout.strip()}", flush=True)
            return command
    raise RuntimeError("Install Python 3.12 or 3.14 for the README setup.")


def fresh_environment():
    loose_fixtures = {"ROOM_PACKAGES_SOURCE", "TRY_THESE_DIR", "DEMO_RESULTS_DIR", "DEMO_LOGIN", "VIDEO_MEMORIES"}
    return {key: value for key, value in os.environ.items()
            if key not in loose_fixtures and not key.startswith(("DJANGO_", "AI_", "PYTHONPATH", "PYTHONHOME"))}


def wait_for_server(process):
    deadline = perf_counter() + 20
    while perf_counter() < deadline and process.poll() is None:
        try:
            with urlopen(URL, timeout=1) as response:
                if response.status == 200:
                    return
        except (URLError, TimeoutError):
            sleep(0.2)
    raise RuntimeError(f"Django did not answer on {URL}.")


def start_server(python, directory, environment, log):
    with socket.socket() as probe:
        probe.bind((HOST, PORT))
    command = [str(python), "manage.py", "runserver", f"{HOST}:{PORT}", "--noreload"]
    return subprocess.Popen(command, cwd=directory, env=environment, stdout=log, stderr=subprocess.STDOUT,
                            creationflags=subprocess.CREATE_NO_WINDOW if WINDOWS else 0)


@contextmanager
def running_server(python, directory, environment):
    log_file = directory.parent / "server.log"
    with log_file.open("wb") as log:
        server = None

        def start():
            nonlocal server
            server = start_server(python, directory, environment, log)
            wait_for_server(server)

        try:
            timed(f"README step 1, start Django on port {PORT}", start)
            yield
        except StepFailed:
            print(log_file.read_text(encoding="utf-8", errors="replace")[-6000:], file=sys.stderr)
            raise
        finally:
            if server is not None and server.poll() is None:
                server.terminate()
                try:
                    server.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    server.kill()
                    server.wait()


def check_sample():
    with sync_playwright() as playwright:
        browser = timed("README step 2, open Chrome", lambda: playwright.chromium.launch(
            channel="chrome", args=CHROME_ARGS,
        ))
        try:
            page = browser.new_page(base_url=URL, **PAGE_OPTIONS)
            errors = browser_errors(page)

            def check(step):
                step(page)
                if errors:
                    raise AssertionError("\n".join(errors))

            timed("README step 2, demo login", lambda: check(sign_in_sample))
            timed("README step 3, Sample room journey", lambda: check(lambda page: sample_journey(page, signed_in=True)))
        finally:
            browser.close()


def main():
    environment = fresh_environment()
    try:
        with TemporaryDirectory(prefix="memory-room-fresh-") as temporary:
            directory = Path(temporary) / "Memory-Room"
            timed(f"README step 1, clone local {BRANCH}", lambda: subprocess.run(
                [GIT, "clone", "--branch", BRANCH, str(source_repository()), str(directory)],
                check=True, env=environment,
            ))
            commit = subprocess.check_output([GIT, "rev-parse", "--short", "HEAD"], cwd=directory, text=True)
            print(f"Cloned {commit.strip()}", flush=True)

            def run(*command):
                subprocess.run(list(map(str, command)), cwd=directory, env=environment, check=True)

            timed("README step 1, create .venv", lambda: run(*launcher(), "-m", "venv", ".venv"))
            python = directory / (".venv/Scripts/python.exe" if WINDOWS else ".venv/bin/python")
            timed("README step 1, install requirements.txt", lambda: run(python, "-m", "pip", "install", "-r", "requirements.txt"))
            timed("README step 1, migrate", lambda: run(python, "manage.py", "migrate"))
            timed("README step 1, load_demo", lambda: run(python, "manage.py", "load_demo"))
            if packages := os.environ.get("E2E_EXTRA_PACKAGES"):
                timed("Load additional rehearsal packages", lambda: run(python, "manage.py", "load_demo", "--packages", packages))
            timed("Integration check, manage.py test", lambda: run(python, "manage.py", "test"))
            with running_server(python, directory, environment):
                check_sample()
    except StepFailed as error:
        print(f"First failed step: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
