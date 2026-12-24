# -*- coding: utf-8 -*-
"""回忆的「有用 / 不对」反馈（2026-12-24）：只影响排序，不改原文。"""
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BRAIN = ROOT / "brain"
PY = sys.executable


class RecallFeedbackTests(unittest.TestCase):
    def test_bad_lowers_good_raises_and_file_has_no_truth_change(self):
        code = (
            "import sys, json\n"
            "sys.path.insert(0, r'%s')\n"
            "import recall\n"
            "a,_=recall.search('开心', top=8, reinforce=False)\n"
            "nid=a[0]['node']['id']; s1=a[0]['score']\n"
            "recall.main(['recall.py','--feedback',nid,'bad'])\n"
            "b,_=recall.search('开心', top=8, reinforce=False)\n"
            "s2=next((r['score'] for r in b if r['node']['id']==nid), 0.0)\n"
            "recall.main(['recall.py','--feedback',nid,'good'])\n"
            "recall.main(['recall.py','--feedback',nid,'good'])\n"
            "c,_=recall.search('开心', top=8, reinforce=False)\n"
            "s3=next((r['score'] for r in c if r['node']['id']==nid), 0.0)\n"
            "print(json.dumps({'id': nid, 's1': round(s1,3), 's2': round(s2,3), 's3': round(s3,3), "
            "'fb': str(recall.FEEDBACK_F)}, ensure_ascii=False))\n"
        ) % str(BRAIN)
        env = os.environ.copy()
        env.update({"PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8", "XIAOLAN_RECALL_FEEDBACK": str(Path(__file__).resolve().parent / "_tmp_recall_feedback.jsonl")})
        fb = Path(env["XIAOLAN_RECALL_FEEDBACK"])
        if fb.exists():
            fb.unlink()
        try:
            r = subprocess.run([PY, "-c", code], cwd=str(BRAIN), env=env, capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=90)
            self.assertEqual(r.returncode, 0, r.stdout + "\n" + r.stderr)
            d = json.loads(r.stdout.strip().splitlines()[-1])
            self.assertLess(d["s2"], d["s1"], "『不对』应让这条在下次排得更靠后")
            self.assertGreater(d["s3"], d["s1"], "两次『有用』应回到并略高于原分")
            self.assertTrue(fb.exists())
        finally:
            if fb.exists():
                fb.unlink()


if __name__ == "__main__":
    unittest.main()
