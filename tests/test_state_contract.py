# -*- coding: utf-8 -*-
"""从 unittest 总入口转跑 Node 侧的 xiaolan.state.v1 契约测试。

    python -m unittest discover -s tests -v

Node 测试本身全部用临时目录里的合成状态，不读不写真身记忆/状态。
这里只调用 `node <file>`（单进程，不依赖 node:test 的子进程 runner）。
"""
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NODE_TEST = ROOT / "tests" / "test_state_contract.mjs"
VALIDATOR_CLI = ROOT / "tools" / "validate-state.mjs"


def run_node(args, timeout=180):
    node = shutil.which("node")
    if not node:
        raise unittest.SkipTest("node is not installed")
    return subprocess.run(
        [node, *args], cwd=str(ROOT), capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=timeout,
    )


class StateContractTest(unittest.TestCase):
    def test_node_state_contract_suite(self):
        r = run_node([str(NODE_TEST)])
        self.assertEqual(
            r.returncode, 0,
            "state contract tests failed\n" + r.stdout[-6000:] + "\n" + r.stderr[-2000:],
        )
        self.assertIn("passed", r.stdout)

    def test_validator_cli_on_fixtures(self):
        r = run_node([str(VALIDATOR_CLI), "fixtures/state.valid.json", "fixtures/state.invalid.json"])
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)  # 非法样例必须让 CLI 以非零退出
        self.assertIn("1/2 document(s) passed xiaolan.state.v1", r.stdout)
        self.assertRegex(r.stdout, r"PASS\s+fixtures[\\/]state\.valid\.json")
        self.assertRegex(r.stdout, r"FAIL\s+fixtures[\\/]state\.invalid\.json")


if __name__ == "__main__":
    unittest.main()
