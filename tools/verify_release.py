#!/usr/bin/env python3
"""Verify the downloadable Founder plugin against its tracked release sources."""
import hashlib
import json
from pathlib import Path, PurePosixPath
import stat
import zipfile

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "downloads" / "founder.zip"
ROOT_FILES = (".codex-plugin/plugin.json", "plugin.json", "LICENSE", "README.md")
PACKAGE_DIRS = ("assets", "examples", "skills")


def package_files():
    files = {name: ROOT / name for name in ROOT_FILES}
    for dirname in PACKAGE_DIRS:
        for path in (ROOT / dirname).rglob("*"):
            if not path.is_file() or "__pycache__" in path.parts or path.suffix in (".pyc", ".pyo"):
                continue
            if path.is_symlink():
                raise ValueError(f"Symlink in package: {path}")
            files[path.relative_to(ROOT).as_posix()] = path
    return files


def verify():
    expected = package_files()
    with zipfile.ZipFile(ARCHIVE) as archive:
        infos = archive.infolist()
        names = [entry.filename for entry in infos]
        if len(set(names)) != len(names):
            raise ValueError("Duplicate archive paths")
        for entry in infos:
            path = PurePosixPath(entry.filename)
            if path.is_absolute() or ".." in path.parts or "\\" in entry.filename or entry.is_dir():
                raise ValueError(f"Unexpected archive path: {entry.filename}")
            if stat.S_ISLNK(entry.external_attr >> 16):
                raise ValueError(f"Archive symlink: {entry.filename}")
        if set(names) != set(expected):
            raise ValueError(f"Missing: {sorted(set(expected)-set(names))}; extra: {sorted(set(names)-set(expected))}")
        bad = archive.testzip()
        if bad:
            raise ValueError(f"CRC mismatch: {bad}")
        for name, source in expected.items():
            if archive.read(name) != source.read_bytes():
                raise ValueError(f"Archive differs from source: {name}")
        codex = json.loads(archive.read(".codex-plugin/plugin.json"))
        plugin = json.loads(archive.read("plugin.json"))
        if any(codex.get(key) != plugin.get(key) for key in ("name", "version", "license")):
            raise ValueError("Plugin manifests disagree")
        for interface in (codex["interface"], plugin["extensions"]["com.openai"]["interface"]):
            for key in ("logo", "composerIcon"):
                if interface[key] not in expected:
                    raise ValueError(f"Missing {key}: {interface[key]}")
        if "skills/founder/SKILL.md" not in expected:
            raise ValueError("Missing skill entry point")
    print(f"Founder {plugin['version']}: {len(expected)} files, exact source match, valid CRC")
    print(f"SHA256 {hashlib.sha256(ARCHIVE.read_bytes()).hexdigest()}  downloads/founder.zip")


if __name__ == "__main__":
    verify()
