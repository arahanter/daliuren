# -*- coding: utf-8 -*-
"""技能多端同步（tools/sync_skills.py）与 WorkBuddy 兼容性测试。

背景：同一份 SKILL.md 要同时供 DSH、WorkBuddy、Claude Code 读取；复制多份最容易
出现「改了一处忘了另一处」。这里钉两件事：
1) `sync_skills.py --check` 必须 rc 0（目标目录不存在时它自己 SKIP，不算失败）；
2) SKILL.md 的 frontmatter 必须含 name/description —— WorkBuddy 技能加载器认这两个键，
   缺了技能会静默不触发。
"""

import os
import re
import subprocess
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SYNC = os.path.join(ROOT, "tools", "sync_skills.py")
SRC_SKILL = os.path.join(os.path.expanduser("~"), ".agents", "skills", "daliuren-bifa", "SKILL.md")


class TestSkillsSync(unittest.TestCase):
    def test_sync_check_passes(self):
        r = subprocess.run([sys.executable, "-X", "utf8", SYNC, "--check"],
                           capture_output=True, text=True, encoding="utf-8",
                           errors="replace", cwd=ROOT, timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("全部一致", r.stdout)

    def test_skill_frontmatter(self):
        if not os.path.exists(SRC_SKILL):
            self.skipTest("本机无 DSH 技能目录")
        with open(SRC_SKILL, encoding="utf-8") as f:
            text = f.read()
        m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
        self.assertIsNotNone(m, "SKILL.md 缺 frontmatter")
        fm = m.group(1)
        self.assertRegex(fm, r"(?m)^name:\s*\S", "frontmatter 缺 name")
        self.assertRegex(fm, r"(?m)^description:\s*\S", "frontmatter 缺 description")


if __name__ == "__main__":
    unittest.main()
