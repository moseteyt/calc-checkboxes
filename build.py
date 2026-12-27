#!/usr/bin/env python3
"""Packs the extension: python3 build.py → dist/calc-checkboxes.oxt"""

import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
OXT = HERE / "dist" / "calc-checkboxes.oxt"


def build():
    OXT.parent.mkdir(exist_ok=True)
    files = sorted(p for p in (HERE / "extension").rglob("*") if p.is_file() and "__pycache__" not in p.parts)
    with zipfile.ZipFile(OXT, "w", zipfile.ZIP_DEFLATED) as package:
        for path in files + [HERE / "LICENSE"]:
            root = HERE if path.name == "LICENSE" else HERE / "extension"
            # A fixed date makes the same source always produce the same file.
            entry = zipfile.ZipInfo(path.relative_to(root).as_posix(), (2026, 1, 1, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            entry.external_attr = 0o644 << 16
            package.writestr(entry, path.read_bytes())
    return OXT


if __name__ == "__main__":
    print(build())
