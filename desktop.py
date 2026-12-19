"""Small desktop controller. All application logic stays in the web app."""

import json
import os
import re
import sys
import tempfile
import tkinter as tk
import webbrowser
from contextlib import closing, contextmanager
from pathlib import Path
from threading import Thread
from tkinter import messagebox, ttk
from urllib.request import Request, build_opener, ProxyHandler

from waitress import create_server, wasyncore

import app
import ledger


@contextmanager
def local_server(path):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    app.app.config["DB"] = path
    with closing(ledger.connect(path)) as db:
        ledger.setup(db)
    sockets = {}
    server = create_server(
        app.app,
        map=sockets,
        host="127.0.0.1",
        port=0,
        asyncore_loop_timeout=0.2,
        max_request_body_size=app.app.config["MAX_CONTENT_LENGTH"],
    )
    app.HOST = f"127.0.0.1:{server.effective_port}"
    worker = Thread(target=server.run, daemon=True)
    worker.start()
    try:
        yield "http://" + app.HOST
    finally:
        server.task_dispatcher.shutdown()
        wasyncore.close_all(sockets)
        worker.join(timeout=2)


def verify_bundle(url):
    """Check the real packaged server against its throwaway history."""
    local = build_opener(ProxyHandler({}))

    def read(request):
        with local.open(request, timeout=10) as response:
            return response.read()

    for route in ("style.css", "app.js", "plates.png"):
        if not read(url + "/static/" + route):
            raise RuntimeError("Missing static asset")
    report = (
        "=== report demo ===\ntime: 2025-01-01T00:00:00Z\nrelease: 1\n"
        "device: desktop\ncrashed: no\n\nError: test\nat demo.Window.open(Main.kt:1)"
    )
    body = (
        '--test\r\nContent-Disposition: form-data; name="file"; filename="sample.txt"'
        "\r\nContent-Type: text/plain\r\n\r\n" + report + "\r\n--test--\r\n"
    )
    token = re.search(rb'data-token="([^"]+)"', read(url))[1].decode()
    request = Request(
        url + "/api/import",
        data=body.encode(),
        headers={
            "Content-Type": "multipart/form-data; boundary=test",
            "Origin": url,
            "X-Revision": token,
        },
    )
    if json.loads(read(request))["added"] != 1 or b"Window.open" not in read(
        url + "/issues/1"
    ):
        raise RuntimeError("Bundled import or inspector failed")


def controller(window, url, smoke):
    window.title("Trace Ledger")
    window.resizable(False, False)
    frame = ttk.Frame(window, padding=24)
    frame.pack()
    ttk.Label(frame, text="Trace Ledger", font=("Helvetica", 20, "bold")).pack(
        anchor="w"
    )
    ttk.Label(frame, text="Keep this window open while reviewing reports.").pack(
        pady=10
    )
    address = tk.StringVar(value=url)
    ttk.Entry(frame, textvariable=address, state="readonly").pack(
        fill="x", pady=(0, 16)
    )
    ttk.Button(frame, text="Quit", command=window.destroy).pack(side="right")
    ttk.Button(
        frame, text="Open in browser", command=lambda: webbrowser.open(url)
    ).pack(side="left")
    window.protocol("WM_DELETE_WINDOW", window.destroy)
    if sys.platform == "darwin":
        window.createcommand("tk::mac::Quit", window.destroy)
    if smoke:
        window.withdraw()
        window.update()
        verify_bundle(url)
        window.after(50, window.destroy)
    else:
        window.after(150, lambda: webbrowser.open(url))
    window.mainloop()


def main():
    smoke = sys.argv[1:] == ["--smoke-test"]
    window = tk.Tk()
    try:
        if smoke:
            with tempfile.TemporaryDirectory() as folder:
                with local_server(Path(folder) / "test.sqlite") as url:
                    controller(window, url, True)
        else:
            path = Path(
                os.getenv("LEDGER_DB", Path.home() / ".trace-ledger" / "desktop.sqlite")
            )
            with local_server(path) as url:
                controller(window, url, False)
    except Exception as error:
        if not smoke:
            messagebox.showerror(
                "Trace Ledger", f"Could not start Trace Ledger.\n{error}"
            )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
