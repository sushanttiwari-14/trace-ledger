# Trace Ledger desktop

The desktop download includes Python, SQLite support, the server and the interface. It opens the same review workspace in your default browser. The controller keeps the program running while you switch tabs or close the browser.

## Start and stop

Download the matching ZIP from [GitHub Releases](https://github.com/sushanttiwari-14/trace-ledger/releases). Extract it fully before opening it.

- **Apple Silicon Mac** — use `Trace-Ledger-macOS-arm64.zip`. Open **Trace Ledger.app**.
- **64-bit Intel or AMD Windows** — use `Trace-Ledger-Windows-x64.zip`. Open the extracted **Trace Ledger** folder and double-click **Trace Ledger.exe**. Keep the adjacent `_internal` directory in place.

The Mac build has an ad hoc signature for integrity. It has no Apple Developer ID signature or notarization. The Windows build has no publisher signature. Your operating system may warn or block startup. If blocked, use the [source installation](../README.md#reviewer-quick-start). Intel Macs and Windows ARM builds are outside this release.

The launcher binds only to 127.0.0.1 on an available port. If the browser does not open, click **Open in browser** or copy the displayed address. Use the address from the current session because the port can change at each launch. No network service is required after downloading the app and reports.

Import weekly files in sequence. Wait for the import receipt before closing. Choose **Quit** in the controller or close its window to stop the local server. The browser tab may remain open but no longer responds. Launch again to continue from saved history.

## Local data

Desktop uses `.trace-ledger/desktop.sqlite` under the current user's home directory. The source installation defaults to a separate `.trace-ledger/history.sqlite`. An explicitly configured `LEDGER_DB` overrides both defaults. Protect these files like the original reports. Other programs on the same computer can reach the loopback server while it runs. Avoid shared computers for sensitive exports.

Version 1.1 rebuilds the signature index on first launch. It preserves existing assignments. Version 1.0 cannot reopen upgraded history. Quit the app and back up the database first if you might downgrade.

To update, quit and replace the application or extracted folder. Removing the program leaves the history file in place. To start a new dataset, use **Local Storage → Reset history** in the workspace. This clears the currently selected database.

## Build and verify

Use a fresh native Python 3.13 virtual environment with Tk support on the target platform. From the repository root with that environment active, run

```sh
python -m pip install -r requirements.txt pyinstaller==6.22.3
python build_desktop.py
```

The [Desktop workflow](../.github/workflows/desktop.yml) runs the same command on native hosts. [PyInstaller's directory bundle](https://pyinstaller.org/en/stable/usage.html) keeps runtime files alongside the executable. The build replaces previous output under `build/` and `dist/` and produces a ZIP in `dist/`. Third-party notices are in `Contents/Resources/Notices.txt` on macOS and `_internal/Notices.txt` on Windows.

Before archiving, the build launches the packaged executable with `--smoke-test`. That mode creates a temporary database, initializes the controller, fetches the interface and static files, imports a generated report over HTTP, opens its issue and quits. It skips browser auto-launch. The Mac job also checks the application signature. This verifies the native runtime and local workflow without simulating OS download warnings or every desktop configuration.
