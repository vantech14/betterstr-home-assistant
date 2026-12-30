"""Build a flat BetterSTR ZIP from the tracked integration files."""

import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
COMPONENT = Path("custom_components/betterstr")
FILENAME = "betterstr.zip"


def package(tag: str, output: Path) -> Path:
    component = ROOT / COMPONENT
    manifest = json.loads((component / "manifest.json").read_bytes())
    config = json.loads((ROOT / "hacs.json").read_bytes())
    if manifest["domain"] != component.name or "v" + manifest["version"] != tag:
        raise ValueError("Check the integration domain and release tag")
    if config["filename"] != FILENAME or config["zip_release"] is not True:
        raise ValueError("The HACS asset configuration does not match")

    files = subprocess.check_output(["git", "ls-files", "-z", "."], cwd=component)
    entries = {name: component / name for name in files.decode().split("\0") if name}
    for name in ("LICENSE", "NOTICE"):
        entries[name] = ROOT / name
    required = {"manifest.json", "__init__.py", "brand/icon.png", "translations/en.json", "frontend/dashboard-card.js", "services.yaml", "strings.json"}
    if missing := required.difference(entries):
        raise ValueError(f"Missing integration files: {missing}")
    target = output / FILENAME
    with ZipFile(target, "x") as archive:
        for name, path in sorted(entries.items()):
            if path.is_symlink() or not path.is_file():
                raise ValueError(f"Expected a regular file: {name}")
            archive.writestr(ZipInfo(name), path.read_bytes(), ZIP_DEFLATED)
    return target


if __name__ == "__main__":
    package(sys.argv[1], Path(sys.argv[2]))
