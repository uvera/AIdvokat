"""Removes the vrhsudrs entry from the Claude Desktop config. Run via obrisi.cmd."""

import json
import os
import sys
from pathlib import Path


def main() -> int:
    appdata = os.environ.get("APPDATA")
    cfg_path = Path(appdata or ".") / "Claude" / "claude_desktop_config.json"
    if not cfg_path.exists():
        print("Claude Desktop konfiguracija nije nadjena - nista za uklanjanje.")
    else:
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        removed = cfg.get("mcpServers", {}).pop("vrhsudrs", None)
        cfg_path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")
        print("Uklonjeno." if removed else "vrhsudrs nije bio registrovan.")
    print("\nRestartuj Claude Desktop.")
    input("\nEnter da zatvoris...")
    return 0


if __name__ == "__main__":
    sys.exit(main())
