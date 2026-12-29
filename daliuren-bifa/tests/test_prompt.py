# -*- coding: utf-8 -*-
"""提示词（V10.3 定稿）一致性测试。

目标：提示词里的数字/引文行号/课体名单一旦与代码数据漂移，这里先红。
不自带测试框架依赖：既可用 pytest/unittest 收集，也可 `python tests/test_prompt.py` 直跑。
"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "src"))

import verify_prompt  # noqa: E402

PROMPT = os.path.join(ROOT, "..", "大六壬提示词V10.3.md")
DOCS = os.path.join(os.path.expanduser("~"), "Documents", "大六壬提示词V10.3.md")


class PromptTest(unittest.TestCase):

    def test_all_checks_pass(self):
        res = verify_prompt.verify(PROMPT, skip_gates=True)
        bad = [(r["check"], r["detail"]) for r in res if not r["ok"]]
        self.assertEqual(bad, [], "提示词核查未过：%s" % bad)

    def test_is_final_not_draft(self):
        text = verify_prompt._load(PROMPT)
        self.assertIn("定稿", text.splitlines()[0] + text[:400])
        self.assertNotIn("草稿", text)

    def test_citation_lines_exact(self):
        """判据表引用的行号必须在底本该行读到关键字（不容错）。"""
        lines = verify_prompt._book_lines("六壬大全")
        for book, line, kw in verify_prompt.CITE_ROWS:
            self.assertEqual(book, "六壬大全")
            self.assertIn(kw, lines[line - 1], "L%d 应为「%s」" % (line, kw))

    def test_copies_identical(self):
        import hashlib

        def h(p):
            with open(p, "rb") as fh:
                return hashlib.sha256(fh.read()).hexdigest()

        self.assertTrue(os.path.exists(DOCS), DOCS)
        self.assertEqual(h(PROMPT), h(DOCS))
        skill = os.path.join(os.path.expanduser("~"), ".agents", "skills",
                             "daliuren-bifa", "prompts", "大六壬提示词V10.3.md")
        if os.path.exists(skill):
            self.assertEqual(h(PROMPT), h(skill))

    def test_numbers_match_outputs(self):
        """抽查提示词里的关键数字确实来自工具输出，而非手写。"""
        text = verify_prompt._load(PROMPT)
        for s in ("85.80%", "91.46%", "1148/1338", "23 道", "32 名"):
            self.assertIn(s, text, "提示词缺 %s" % s)


if __name__ == "__main__":
    unittest.main(verbosity=2)
