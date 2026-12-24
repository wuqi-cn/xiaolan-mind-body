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
        code = (
            "import sys, json\n"
            "sys.path.insert(0, r'%s')\n"
            "import recall\n"
            "kw = recall.G.get('keyword_index') or {}\n"
            "out = dict(recall.expand_tokens([('午修', 2.4)], kw))\n"
            "a, _ = recall.search('午修', top=5, reinforce=False)\n"
            "b, _ = recall.search('午修', top=5, reinforce=False, expand=False)\n"
            "print(json.dumps({'has_wuxiu': '午休' in out, 'n_expand': len(a), 'n_noexpand': len(b), 'notes': recall._LAST_EXPANSIONS[:8]}, ensure_ascii=False))\n"
        ) % str(BRAIN)
        d = self._run(code)
        self.assertTrue(d["has_wuxiu"], "错别字「午修」应能找到「午休」候选")
        self.assertGreater(d["n_expand"], 0)
        self.assertEqual(d["n_noexpand"], 0)


if __name__ == "__main__":
    unittest.main()
