"""Run the monitoring app, the portal and Caddy in one terminal.

    python scripts/dev.py        (Ctrl+C stops everything)
"""

import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# -P stops files in the app folder hiding installed packages
FLASK = [sys.executable, "-P", "-m", "flask"]


def main() -> None:
    caddy = shutil.which("caddy")
    if caddy is None:
        sys.exit("Caddy is not installed or not on PATH. See the README.")
    if not (ROOT / ".env").exists():
        sys.exit("There is no .env yet. Run scripts/setup.py first.")

    commands = {
        "monitor": (FLASK + ["run", "--reload"], ROOT / "monitor"),
        "portal": (FLASK + ["run", "--reload"], ROOT / "portal"),
        "caddy": ([caddy, "run", "--envfile", ".env"], ROOT),
        # P5: add the sender here once "flask outbox send --watch" works
    }
    running = {
        name: subprocess.Popen(command, cwd=folder)
        for name, (command, folder) in commands.items()
    }
    print("Portal:    https://localhost:8444")
    print("Dashboard: https://localhost:8443")

    try:
        while running:
            for name, process in list(running.items()):
                if process.poll() is not None:
                    print(f"\n{name} stopped (exit code {process.returncode}).")
                    del running[name]
            time.sleep(0.5)
    except KeyboardInterrupt:
        # Ctrl+C reaches the child processes too, so they normally stop themselves
        for process in running.values():
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.terminate()


if __name__ == "__main__":
    main()
