"""Package only the local program, its runtime and its web assets."""

import platform
from importlib.metadata import distributions
import subprocess
import sys
from pathlib import Path
from shutil import make_archive


def build():
    mac = sys.platform == "darwin"
    if not mac and sys.platform != "win32":
        raise SystemExit("Build on macOS or Windows.")
    expected = "arm64" if mac else "amd64"
    if platform.machine().lower() != expected:
        raise SystemExit(f"Expected a native {expected} build environment.")
    name = "Trace Ledger"
    Path("build").mkdir(exist_ok=True)
    with Path("build/Notices.txt").open("w", encoding="utf-8") as notices:
        for package in distributions():
            for file in package.files or ():
                if file.name.lower().startswith(
                    ("license", "copying")
                ) and ".dist-info" in str(file):
                    print(package.name, file.read_text(encoding="utf-8"), file=notices)
        root = Path(sys.base_prefix)
        for candidate in (root / "LICENSE.txt", root / "lib/python3.13/LICENSE.txt"):
            if candidate.exists():
                print(candidate.read_text(encoding="utf-8"), file=notices)
                break
    out = Path("dist")
    subprocess.run(
        [
            sys.executable,
            "-m",
            "PyInstaller",
            "--noconfirm",
            "--clean",
            "--windowed",
            "--onedir",
            "--name",
            name,
            "--specpath",
            "build",
            "--add-data",
            "../templates:templates",
            "--add-data",
            "../static:static",
            "--add-data",
            "Notices.txt:.",
            *(
                ["--osx-bundle-identifier", "io.github.traceledger.desktop"]
                if mac
                else []
            ),
            "desktop.py",
        ],
        check=True,
    )
    bundle = out / (name + ".app" if mac else name)
    binary = bundle / "Contents/MacOS" / name if mac else bundle / (name + ".exe")
    subprocess.run([binary.resolve(), "--smoke-test"], check=True, timeout=60)
    if mac:
        subprocess.run(
            ["codesign", "--verify", "--deep", "--strict", bundle], check=True
        )
        subprocess.run(
            [
                "ditto",
                "-c",
                "-k",
                "--keepParent",
                bundle,
                out / "Trace-Ledger-macOS-arm64.zip",
            ],
            check=True,
        )
    else:
        make_archive(str(out / "Trace-Ledger-Windows-x64"), "zip", out, name)


if __name__ == "__main__":
    build()
