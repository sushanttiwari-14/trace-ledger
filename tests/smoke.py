"""Optional CI browser check. Use Chrome preinstalled on GitHub's Linux image."""

from pathlib import Path
from subprocess import Popen
from tempfile import TemporaryDirectory
from time import sleep
from urllib.error import URLError
from urllib.request import urlopen
import os
import sys

from playwright.sync_api import sync_playwright


def smoke():
    url = "http://127.0.0.1:8765"
    with TemporaryDirectory() as tmp, sync_playwright() as playwright:
        env = dict(os.environ, LEDGER_PORT="8765", LEDGER_DB=str(Path(tmp) / "test.db"))
        server = Popen([sys.executable, "app.py"], env=env)
        try:
            for _ in range(50):
                if server.poll() is not None:
                    raise RuntimeError("Server stopped")
                try:
                    with urlopen(url, timeout=1):
                        break
                except URLError:
                    sleep(0.1)
            else:
                raise TimeoutError(url)
            browser = playwright.chromium.launch(channel="chrome")
            page = browser.new_page()
            page.goto(url)
            for week in (1, 2):
                if week > 1:
                    page.click(".orange")
                page.set_input_files("[type=file]", f"tests/fixtures/field/w{week}.txt")
                page.click("form .primary")
                page.wait_for_function(
                    "w => Number(document.querySelector('#asof')?.value) === w", arg=week
                )
                page.locator(".issue").first.wait_for()
            browser.close()
        finally:
            server.terminate()
            server.wait()


if __name__ == "__main__":
    smoke()
