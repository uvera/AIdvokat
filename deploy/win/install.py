"""Registers the bundled MCP server with Claude Desktop, pointing at this folder.

Run via INSTALIRAJ.cmd. Safe to re-run — rerun it if the folder is ever moved.
"""

import json
import os
import shutil
import sys
from pathlib import Path

APP = "vrhsudrs"
HOME = Path(__file__).resolve().parent


def register() -> Path:
    appdata = os.environ.get("APPDATA")
    if not appdata:
        raise RuntimeError("APPDATA nije postavljen - nije Windows?")
    cfg_dir = Path(appdata) / "Claude"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    cfg_path = cfg_dir / "claude_desktop_config.json"

    cfg = {}
    if cfg_path.exists():
        try:
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            shutil.copy(cfg_path, cfg_dir / "claude_desktop_config.json.bak")
            print("Postojeca konfiguracija je bila neispravna; backup .bak napravljen.")
    if not isinstance(cfg, dict):
        cfg = {}

    servers = cfg.setdefault("mcpServers", {})
    if not isinstance(servers, dict):
        servers = cfg["mcpServers"] = {}
    servers[APP] = {
        "command": str(HOME / "python" / "python.exe"),
        "args": ["-m", "vrhsudrs.cli", "serve-mcp"],
        "env": {
            "VRHSUDRS_DATA": str(HOME / "data"),
            "PYTHONUTF8": "1",
            # Never reach out to huggingface.co: the encoder is the local ONNX
            # export, and a network probe on the first search used to be able to
            # hang it.
            "HF_HUB_OFFLINE": "1",
            "TRANSFORMERS_OFFLINE": "1",
            # A query is a dozen tokens; one thread per core costs more in
            # spin-up than the matmuls save.
            "VRHSUDRS_ONNX_THREADS": "2",
            "OMP_NUM_THREADS": "2",
        },
    }
    cfg_path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")
    return cfg_path


def main() -> int:
    db = HOME / "data" / "vrhsudrs.db"
    if not db.exists():
        print(f"GRESKA: baza nije nadjena na {db}")
        print("Raspakuj ceo folder iz vrhsudrs-setup.exe, ne samo pojedinacne fajlove.")
        input("\nEnter da zatvoris...")
        return 1

    try:
        cfg_path = register()
    except Exception as e:  # noqa: BLE001 - surface any failure to a non-technical user
        print(f"GRESKA: {e}")
        input("\nEnter da zatvoris...")
        return 1

    size_gb = db.stat().st_size / 1e9
    model = HOME / "data" / "model" / "model.onnx"
    vectors = HOME / "data" / "vectors.i8"
    semantic = "da" if model.exists() and vectors.exists() else "ne (radi samo BM25)"
    print("=" * 62)
    print("vrhsudrs je povezan sa Claude Desktop-om.")
    print()
    print(f"  folder:     {HOME}")
    print(f"  baza:       {size_gb:.1f} GB")
    print(f"  semanticka: {semantic}")
    print(f"  config:     {cfg_path}")
    print()
    print("DALJE:")
    print("  1. Zatvori Claude Desktop skroz (desni klik na ikonicu -> Quit).")
    print("  2. Pokreni ga ponovo.")
    print("  3. Pitaj ga nesto iz sudske prakse Vrhovnog suda.")
    print()
    print("Ako premestis ovaj folder, pokreni INSTALIRAJ.cmd ponovo.")
    print("=" * 62)
    input("\nEnter da zatvoris...")
    return 0


if __name__ == "__main__":
    sys.exit(main())
