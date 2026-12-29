# -*- coding: utf-8 -*-
"""MCP 协议层测试：真子进程 + 真 JSON-RPC（stdio）。

跳过策略：没装 mcp SDK 的机器上跳过（工具层测试仍会跑，保证核心逻辑不丢覆盖）。
"""
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROBE = os.path.join(ROOT, "tools", "mcp_probe.py")

try:
    import mcp  # noqa: F401
    HAS_MCP = True
except Exception:
    HAS_MCP = False


@unittest.skipUnless(HAS_MCP, "未安装 mcp SDK，跳过协议层测试")
class TestMcpProtocol(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
        cls.proc = subprocess.run([sys.executable, "-X", "utf8", PROBE],
                                  capture_output=True, text=True,
                                  encoding="utf-8", errors="replace",
                                  env=env, cwd=ROOT, timeout=300)

    def test_probe_passes(self):
        self.assertEqual(self.proc.returncode, 0,
                         "协议冒烟失败：\n" + (self.proc.stdout or "")[-2000:])
        self.assertIn("== RESULT: PASS", self.proc.stdout or "")

    def test_expected_cases_ran(self):
        # 26 条用例：握手/6 工具/机判/推定降级/引文/索引/课体/资源/提示/错误路径/stdout 干净
        self.assertGreaterEqual((self.proc.stdout or "").count("PASS  "), 20)
        self.assertNotIn("FAIL  ", self.proc.stdout or "")


if __name__ == "__main__":
    unittest.main()
