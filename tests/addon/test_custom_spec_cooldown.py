"""Regression coverage for truncated on-use cooldown descriptions."""
from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
LUA = shutil.which("lua") or shutil.which("luajit") or shutil.which("texlua")


@unittest.skipUnless(LUA, "Lua interpreter is required")
class CustomSpecCooldownTests(unittest.TestCase):
    def test_cooldown_parser(self):
        source = (REPO / "GearQuest" / "CustomSpec.lua").read_text(encoding="utf-8-sig")
        functions = []
        for name in ("ProcNum", "CooldownSeconds"):
            match = re.search(r"^local function " + name + r"\(.*?^end$", source, re.M | re.S)
            self.assertIsNotNone(match, name)
            functions.append(match.group())
        checks = """
local crown = "Use: Inflict 89 to 112 Fire damage to your current target and an additional 225 damage over 10 sec. Inflicts 2 times as much damage to Beast and Serpentine targets. (5 Min Cooldown"
assert(#crown == 180)
assert(CooldownSeconds(string.lower(crown) .. " ") == 300)
assert(CooldownSeconds(string.lower(crown .. ")") .. " ") == 300)
assert(CooldownSeconds(" (30 sec cooldown) ") == 30)
assert(CooldownSeconds(" (30 sec cooldown ") == 30)
assert(CooldownSeconds(" (30 sec cooldown incomplete ") == nil)
assert(CooldownSeconds(" no cooldown listed ") == nil)
"""
        with tempfile.TemporaryDirectory() as directory:
            script = Path(directory) / "cooldown_test.lua"
            script.write_text("\n".join(functions) + checks, encoding="utf-8")
            subprocess.run([LUA, str(script)], check=True, capture_output=True, text=True)


if __name__ == "__main__":
    unittest.main()
