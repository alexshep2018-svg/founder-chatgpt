#!/usr/bin/env python3
"""Verify the downloadable release against the checked-out source."""
import json
import subprocess
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[2]
ARCHIVE = ROOT / "downloads/founder.zip"
REQUIRED = {".codex-plugin/plugin.json", "plugin.json", "LICENSE", "README.md",
            "assets/founder-owl.png", "skills/founder/SKILL.md"}

def main():
    tracked = set(subprocess.check_output(
        ["git", "-C", str(ROOT), "ls-files", "-z"]
    ).decode("utf-8").split("\0")) - {""}
    expected = REQUIRED | {p for p in tracked if p.startswith(("skills/", "assets/", "examples/"))}
    with zipfile.ZipFile(ARCHIVE) as z:
        names = [i.filename for i in z.infolist() if not i.is_dir()]
        assert len(names) == len(set(names)), "duplicate ZIP members"
        assert not z.testzip(), "CRC failure"
        assert set(names) == expected, f"missing={expected-set(names)} extra={set(names)-expected}"
        for name in names:
            p = PurePosixPath(name)
            assert not p.is_absolute() and ".." not in p.parts and "\\" not in name, name
            assert z.read(name) == (ROOT / name).read_bytes(), f"stale member: {name}"
        legacy = json.loads(z.read(".codex-plugin/plugin.json"))
        modern = json.loads(z.read("plugin.json"))
        assert legacy["name"] == modern["name"] == "founder"
        assert legacy["version"] == modern["version"], "manifest version mismatch"
        for interface in (legacy["interface"], modern["extensions"]["com.openai"]["interface"]):
            for key in ("logo", "composerIcon"):
                assert interface[key].startswith("./"), f"{key} must start with ./ "
                assert interface[key].removeprefix("./") in expected, f"missing {key}"
        print(f"Founder {legacy['version']}: {len(names)} files verified against Git")
if __name__ == "__main__":
    main()
