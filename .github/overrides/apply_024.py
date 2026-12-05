#!/usr/bin/env python3
"""Reassemble and apply the authoritative Corrosion 0.2.4 update.

The repository is text-only: every binary payload travels as base64 text
chunks in .github/overrides/. This script reassembles them, rebuilds the
source tree to exactly the verified 0.2.4 state, and validates it. Run from
the Gradle project root after extracting the source baseline:

    python3 .github/overrides/apply_024.py

Bundle manifest (all base64 text):
  java_p1.txt .. java_p4.txt            -> java024.tar.gz   (java024/**   -> main/java)
  res_core_p1.txt                       -> res_core.tar.gz  (resources024/** -> main/resources)
  lang_p1.txt + lang_p2.txt             -> lang.json.gz     (-> assets/corrosion/lang/en_us.json)
  classes_p1.txt                        -> classes.bin.tgz  (dev/** payload classes + armadillo png)
  scripts_p1.txt                        -> scripts.tgz      (gen_nbt.py)
"""
import base64
import gzip
import io
import json
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import tomllib
from pathlib import Path

VERSION = "0.2.4"
root = Path.cwd()
ov = Path(__file__).resolve().parent
res = root / "main/resources"
java = root / "main/java"

if not (res / "META-INF/neoforge.mods.toml").is_file():
    raise SystemExit("run from the Gradle project root (extracted source tree)")


def read_bundle(parts):
    raw = b""
    for p in parts:
        raw += base64.b64decode((ov / p).read_text().strip())
    return raw


def extract_gz_tar(bundle, dest):
    with tarfile.open(fileobj=io.BytesIO(bundle), mode="r:gz") as tf:
        try:
            tf.extractall(dest, filter="data")
        except TypeError:  # Python < 3.12
            tf.extractall(dest)


def copy_tree(src_dir, dst_dir):
    n = 0
    for f in sorted(src_dir.rglob("*")):
        if f.is_file():
            target = dst_dir / f.relative_to(src_dir)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(f, target)
            n += 1
    return n


