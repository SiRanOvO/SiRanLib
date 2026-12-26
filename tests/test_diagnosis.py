"""Failure cases that must be caught before launching any game."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from compare import compare
from siranlib import LANGUAGES


class Diagnostics(unittest.TestCase):
    def test_offline_check_without_a_steam_install(self):
        import os
        with TemporaryDirectory(dir=ROOT) as tmp:
            out = Path(tmp)/'report'
            env = dict(os.environ, TINKERLANDS_DIR=str(Path(tmp)/'not-installed'))
            subprocess.run([sys.executable,'-B',ROOT/'build.py','--out-dir',tmp], check=True, capture_output=True)
            result = subprocess.run([sys.executable,'-B',ROOT/'diagnose.py','--offline','--package',
                                     Path(tmp)/'SiRanLib.zip','--output',out],env=env,capture_output=True)
            self.assertEqual(result.returncode,0,result.stderr)
            report = json.loads((out/'diagnosis.json').read_text(encoding='utf-8'))
            self.assertEqual(report['scripts'],{'SiRanLib.zip':['siranlib@main']})
            self.assertIsNone(report['steam_build'])
            self.assertEqual(report['runs'],[])

    def test_invalid_compatibility_set(self):
        with TemporaryDirectory(dir=ROOT) as tmp:
            a, b = [Path(tmp) / n for n in ('one.zip','two.zip')]
            for dest in (a,b):
                with ZipFile(dest,'w') as z:
                    for language in LANGUAGES:
                        if language != 'english' or dest == a:
                            z.writestr(language,'{}')
                    row = dict(key='One@main',id=403,code='asset_get_index ( %$%sprMissing%$% )')
                    z.writestr('scripts/One@main.json',json.dumps(row))
                    z.writestr('items/One@material.json','{"id":404,"key":"One@material",\n}')
            result = subprocess.run([sys.executable,'-B',ROOT/'diagnose.py','--package',a,'--package',b,
                                     '--output',Path(tmp)/'report'],capture_output=True)
            self.assertNotEqual(result.returncode,0)
            report = json.loads((Path(tmp)/'report/diagnosis.json').read_text(encoding='utf8'))
            self.assertFalse(report['runs'])
            for reason in ('english','duplicate script id','duplicate script key','duplicate item key One@material'):
                self.assertTrue(any(reason in text for text in report['issues']))
            self.assertEqual(report['assets']['one.zip'],['sprMissing'])

    def test_memory_comparison_requires_same_context(self):
        data = dict(calls=10,mean_us=100,max_us=210)
        stage = dict(complete=True,stage='start',memory=[],profiles=[dict(client='Test',samples={'draw':data})])
        report = dict(issues=[],runs=[stage],scenario=dict(language=8),steam_build='1',sha256={})
        with self.assertRaises(ValueError):
            compare(report,dict(report,scenario=dict(language=7)))
        after = dict(stage, profiles=[dict(client='Test',samples={'draw':dict(data,mean_us=320)})])
        self.assertIn('0.100 → 0.320 ms',compare(report,dict(report,runs=[after])))


if __name__ == '__main__':
    unittest.main()
