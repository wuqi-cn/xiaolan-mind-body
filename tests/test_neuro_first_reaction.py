# -*- coding: utf-8 -*-
"""神经电·第一反应（2026-12-24 小试）：只读显著性 + 不坍缩 + 接进工作记忆。"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NEURO_DIR = ROOT / "mind" / "neuro"
MIND_DIR = ROOT / "mind"
PY = sys.executable


class NeuroSalienceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="xl-neuro-react-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))
        (self.tmp / "neuro").mkdir(parents=True, exist_ok=True)
        (self.tmp / "mind").mkdir(parents=True, exist_ok=True)
        (self.tmp / "brain").mkdir(parents=True, exist_ok=True)
        self.env = os.environ.copy()
        self.env.update({"XIAOLAN_NEURO_DIR": str(self.tmp / "neuro"), "XIAOLAN_MIND_DIR": str(self.tmp / "mind"),
                         "XIAOLAN_BRAIN_DIR": str(self.tmp / "brain"), "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"})

    def _run(self, code, cwd=MIND_DIR):
        r = subprocess.run([PY, "-c", code], cwd=str(cwd), env=self.env, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=90)
        self.assertEqual(r.returncode, 0, r.stdout + "\n" + r.stderr)
        return json.loads(r.stdout.strip().splitlines()[-1])

    def test_salience_differs_and_readonly(self):
        code = (
            "import sys, json, os, numpy as np\n"
            "sys.path.insert(0, r'%s')\n"
            "import neuro\n"
            "kinds=['praise','shy','threat','rest','calm','reject','success']\n"
            "rows=[]; sals=[]\n"
            "for k in kinds:\n"
            "    for sd in (1,2):\n"
            "        last=neuro.run_trial('主人和小澜说话', kind=k, intensity=0.7, seed=sd, persist=False)\n"
            "        rows.append(last['neuron_rates']); sals.append(last['salience'])\n"
            "X=np.array(rows); Xc=X-X.mean(0); sv=np.linalg.svd(Xc,compute_uv=False); p=sv**2/(sv**2).sum()\n"
            "eff=float(np.exp(-(p*np.log(p+1e-12)).sum()))\n"
            "print(json.dumps({'min':min(sals),'max':max(sals),'eff':eff,'state_exists':os.path.exists(neuro.STATE_F)}))\n"
        ) % str(NEURO_DIR)
        d = self._run(code)
        self.assertGreater(d["max"] - d["min"], 0.10, "不同事件的第一反应应能拉开差距")
        self.assertGreater(d["eff"], 3.0, "不同事件不应坍缩成同一个放电图案")
        self.assertFalse(d["state_exists"], "persist=False 不应写 neuro_state.json")

    def test_do_appraise_records_neuro_salience(self):
        code = (
            "import sys, json\n"
            "sys.path.insert(0, r'%s')\n"
            "import mind\n"
            "st=mind.load_state()\n"
            "mind.do_appraise(st, '主人夸小澜真棒', 'praise', 0.8)\n"
            "ev=[json.loads(x) for x in mind.EVENTS_F.read_text(encoding='utf-8').splitlines() if x.strip()][-1]\n"
            "print(json.dumps({'sal': ev.get('neuro_salience'), 'ar': ev.get('neuro_arousal'), 'wm': [w.get('salience') for w in st.get('working_memory', [])][:2]}, ensure_ascii=False))\n"
        ) % str(MIND_DIR)
        d = self._run(code)
        self.assertIsNotNone(d["sal"])
        self.assertGreaterEqual(d["sal"], 0.0)
        self.assertLessEqual(d["sal"], 1.0)
        self.assertIsNotNone(d["ar"])

    def test_body_modulators_bridge_override(self):
        code = (
            "import sys, json\n"
            "sys.path.insert(0, r'%s')\n"
            "import neuro\n"
            "body={'hormones': {'多巴胺': 0.91, '血清素': 0.55, '催产素': 0.62, '去甲肾上腺素': 0.44, '内啡肽': 0.4, '褪黑素': 0.1, '皮质醇': 0.2}}\n"
            "mm=neuro.modulators_from_body(body)\n"
            "last=neuro.run_trial('主人和小澜说话', kind='calm', intensity=0.7, seed=3, persist=False, mod_override=mm)\n"
            "print(json.dumps({'dop': mm['多巴胺'], 'nor': mm['去甲肾上腺素'], 'after_dop': last['modulators']['多巴胺'], 'has_sal': 'salience' in last}))\n"
        ) % str(NEURO_DIR)
        d = self._run(code)
        self.assertAlmostEqual(d["dop"], 0.91, places=2)
        self.assertAlmostEqual(d["nor"], 0.44, places=2)
        self.assertGreater(d["after_dop"], 0.8, "运行时应使用身体给的调质，而不是旧的 state 调质")
        self.assertTrue(d["has_sal"])


if __name__ == "__main__":
    unittest.main()
