# -*- coding: utf-8 -*-
"""回忆的同义词 / 错别字兜底（2026-12-24）：只扩候选，不改事实。"""
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BRAIN = ROOT / "brain"
PY = sys.executable


class RecallQueryExpandTests(unittest.TestCase):
    def _run(self, code):
        env = os.environ.copy()
        env.update({"PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"})
        r = subprocess.run([PY, "-c", code], cwd=str(BRAIN), env=env, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=90)
        self.assertEqual(r.returncode, 0, r.stdout + "\n" + r.stderr)
        return json.loads(r.stdout.strip().splitlines()[-1])

    def test_synonyms_added_at_lower_weight(self):
        code = (
            "import sys, json\n"
            "sys.path.insert(0, r'%s')\n"
            "import recall\n"
            "kw = recall.G.get('keyword_index') or {}\n"
            "out = dict(recall.expand_tokens([('开心', 2.4)], kw))\n"
            "print(json.dumps({'gaoxing': out.get('高兴'), 'kaixin': out.get('开心'), 'notes': recall._LAST_EXPANSIONS}, ensure_ascii=False))\n"
        ) % str(BRAIN)
        d = self._run(code)
        self.assertAlmostEqual(d["kaixin"], 2.4)
        self.assertIsNotNone(d["gaoxing"])
        self.assertLess(d["gaoxing"], d["kaixin"])
        self.assertTrue(any("开心→高兴" in x for x in d["notes"]))

    def test_typo_fallback_finds_neighbor_and_no_expand_does_not(self):
        # 用一份合成的小索引来测「错别字兜底」本身：不依赖真实记忆里有没有出现过这个词
        # （2026-12-24 下午，真实记忆里已经写了「午修」这个例子，不能再拿它当“索引里没有”的错字）。
        code = (
            "import sys, json\n"
            "sys.path.insert(0, r'%s')\n"
            "import recall\n"
            "kw = {'午休': [0, 2, 3], '午睡': [1], '午饭': [4], '主': [5]}\n"
            "out = dict(recall.expand_tokens([('午修', 2.4)], kw))\n"
            "notes = recall._LAST_EXPANSIONS[:8]\n"
            "out_no = dict(recall.expand_tokens([('午修', 2.4)], kw, expand=False))\n"
            "print(json.dumps({'has_wuxiu': '午休' in out, 'w': out.get('午休'), 'no': out_no, 'notes': notes}, ensure_ascii=False))\n"
        ) % str(BRAIN)
        d = self._run(code)
        self.assertTrue(d["has_wuxiu"], "错别字「午修」应能找到「午休」候选")
        self.assertAlmostEqual(d["w"], 2.4 * 0.35, places=3)
        self.assertNotIn("午休", d["no"], "关掉 expand 就不该有兜底候选")
        self.assertTrue(any("午修→午休" in x for x in d["notes"]))


if __name__ == "__main__":
    unittest.main()
