"""Acceptance tests for project creation, update comparisons and recovery."""
from contextlib import chdir, redirect_stderr
import copy
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from backup import catalog, snapshot, restore, verify
from new_mod import create
from updates import changes, previous, read_baseline, update_report


class ContentAndRecovery(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory(dir=ROOT)
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name)

    def test_isolated_restore_and_damage(self):
        game = self.base/'fixture'
        (game/'worlds/a').mkdir(parents=True)
        (game/'players').mkdir()
        (game/'players/slot.player').write_bytes(b'character')
        (game/'worlds/a/main.tsav').write_bytes(b'world')
        (game/'useroptions.conf').write_bytes(b'options')
        (game/'jei.cache').write_bytes(b'cache')
        with chdir(self.base):
            self.assertEqual(set(catalog(Path('fixture'))),
                             {'players/slot.player','worlds/a/main.tsav','useroptions.conf'})
        archive = snapshot(game, self.base/'safe')
        restored = self.base/'copy'
        restore(archive, restored)
        self.assertEqual((restored/'worlds/a/main.tsav').read_bytes(),b'world')
        self.assertEqual((restored/'players/slot.player').read_bytes(),b'character')
        self.assertFalse((restored/'jei.cache').exists())
        (restored/'useroptions.conf').write_bytes(b'new')
        with self.assertRaises(ValueError):
            restore(archive, restored)
        self.assertEqual((restored/'useroptions.conf').read_bytes(),b'new')
        broken = self.base/'broken.zip'
        with ZipFile(archive) as original, ZipFile(broken,'w') as out:
            for name in original.namelist():
                out.writestr(name,b'bad' if name.endswith('.tsav') else original.read(name))
        with self.assertRaises(ValueError):
            restore(broken,self.base/'empty')
        self.assertFalse((self.base/'empty').exists())
        self.assertEqual(len(verify(archive)['files']),3)

    def test_content_build_and_offline_mode(self):
        project = self.base/'Joinery'
        create(project,'Joinery',64410,False,True)
        build = [sys.executable,'-B','build.py']
        subprocess.run(build, cwd=project, check=True, capture_output=True)
        package = project/'Joinery_1.0.0.zip'
        with ZipFile(package) as z:
            self.assertEqual(z.read('LICENSE-SiRanLib.txt'), (ROOT/'LICENSE').read_bytes())
            seat = json.loads(z.read('items/Joinery@seat.json'))
            self.assertEqual(seat['type'],'Building')
            self.assertEqual(seat['key'],'Joinery@seat')
            self.assertNotIn('@CONTENT@',json.loads(z.read('scripts/Joinery@main.json'))['code'])
        previous = package.read_bytes()
        path = project/'src/content.json'
        original = json.loads(path.read_text(encoding='utf8'))
        for case in ('collision','unknown','count','multi','owner','alias','double_cost'):
            data = copy.deepcopy(original)
            recipe = data['recipes']['Joinery:cut_pegs']
            if case=='collision': data['items']['Joinery:peg']['id']=64410
            if case=='unknown': recipe['output']='Joinery:unknown'
            if case=='count': recipe['needs']['tinkerlands:wood']=0
            if case=='multi': recipe['amount']=2
            if case=='owner': data['items']['Elsewhere:peg']=data['items'].pop('Joinery:peg')
            if case=='alias': data['items']['peg']=data['items']['Joinery:peg']
            if case=='double_cost': recipe['needs']['wood']=1
            path.write_text(json.dumps(data),encoding='utf8')
            self.assertNotEqual(subprocess.run(build,cwd=project,capture_output=True).returncode,0)
            self.assertEqual(package.read_bytes(),previous)

    def test_named_items_survive_reorder_and_keep_existing_keys(self):
        project = self.base/'gregtech'
        create(project,'gregtech')
        machine = dict(name=['Machine','机器'], icon='sprItemWood')
        legacy = dict(id=64426, name=['Legacy','旧物品'], icon='sprItemWood')
        recipe = dict(output='gregtech:machine', needs={'@part':1, 'tinkerlands:wood':2})

        def build(items):
            data = dict(items=items, recipes={'make':recipe})
            (project/'src/content.json').write_text(json.dumps(data),encoding='utf-8')
            subprocess.run([sys.executable,'-B','build.py'],cwd=project,check=True,capture_output=True)
            with ZipFile(project/'gregtech_1.0.0.zip') as z:
                return {e:json.loads(z.read(e)) for e in z.namelist() if e.endswith('.json')}

        first = build({'gregtech:machine':machine, 'part':legacy})
        machine['name'] = ['New label','新名称']
        second = build({'part':legacy, 'gregtech:other':machine, 'gregtech:machine':machine})
        self.assertEqual(len({r['id'] for r in second.values()}),len(second))
        for member, old in first.items():
            row = second[member]
            self.assertEqual((row['key'],row['id']), (old['key'],old['id']))
            self.assertIs(type(row['id']),int)
            self.assertGreater(row['id'],0)
        self.assertEqual(second['items/gregtech@part.json']['id'],64426)
        self.assertEqual(second['items/gregtech@machine.json']['key'],'gregtech@machine')
        self.assertEqual(second['items/gregtech@machine.json']['name'],'New label')

    def test_settings_alone_cannot_be_restored_as_a_game_save(self):
        archive = self.base/'settings.zip'
        data = b'{}'
        manifest = dict(format=1,files={'useroptions.conf':sha256(data).hexdigest()})
        with ZipFile(archive,'w') as z:
            z.writestr('snapshot.json',json.dumps(manifest))
            z.writestr('save/useroptions.conf',data)
        with self.assertRaisesRegex(ValueError,'角色或世界'):
            restore(archive,self.base/'restored')
        self.assertFalse((self.base/'restored').exists())

    def test_number_reassignment_and_schema_change(self):
        old = dict(steam_build='1',sha256={'A.zip':'a'},assets={'A.zip':['sprite']},absent=[],
                   layout=dict(fields={'ITEM':{'key':1}}, rows={'INTERACTABLE':{'A@seat':1,'A@bench':2}}))
        new = copy.deepcopy(old)
        new['steam_build']='2'
        new['absent']=['sprite']
        new['layout']['fields']['ITEM']['key']=3
        new['layout']['rows']['INTERACTABLE']={'A@bench':1,'A@seat':2}
        diff=changes(old,new)
        self.assertTrue(any('A@seat' in s and 'A@bench' in s for s in diff['alerts']))
        self.assertTrue(any('ITEM.key' in s for s in diff['alerts']))
        self.assertTrue(any('sprite' in s for s in diff['alerts']))
        self.assertEqual(changes(old,old),dict(notes=[],alerts=[]))

    def test_upgrade_warns_about_placed_objects_before_inventory(self):
        before = dict(steam_build='1', sha256={'Kit_1.zip':'a'}, scripts={'Kit_1.zip':['Kit@main']},
                      assets={}, absent=[], assets_checked=True, installed_check=True, issues=[],
                      runs=[dict(complete=True)], layout=dict(fields={'ITEM':{'quantity_max':6}},
                      rows={'ITEM':{'Kit@peg':2990}, 'RECIPE':{},
                            'INTERACTABLE':{'Kit@bench':2275, 'Kit@removed':2499}}))
        first = self.base/'check-1'/'diagnosis.json'
        first.parent.mkdir()
        first.write_text(json.dumps(before),encoding='utf8')
        now = copy.deepcopy(before)
        now.update(steam_build='2', sha256={'Kit_2.zip':'b'}, scripts={'Kit_2.zip':['Kit@main']})
        now['layout']['rows'] = {'ITEM':{'Kit@peg':3029}, 'RECIPE':{}, 'INTERACTABLE':{'Kit@bench':2336}}
        now['layout']['slots'] = {'ITEM':{'2990':'wall_xmas_block_blue'},
                                  'INTERACTABLE':{'2275':'spawner_mineral_spider_02','2499':None}}
        now['layout']['fields']['ITEM_INSTANCE'] = {'quantity':126}
        lines = update_report(now, first)
        self.assertIn('旧地图', lines[0])
        self.assertIn('Kit@bench 编号 2275 → 2336', lines[1])
        self.assertIn('spawner_mineral_spider_02', lines[1])
        self.assertIn('原编号已无对应的键', lines[2])
        self.assertIn('wall_xmas_block_blue', lines[3])
        self.assertIn('更换包  Kit_1.zip → Kit_2.zip', lines)
        self.assertTrue(any('旧报告未记录' in line for line in lines))
        self.assertEqual(len(now['comparison']['alerts']),3)
        second = self.base/'check-2'/'diagnosis.json'
        second.parent.mkdir()
        second.write_text(json.dumps(now),encoding='utf8')
        self.assertEqual(previous(self.base), first)
        interrupted = self.base/'check-3'/'diagnosis.json'
        interrupted.parent.mkdir()
        interrupted.write_text('{"steam_build":"2","runs":[',encoding='utf8')
        with redirect_stderr(StringIO()) as notice:
            self.assertEqual(previous(self.base), first)
        self.assertIn('check-3',notice.getvalue())
        with self.assertRaises(ValueError):
            read_baseline(interrupted)

    def test_instance_quantity_moves_without_changing_stack_limit(self):
        old = dict(steam_build='1', sha256={}, assets={}, absent=[],
                   layout=dict(fields={'ITEM':{'quantity_max':6},'ITEM_INSTANCE':{'quantity':125}}, rows={}))
        new = copy.deepcopy(old)
        new['layout']['fields']['ITEM_INSTANCE']['quantity'] = 126
        warning, = changes(old,new)['alerts']
        self.assertIn('E_ITEM_DATA.quantity', warning)
        self.assertIn('125 → 126', warning)


if __name__=='__main__':
    unittest.main()
