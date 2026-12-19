"""Serve a private temporary history for browser tests, never the user's data."""

import subprocess
import tempfile
import threading
from pathlib import Path
from werkzeug.serving import make_server

import app
import ledger


def run(path):
    app.app.config["DB"] = path
    db = ledger.connect(path)
    ledger.setup(db)
    db.close()
    server = make_server("127.0.0.1", 0, app.app, threaded=True)
    app.HOST = "127.0.0.1:" + str(server.server_port)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        subprocess.run(["node", "tests/browser.cjs", "http://" + app.HOST], check=True)
    finally:
        server.shutdown()
        thread.join()
        server.server_close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        run(Path(directory) / "browser.sqlite")
