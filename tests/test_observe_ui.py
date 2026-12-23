# -*- coding: utf-8 -*-
"""从 unittest 总入口转跑观察窗的 Node 测试（纯数据映射 + 静态只读断言）。

    python -m unittest discover -s tests -v
"""
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NODE_TEST = ROOT / "tests" / "test_observe_ui.mjs"


class ObserveUiTest(unittest.TestCase):
    def test_node_observe_ui_suite(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not installed")
        r = subprocess.run(
            [node, str(NODE_TEST)], cwd=str(ROOT), capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=180,
        )
        self.assertEqual(
            r.returncode, 0,
            "observe UI tests failed\n" + r.stdout[-6000:] + "\n" + r.stderr[-2000:],
        )
        self.assertIn("passed", r.stdout)


if __name__ == "__main__":
    unittest.main()
