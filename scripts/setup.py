"""Set up LoginLens on this computer. Safe to run again.

    Windows:      py -3.12 scripts/setup.py
    macOS, Linux: python3.12 scripts/setup.py

It creates .venv, installs the pinned packages, writes .env with new random
secrets, and creates both databases. Anything that already exists is kept.
"""

import os
import secrets
import subprocess
import sys
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VENV = ROOT / ".venv"
PYTHON = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
SECRETS = ("SERVICE_TOKEN", "PROXY_SECRET", "PORTAL_SECRET_KEY", "MONITOR_SECRET_KEY")


def caddy_root_certificate() -> Path:
    """Where Caddy keeps its local root certificate (docs/deployment.md)."""
    if os.name == "nt":
        data = Path(os.environ["APPDATA"]) / "Caddy"
    elif sys.platform == "darwin":
        data = Path.home() / "Library/Application Support/Caddy"
    else:
        data = Path.home() / ".local/share/caddy"
    return data / "pki/authorities/local/root.crt"


def fill_in(line: str) -> str:
    name = line.split("=", 1)[0]
    if name in SECRETS:
        return f"{name}={secrets.token_urlsafe(32)}"
    if name == "MONITOR_CA_BUNDLE":
        return f"{name}={caddy_root_certificate().as_posix()}"
    return line


def main() -> None:
    if sys.version_info[:2] != (3, 12):
        sys.exit(f"Use Python 3.12 (D-23). This is {sys.version.split()[0]}.")

    if not PYTHON.exists():
        print("Creating .venv")
        venv.create(VENV, with_pip=True)
    print("Installing packages")
    subprocess.run(
        [PYTHON, "-m", "pip", "install", "-q", "--disable-pip-version-check",
         "-r", ROOT / "requirements-dev.txt"],
        check=True,
    )

    env_file = ROOT / ".env"
    if env_file.exists():
        print("Keeping the existing .env")
    else:
        example = (ROOT / ".env.example").read_text(encoding="utf-8")
        filled = "\n".join(fill_in(line) for line in example.splitlines())
        env_file.write_text(filled + "\n", encoding="utf-8")
        print("Created .env with new secrets")

    for app in ("portal", "monitor"):
        if (ROOT / "instance" / f"{app}.db").exists():
            print(f"Keeping the existing {app}.db")
        else:
            # -P stops files in the app folder hiding installed packages
            subprocess.run(
                [PYTHON, "-P", "-m", "flask", "init-db"], cwd=ROOT / app, check=True
            )

    print("\nDone. Next: activate .venv, then run: python scripts/dev.py")


if __name__ == "__main__":
    main()
