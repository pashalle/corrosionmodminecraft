#!/usr/bin/env python3
"""Import the complete MIT-licensed Rusted Modern 1.2.2 NeoForge JAR."""
from __future__ import annotations

import hashlib
import json
import os
import tomllib
import zipfile
from pathlib import Path, PurePosixPath

SOURCE_SHA256 = "20654c3016851740f211a53169d058f3ba8ef1db0a3ea1cfb5d2952e606b8e5c"
SOURCE_ENTRY_COUNT = 326
SKIP = {"META-INF/MANIFEST.MF", "META-INF/neoforge.mods.toml"}

root = Path.cwd()
resources = root / "main/resources"
source_jar = Path(os.environ.get("RUSTED_JAR", "/tmp/rusted-1.2.2.jar"))
source_bytes: dict[str, bytes] = {}
manifest: list[dict] = []


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def merge_tag(old: bytes | None, incoming: bytes, name: str) -> bytes:
    new_doc = json.loads(incoming)
    old_doc = json.loads(old) if old is not None else {"replace": False, "values": []}
    if not isinstance(old_doc, dict) or not isinstance(new_doc, dict):
        raise SystemExit(f"Invalid tag JSON: {name}")
    old_values = old_doc.setdefault("values", [])
    new_values = new_doc.get("values", [])
    if not isinstance(old_values, list) or not isinstance(new_values, list):
        raise SystemExit(f"Invalid tag values: {name}")
    for value in new_values:
        if value not in old_values:
            old_values.append(value)
    old_doc["replace"] = False
    return (json.dumps(old_doc, ensure_ascii=False, indent=2) + "\n").encode()


def import_entry(name: str, data: bytes) -> None:
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts:
        raise SystemExit(f"Unsafe path in Rusted JAR: {name}")
    target = resources.joinpath(*path.parts)
    target.parent.mkdir(parents=True, exist_ok=True)
    merged = False
    if target.exists():
        previous = target.read_bytes()
        if name.startswith("data/minecraft/tags/") and name.endswith(".json"):
            data = merge_tag(previous, data, name)
            merged = True
        elif previous != data:
            raise SystemExit(f"Unexpected non-identical collision: {name}")
    if not target.exists() or merged:
        target.write_bytes(data)
    manifest.append({
        "source": name,
        "destination": name,
        "source_sha256": digest(source_bytes[name]),
        "destination_sha256": digest(data),
        "bytes": len(data),
        "merged": merged,
    })


def append_rusted_mod_descriptor(source_toml: bytes) -> None:
    descriptor = resources / "META-INF/neoforge.mods.toml"
    if not descriptor.is_file():
        raise SystemExit("Corrosion META-INF/neoforge.mods.toml is missing")
    original = source_toml.decode("utf-8")
    current = descriptor.read_text(encoding="utf-8")
    parsed_source = tomllib.loads(original)
    parsed_current = tomllib.loads(current)
    source_ids = {m.get("modId") for m in parsed_source.get("mods", [])}
    current_ids = {m.get("modId") for m in parsed_current.get("mods", [])}
    if source_ids != {"rusted"} or "corrosion" not in current_ids:
        raise SystemExit(f"Unexpected mod IDs: Corrosion={current_ids}, Rusted={source_ids}")
    if "rusted" in current_ids:
        raise SystemExit("Rusted descriptor already exists; refusing duplicate mod ID")
    start = original.find("[[mods]]")
    if start < 0:
        raise SystemExit("Rusted descriptor has no [[mods]] section")
    merged = current.rstrip() + "\n\n# Bundled upstream Rusted Modern 1.2.2 metadata.\n" + original[start:].strip() + "\n"
    parsed_merged = tomllib.loads(merged)
    merged_ids = {m.get("modId") for m in parsed_merged.get("mods", [])}
    mixin_configs = {m.get("config") for m in parsed_merged.get("mixins", [])}
    if merged_ids != {"corrosion", "rusted"} or "rusted.mixins.json" not in mixin_configs:
        raise SystemExit(f"Invalid combined NeoForge descriptor: mods={merged_ids}, mixins={mixin_configs}")
    descriptor.write_text(merged, encoding="utf-8")


def write_licenses() -> None:
    directory = resources / "META-INF/licenses"
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "Rusted-MIT.txt").write_text("""MIT License

Copyright (c) 2026 ripiters

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
""", encoding="utf-8")
    (directory / "Rusted-Iron-Textures-MIT.txt").write_text("""MIT License

Copyright 2022 LASER KNIGHTS

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
""", encoding="utf-8")
    (directory / "Rusted-Credits.md").write_text("""# Third-party content bundled with Corrosion

## Rusted Modern 1.2.2+mc1.21.1-neoforge

- Code and logic: ripiters.
- Project: https://github.com/ripiters/Rusted
- Issues: https://github.com/ripiters/Rusted/issues/
- License: MIT; full notice in Rusted-MIT.txt.
- Complete published JAR payload, classes, registry IDs, assets, data,
  mixin and optional integrations are retained in the combined JAR.

## Rusted Iron textures

- Original work: Rusted Iron; original author credited upstream: Lemon.
- Source: https://github.com/Lemonszz/rusty-iron
- Copyright notice: Copyright 2022 LASER KNIGHTS.
- License: MIT; full notice in Rusted-Iron-Textures-MIT.txt.
- Rusted Modern credits its textures as inspired by or modified from this work.

Install the combined Corrosion JAR without the separate Rusted JAR; both
provide the rusted mod ID.
""", encoding="utf-8")


def main() -> None:
    if not source_jar.is_file():
        raise SystemExit(f"Rusted source JAR not found: {source_jar}")
    raw_jar = source_jar.read_bytes()
    actual_sha = digest(raw_jar)
    if actual_sha != SOURCE_SHA256:
        raise SystemExit(f"Unexpected Rusted JAR SHA-256: {actual_sha}")
    if not (resources / "META-INF/neoforge.mods.toml").is_file():
        raise SystemExit("Run this importer from the Corrosion Gradle project root")

    with zipfile.ZipFile(source_jar) as archive:
        files = [n for n in archive.namelist() if not n.endswith("/")]
        if len(files) != SOURCE_ENTRY_COUNT:
            raise SystemExit(f"Expected {SOURCE_ENTRY_COUNT} entries, got {len(files)}")
        for name in files:
            source_bytes[name] = archive.read(name)
        for name in files:
            if name not in SKIP:
                import_entry(name, source_bytes[name])
        append_rusted_mod_descriptor(source_bytes["META-INF/neoforge.mods.toml"])

    expected = set(files) - SKIP
    actual = {item["source"] for item in manifest}
    if actual != expected:
        raise SystemExit(f"Import mismatch: missing={sorted(expected-actual)}, extra={sorted(actual-expected)}")
    if len(manifest) != SOURCE_ENTRY_COUNT - len(SKIP):
        raise SystemExit(f"Wrong imported entry count: {len(manifest)}")

    (resources / "META-INF/rusted-resource-manifest.json").write_text(
        json.dumps({
            "source": source_jar.name,
            "source_sha256": actual_sha,
            "source_file_count": len(files),
            "consolidated": sorted(SKIP),
            "imported_file_count": len(manifest),
            "files": manifest,
        }, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    write_licenses()
    print(f"Imported all {len(manifest)} Rusted payload entries; SHA-256 verified.")


if __name__ == "__main__":
    main()
