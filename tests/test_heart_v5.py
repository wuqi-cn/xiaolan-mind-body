# -*- coding: utf-8 -*-
"""心 v5（2026-12-24）：更细的情绪 + 四个 appraisal 维度 + 身体质感。"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MIND_DIR = ROOT / "mind"
PY = sys.executable


class HeartV5Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="xl-heart-v5-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))
        (self.tmp / "mind").mkdir(parents=True, exist_ok=True)
        (self.tmp / "brain").mkdir(parents=True, exist_ok=True)
        self.env = os.environ.copy()
        self.env.update({"XIAOLAN_MIND_DIR": str(self.tmp / "mind"), "XIAOLAN_BRAIN_DIR": str(self.tmp / "brain"),
                         "XIAOLAN_NEURO_DIR": str(self.tmp / "neuro"), "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"})

    def _run(self, code):
        r = subprocess.run([PY, "-c", code], cwd=str(MIND_DIR), env=self.env, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=90)
        self.assertEqual(r.returncode, 0, r.stdout + "\n" + r.stderr)
        return json.loads(r.stdout.strip().splitlines()[-1])

    def test_new_kinds_and_texture(self):
        code = (
            "import sys, json\n"
            "sys.path.insert(0, r'%s')\n"
            "import mind\n"
            "out = {'n_kinds': len(mind.KINDS), 'has': all(k in mind.KINDS for k in ('relief','moved','disappointed','helpless','heartache','awkward','ashamed'))}\n"
            "st = mind.load_state(); mind.do_appraise(st, '终于松了一口气', 'relief', 0.7)\n"
            "e = st['episodes'][-1]\n"
            "out.update({'label': st['affect']['label'], 'texture': st['affect'].get('texture', []), 'compound': e.get('compound'), 'dims': e.get('dims')})\n"
            "print(json.dumps(out, ensure_ascii=False))\n"
        ) % str(MIND_DIR)
        d = self._run(code)
        self.assertGreaterEqual(d["n_kinds"], 35)
        self.assertTrue(d["has"])
        self.assertIn("松了一口气", d["label"])
        self.assertTrue(any("胸口" in t for t in d["texture"]))
        self.assertTrue(d["dims"] and "care" in d["dims"] and "agency" in d["dims"])

    def test_dims_change_compound_label(self):
        code = (
            "import sys, json\n"
            "sys.path.insert(0, r'%s')\n"
            "import mind\n"
            "st = mind.load_state()\n"
            "out = {}\n"
            "mind.do_appraise(st, '等的人没来', 'loss', .8, dims={'care': .9, 'unexpected': .3, 'control': .1, 'agency': 'world'})\n"
            "out['helpless'] = st['episodes'][-1].get('compound')\n"
            "mind.do_appraise(st, '突然被吓到', 'threat', .8, dims={'care': .9, 'unexpected': .9, 'control': .3, 'agency': 'other'})\n"
            "out['shock'] = st['episodes'][-1].get('compound')\n"
            "mind.do_appraise(st, '是我搞砸的', 'failure', .8, dims={'care': .9, 'unexpected': .2, 'control': .3, 'agency': 'self'})\n"
            "out['selfblame'] = st['episodes'][-1].get('compound')\n"
            "out['shades'] = st['affect'].get('shades', [])\n"
            "print(json.dumps(out, ensure_ascii=False))\n"
        ) % str(MIND_DIR)
        d = self._run(code)
        self.assertIn("无奈", d["helpless"])
        self.assertIn("措手不及", d["shock"])
        self.assertEqual(d["selfblame"], "懊恼")
        self.assertTrue(all("dims" in s for s in d["shades"] if s.get("kind")))

    def test_dims_default_do_not_break_single_kind(self):
        code = (
            "import sys, json\n"
            "sys.path.insert(0, r'%s')\n"
            "import mind\n"
            "st = mind.load_state(); mind.do_appraise(st, '主人夸小澜真棒', 'praise', .8)\n"
            "print(json.dumps({'label': st['affect']['label'], 'texture': st['affect'].get('texture', []), 'compound': st['episodes'][-1].get('compound')}, ensure_ascii=False))\n"
        ) % str(MIND_DIR)
        d = self._run(code)
        self.assertEqual(d["label"], "被夸的高兴")
        self.assertEqual(d["compound"], "被夸的高兴")
        self.assertTrue(d["texture"])

    def test_autosettle_picks_richer_kinds(self):
        code = (
            "import sys, json\n"
            "sys.path.insert(0, r'%s')\n"
            "import autosettle\n"
            "pairs = [('你让我失望','disappointed'),('心疼你','heartache'),('还好你没事','relief'),('好感动','moved'),('有你真好','reassured'),('你真笨','scold'),('不想理你了','reject'),('不要你了','threat')]\n"
            "got = {t: [h.get('kind') for h in autosettle.analyze(t)['hits'] if h['intent']=='appraise'] for t, _ in pairs}\n"
            "print(json.dumps({'got': got, 'neutral': autosettle.analyze('今天天气不错')['hits'], 'negated': [h for h in autosettle.analyze('你没有不要我')['hits'] if h['intent']=='appraise']}, ensure_ascii=False))\n"
        ) % str(MIND_DIR)
        d = self._run(code)
        for text, kind in [("你让我失望", "disappointed"), ("心疼你", "heartache"), ("还好你没事", "relief"),
                           ("好感动", "moved"), ("有你真好", "reassured"), ("你真笨", "scold"),
                           ("不想理你了", "reject"), ("不要你了", "threat")]:
            self.assertIn(kind, d["got"][text], text)
        self.assertEqual(d["neutral"], [])
        self.assertEqual(d["negated"], [])


if __name__ == "__main__":
    unittest.main()