tmp = Path(tempfile.mkdtemp(prefix="apply024-"))
try:
    # 1. authoritative Java overrides ---------------------------------------
    extract_gz_tar(read_bundle(["java_p1.txt", "java_p2.txt", "java_p3.txt", "java_p4.txt"]), tmp)
    n_java = copy_tree(tmp / "java024", java)
    print(f"java overrides: {n_java}")
    if n_java != 11:
        raise SystemExit(f"expected 11 java overrides, found {n_java}")

    # 2. authoritative resource overrides ------------------------------------
    tmp2 = Path(tempfile.mkdtemp(prefix="apply024-res-"))
    try:
        extract_gz_tar(read_bundle(["res_core_p1.txt"]), tmp2)
        n_res = copy_tree(tmp2 / "resources024", res)
        print(f"resource overrides (core): {n_res}")
        if n_res < 40:
            raise SystemExit(f"expected >=40 core resource overrides, found {n_res}")

        lang_gz = read_bundle(["lang_p1.txt", "lang_p2.txt"])
        lang_path = res / "assets/corrosion/lang/en_us.json"
        lang_path.parent.mkdir(parents=True, exist_ok=True)
        lang_path.write_bytes(gzip.decompress(lang_gz))
        print("lang en_us.json written")

        # 3. binary payload: refactored Rusted classes + armadillo texture ----
        tmp3 = Path(tempfile.mkdtemp(prefix="apply024-bin-"))
        try:
            extract_gz_tar(read_bundle(["classes_p1.txt"]), tmp3)
            bin_n = copy_tree(tmp3 / "dev", res / "dev")
            png_src = tmp3 / "crusted_armadillo.png"
            png_dst = res / "assets/corrosion/textures/entity/crusted_armadillo.png"
            png_dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(png_src, png_dst)
            print(f"rusted payload classes written: {bin_n}, armadillo png: {png_dst.stat().st_size} bytes")
            if bin_n != 4:
                raise SystemExit(f"expected 4 payload classes, found {bin_n}")
        finally:
            shutil.rmtree(tmp3, ignore_errors=True)
    finally:
        shutil.rmtree(tmp2, ignore_errors=True)

    # 4. regenerate the three skyscraper templates deterministically ---------
    extract_gz_tar(read_bundle(["scripts_p1.txt"]), tmp)
    gen = tmp / "gen_nbt.py"
    subprocess.run([sys.executable, str(gen), str(root)], check=True)

    # 5. version bump ---------------------------------------------------------
    for path, pattern, repl in [
        ("gradle.properties", r"mod_version=0\.2\.\d+", f"mod_version={VERSION}"),
        ("main/resources/META-INF/neoforge.mods.toml", r'version="0\.2\.\d+"', f'version="{VERSION}"'),
    ]:
        p = root / path
        txt = p.read_text(encoding="utf-8")
        txt, n = re.subn(pattern, repl, txt)
        if n < 1:
            raise SystemExit(f"version pattern not found in {path}")
        p.write_text(txt, encoding="utf-8")
    print(f"version -> {VERSION}")

    # 6. validation ------------------------------------------------------------
    data = tomllib.loads((res / "META-INF/neoforge.mods.toml").read_text(encoding="utf-8"))
    mods = {m["modId"]: m["version"] for m in data["mods"]}
    if mods.get("corrosion") != VERSION or "rusted" not in mods:
        raise SystemExit(f"unexpected mods descriptor: {mods}")
    if not any(m.get("config") == "rusted.mixins.json" for m in data.get("mixins", [])):
        raise SystemExit("rusted.mixins.json mixin entry missing")

    lang = json.loads(lang_path.read_text(encoding="utf-8"))
    if lang.get("block.corrosion.flaky_rust") != "Flaky Rust":
        raise SystemExit("lang key block.corrosion.flaky_rust missing")

    for rel in [
        "data/corrosion/worldgen/structure/skyscraper.json",
        "data/corrosion/worldgen/template_pool/skyscraper/start.json",
        "data/corrosion/worldgen/structure_set/skyscrapers.json",
        "data/corrosion/tags/worldgen/biomes/has_structure/skyscrapers.json",
        "data/corrosion/structure/skyscraper/tower_a.nbt",
        "data/corrosion/structure/skyscraper/tower_b.nbt",
        "data/corrosion/structure/skyscraper/tower_c.nbt",
        "assets/corrosion/particles/rust.json",
        "assets/corrosion/particles/rust_particle.json",
        "dev/ripiters/rusted/client/ScrapeClientHandlers.class",
        "dev/ripiters/rusted/mixin/BlockStateBaseMixin.class",
    ]:
        if not (res / rel).is_file():
            raise SystemExit(f"missing required file: {rel}")

    # Validate exact registry names and placement values from Corrosion 0.2.4.
    structure = json.loads((res / "data/corrosion/worldgen/structure/skyscraper.json").read_text(encoding="utf-8"))
    if structure.get("start_pool") != "corrosion:skyscraper/start":
        raise SystemExit("skyscraper structure start_pool mismatch")
    if structure.get("biomes") != "#corrosion:has_structure/skyscrapers":
        raise SystemExit("skyscraper biome tag reference mismatch")

    structure_set = json.loads((res / "data/corrosion/worldgen/structure_set/skyscrapers.json").read_text(encoding="utf-8"))
    placement = structure_set.get("placement", {})
    if placement.get("spacing") != 24 or placement.get("separation") != 8 or placement.get("salt") != 711024:
        raise SystemExit(f"skyscraper placement mismatch: {placement}")
    if structure_set.get("structures", [{}])[0].get("structure") != "corrosion:skyscraper":
        raise SystemExit("skyscraper structure-set target mismatch")

    biome_tag = json.loads((res / "data/corrosion/tags/worldgen/biomes/has_structure/skyscrapers.json").read_text(encoding="utf-8"))
    if len(biome_tag.get("values", [])) != 17:
        raise SystemExit(f"expected 17 skyscraper biome entries, found {len(biome_tag.get('values', []))}")

    template_pool = json.loads((res / "data/corrosion/worldgen/template_pool/skyscraper/start.json").read_text(encoding="utf-8"))
    locations = {
        entry.get("element", {}).get("location")
        for entry in template_pool.get("elements", [])
    }
    if locations != {
        "corrosion:skyscraper/tower_a",
        "corrosion:skyscraper/tower_b",
        "corrosion:skyscraper/tower_c",
    }:
        raise SystemExit(f"skyscraper template pool mismatch: {locations}")

    config_source = (java / "com/corrosion/Config.java").read_text(encoding="utf-8")
    if "weather.flakyToRustDryChance" not in config_source:
        raise SystemExit("dry flaky-rust config key mismatch")

    json_files = 0
    for p in res.rglob("*.json"):
        json.loads(p.read_text(encoding="utf-8-sig"))
        json_files += 1

    print(f"validated: mods={mods}, lang ok, {json_files} JSON files parse, worldgen + payload present")
    print(f"apply_024 complete: tree is Corrosion {VERSION}")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
