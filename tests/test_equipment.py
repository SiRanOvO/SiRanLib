"""Public builder and update checks for equipment; gameplay lives in run_equipment.py."""
import base64
import copy
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from test_starter import cli, ROOT
sys.path.insert(0,str(ROOT))
from updates import changes
from equipment_native import export_layout, compare_layout


class Equipment(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory(dir=ROOT)
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)

    def test_static_project_and_generated_fields(self):
        independent=self.root/'local'
        shared=self.root/'shared'
        for path,opts in [(independent,[]),(shared,['--shared'])]:
            cli('new_mod.py','walk',path,'--example-equipment',*opts)
            cli('build.py',cwd=path)
        with ZipFile(independent/'walk_1.0.0.zip') as a, ZipFile(shared/'walk_1.0.0.zip') as b:
            self.assertNotIn('siranlib.json',a.namelist())
            self.assertNotIn('items/walk@echo.json',a.namelist())
            for member in ('items/walk@windstep.json','items/walk@last_stand.json','buffs/walk@last_stand_stats.json'):
                self.assertEqual(a.read(member),b.read(member))
            wind=json.loads(b.read('buffs/walk@windstep_stats.json'))
            self.assertEqual(wind['speed_additive'],0.15)
            self.assertIn({'ID':3,'key':'speed_additive'},json.loads(base64.b64decode(wind['compiled'])))
            self.assertIn('advanceEffect',json.loads(b.read('siranlib.json'))['needsApi'])
            self.assertIn('scripts/'+json.loads(b.read('buffs/walk@echo_onHit.json'))['cs_onbuffupdate']+'.json',b.namelist())
        missing=cli('dependencies.py',shared,expected=1)
        self.assertIn('SiRanLib.zip',missing)
        cli('build.py','--out-dir',shared)
        cli('dependencies.py',shared)
        source=shared/'src/content.json'
        data=json.loads(source.read_text(encoding='utf-8'))
        (independent/'src/content.json').write_text(json.dumps(data),encoding='utf-8')
        self.assertIn('--shared',cli('build.py',cwd=independent,expected=1))
        data['items']['walk:windstep']['stats']['movementSpeedPercent']=22
        source.write_text(json.dumps(data),encoding='utf-8')
        cli('build.py',cwd=shared)
        with ZipFile(shared/'walk_1.0.0.zip') as b:
            self.assertEqual(json.loads(b.read('buffs/walk@windstep_stats.json'))['speed_additive'],.22)
            self.assertIn('22%',json.loads(b.read('items/walk@windstep.json'))['description'])
            self.assertIn('移动速度+22%',json.loads(b.read('scripts/walk@main.json'))['code'])

    def test_sets_and_invalid_declarations_leave_good_package_intact(self):
        project=self.root/'gear'
        cli('new_mod.py','ember',project,'--shared')
        path=project/'src/content.json'
        original=json.loads((ROOT/'tests/equipment_extra.json').read_text(encoding='utf-8'))
        path.write_text(json.dumps(original),encoding='utf-8')
        cli('build.py',cwd=project)
        package=project/'ember_1.0.0.zip'
        reference=package.read_bytes()
        with ZipFile(package) as z:
            cap=json.loads(z.read('items/ember@cap.json'))
            self.assertEqual(cap['set_requirements'],'[[ember@coat],[ember@legs]]')
            self.assertNotIn('description',cap)
            self.assertNotIn('set_buff',json.loads(z.read('items/ember@coat.json')))
            self.assertEqual(json.loads(z.read('items/ember@charm.json'))['buff_list'],'[[9],[9],[ember@charm_stats]]')
            bonus=json.loads(z.read('buffs/ember@chorus_set.json'))
            self.assertEqual({f['key'] for f in json.loads(base64.b64decode(bonus['compiled']))},
                             {'summon_damage','musical_damage','musical_crit_chance'})
        for case in ('typo','missing','repeat','threshold','window','wrong_slot','self_limit','bad_buff','no_heal'):
            with self.subTest(case=case):
                data=copy.deepcopy(original)
                items=data['items']
                if case=='typo': items['ember:charm']['stats']['speedBonus']=5
                if case=='missing': data['sets']['ember:chorus']['pieces'][0]='ember:gone'
                if case=='repeat': data['sets']['ember:chorus']['pieces'].append('ember:legs')
                if case=='threshold': items['ember:charm']['condition']={'healthBelowPercent':101}
                if case=='window': items['ember:counter']['onHurt']['windowSeconds']=0
                if case=='wrong_slot': items['ember:cap']['onHit']={'heal':1}
                if case=='self_limit': items['ember:charm']['condition']={'healthBelowPercent':20}
                if case=='bad_buff': items['ember:charm']['effects']=['tinkerlands:unknown_buff']
                if case=='no_heal': del items['ember:counter']['onHurt']['heal']
                path.write_text(json.dumps(data),encoding='utf-8')
                msg=cli('build.py',cwd=project,expected=1)
                self.assertIn('ember',msg)
                self.assertNotIn('Traceback',msg)
                self.assertEqual(package.read_bytes(),reference)

    def test_update_reports_buff_changes_and_regenerates_stock_names(self):
        old=dict(steam_build='1',sha256={},assets={},absent=[],assets_checked=True,issues=[],runs=[dict(complete=True)],
                 layout=dict(fields={'BUFF':{'crit_chance':7},'BUFF_EVENT':{'passive':0,'onHit':7,'onHurt':1}},
                 rows={'BUFF':{'mp_max_100':9,'test@effect':1001},'ITEM':{},'RECIPE':{},'INTERACTABLE':{}}))
        now=copy.deepcopy(old)
        now['steam_build']='2'
        now['layout']['fields']['BUFF']['crit_chance']=8
        now['layout']['fields']['BUFF_EVENT']['onHit']=10
        now['layout']['rows']['BUFF'].update(mp_max_100=10,other=9)
        diff=changes(old,now)
        for name in ('BUFF.crit_chance','BUFF_EVENT.onHit','mp_max_100'):
            self.assertTrue(any(name in line for line in diff['alerts']))
        self.assertEqual(export_layout(now)['stock'],{'mp_max_100':10,'other':9})
        mismatch=compare_layout(export_layout(now),export_layout(old))
        self.assertEqual(mismatch['added'],['tinkerlands:other'])
        self.assertEqual(len(mismatch['changed']),3)
        self.assertIn('BUFF_EVENT:onHit  7 → 10',mismatch['changed'])
        now['issues'].append('incomplete')
        with self.assertRaises(ValueError): export_layout(now)


if __name__=='__main__':
    unittest.main()
