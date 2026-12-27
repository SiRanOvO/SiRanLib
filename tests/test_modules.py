"""End-to-end selection, refresh and packaging checks for projects outside the SDK."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from test_starter import ROOT, cli


class Modules(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory(dir=ROOT)
        self.addCleanup(work.cleanup)
        self.project = Path(work.name)/'Small Mod'
        self.config = self.project/'siranlib.json'
        self.package = self.project/'small_1.0.0.zip'

    def change(self, **changes):
        data = json.loads(self.config.read_bytes())
        data.update(changes)
        self.config.write_bytes(json.dumps(data).encode())

    def build(self):
        cli('build.py', cwd=self.project)
        with ZipFile(self.package) as z:
            return json.loads(z.read('scripts/small@main.json'))['code']

    def test_events_only_preserves_unselected_files_and_owned_code(self):
        cli('new_mod.py', 'small', self.project, '--modules', 'events')
        source = self.project/'src'
        self.assertEqual({p.name for p in source.glob('*.gml')}, {'main.gml', 'events.gml'})
        self.assertFalse(any((self.project/n).exists() for n in ('content.py','dependencies.py','equipment.py',
                                                                  'equipment_native.py','equipment-layout.json')))
        script = self.build()
        self.assertIn('function small_Listen(',script)
        self.assertNotIn('small_KeyNotice(',script)
        self.assertNotIn('small_CreatePanel(',script)
        self.assertNotIn('small_ReadRecord(',script)
        with ZipFile(self.package) as z:
            self.assertNotIn('siranlib.json', z.namelist())
            self.assertEqual(z.read('LICENSE-SiRanLib.txt'), (ROOT/'LICENSE').read_bytes())
        (source/'records.gml').write_text('// private code', encoding='utf8')
        (self.project/'equipment.py').write_text('raise RuntimeError()', encoding='utf8')
        events = source/'events.gml'
        expected = events.read_bytes()
        events.write_bytes(b'// changed')
        keep = [self.config,self.project/'build.py',source/'main.gml',source/'records.gml',
                self.project/'equipment.py',self.package]
        before = [p.read_bytes() for p in keep]
        check = ['sync.py','--starter',self.project]
        listed = cli(*check, '--list', expected=1)
        self.assertIn('src/events.gml',listed)
        self.assertNotIn('records.gml',listed)
        self.assertNotIn('equipment.py',listed)
        self.assertEqual(events.read_bytes(), b'// changed')
        cli(*check,'--write')
        cli(*check)
        self.assertEqual(events.read_bytes(),expected)
        self.assertEqual(before,[p.read_bytes() for p in keep])
        self.assertEqual(script,self.build())

    def test_switch_selection_keeps_old_files_out_of_zip_and_resolves_dependencies(self):
        cli('new_mod.py','small',self.project,'--modules','records')
        self.assertIn('small_ReadRecord(',self.build())
        old = self.package.read_bytes()
        self.change(modules=['items'])
        self.assertIn('sync.py',cli('build.py',cwd=self.project,expected=1))
        self.assertEqual(self.package.read_bytes(),old)
        cli('sync.py','--starter',self.project,'--write')
        self.assertTrue((self.project/'src/records.gml').is_file())
        code = self.build()
        self.assertNotIn('small_ReadRecord(',code)
        self.assertNotIn('small_ItemSlot(',code)
        self.assertIn('function small_BagChange(',code)
        self.assertIn('function small_Emit(',code)
        self.assertEqual(code.count('function small_SessionReady('),1)
        self.change(modules=['records','widgets','items'])
        cli('sync.py','--starter',self.project,'--write')
        code = self.build()
        self.assertIn('function small_ItemSlot(',code)
        self.assertIn('function small_ReadRecord(',code)
        self.assertEqual(code.count('function small_SessionReady('),1)
        self.change(modules=['items','events','widgets','records'])
        cli('sync.py','--starter',self.project)
        self.assertEqual(self.build(),code)

    def test_panel_pinyin_is_self_contained_and_reproducible(self):
        cli('new_mod.py','small',self.project,'--pinyin','--modules','panel')
        code=self.build()
        for name in ('PinyinData','Hub','CreatePanel','KeyNotice','BeginSample','Step'):
            self.assertEqual(code.count('function small_'+name+'('),1,name)
        with ZipFile(self.package) as z:
            self.assertIn('LICENSE-pypinyin.txt',z.namelist())
        self.assertNotIn('small_ReadRecord(',code)
        self.change(modules=['events','panel','widgets'])
        cli('sync.py','--starter',self.project)
        self.assertEqual(code,self.build())

    def test_content_does_not_pull_in_equipment_or_widgets(self):
        cli('new_mod.py','small',self.project,'--modules','content','--example-content')
        code = self.build()
        self.assertIn('function small_Chinese(',code)
        self.assertNotIn('small_UIFill(',code)
        self.assertNotIn('small_Listen(',code)
        self.assertFalse((self.project/'equipment-layout.json').exists())
        with ZipFile(self.package) as z:
            self.assertIn('items/small@peg.json',z.namelist())
        previous = self.package.read_bytes()
        owned = self.project/'src/content.json'
        gear=(ROOT/'examples/equipment.json').read_text(encoding='utf8').replace('wayfarer:', 'small:')
        spec=json.loads(gear)
        del spec['items']['small:echo'],spec['recipes']['small:make_echo']
        owned.write_bytes(json.dumps(spec).encode())
        self.assertIn('equipment',cli('build.py',cwd=self.project,expected=1))
        self.assertEqual(previous,self.package.read_bytes())
        self.change(modules=['equipment'])
        cli('sync.py','--starter',self.project,'--write')
        self.build()
        with ZipFile(self.package) as z:
            self.assertIn('items/small@windstep.json',z.namelist())
        self.change(modules=['content'])
        cli('sync.py','--starter',self.project,'--write')
        self.assertIn('equipment',cli('build.py',cwd=self.project,expected=1))
        self.assertEqual(json.loads(owned.read_bytes()),spec)

    def test_shared_services_are_filtered_and_trigger_calls_are_available(self):
        cli('new_mod.py','small',self.project,'--shared','--modules','contracts')
        code = self.build()
        self.assertIn('function small_Provide(',code)
        self.assertIn('function small_Request(',code)
        self.assertNotIn('small_Item(',code)
        self.assertNotIn('small_WriteRecord(',code)
        self.assertFalse((self.project/'content.py').exists())
        self.change(**{'needsApi':['row']})
        self.assertIn('row',cli('build.py',cwd=self.project,expected=1))
        self.change(modules=['contracts','items'])
        cli('sync.py','--starter',self.project,'--write')
        self.assertIn('function small_Row(',self.build())
        demo=self.project.parent/'Gear'
        cli('new_mod.py','ring',demo,'--shared','--modules','equipment','--example-equipment')
        cli('build.py',cwd=demo)
        with ZipFile(demo/'ring_1.0.0.zip') as z:
            code=json.loads(z.read('scripts/ring@main.json'))['code']
            for name in ('Ready','AdvanceEffect','Emit'):
                self.assertIn(f'function ring_{name}(',code)
            self.assertNotIn('function ring_Provide(',code)
            self.assertIn('advanceEffect',json.loads(z.read('siranlib.json'))['needsApi'])

    def test_invalid_modules_fail_before_writing(self):
        for flags in (['--modules','evnts'],['--modules','events','events'],
                      ['--modules','effects'],['--shared','--modules','panel'],
                      ['--modules','items','--example-content'],['--modules','content','--example-equipment']):
            self.assertNotIn('Traceback',cli('new_mod.py','small',self.project,*flags,expected=1))
            self.assertFalse(self.project.exists())
        cli('new_mod.py','small',self.project,'--modules','events')
        generated = self.project/'src/events.gml'
        generated.write_bytes(b'leave unchanged')
        for bad in ('events', ['bogus'], ['events',1], None):
            self.change(modules=bad)
            self.assertIn('module',cli('sync.py','--starter',self.project,'--write',expected=2))
            self.assertEqual(generated.read_bytes(),b'leave unchanged')
        self.change(modules=['events'],requires={'siranlib': 1})
        self.assertIn('version string',cli('sync.py','--starter',self.project,'--write',expected=2))
        self.assertFalse((self.project/'src/dependency.gml').exists())

    def test_removing_a_panel_cannot_break_main_silently(self):
        cli('new_mod.py','small',self.project,'--modules','panel')
        self.build()
        previous = self.package.read_bytes()
        main = self.project/'src/main.gml'
        source = main.read_bytes()
        self.change(modules=['events'])
        cli('sync.py','--starter',self.project,'--write')
        self.assertEqual(main.read_bytes(), source)
        self.assertIn('small_CreatePanel',cli('build.py',cwd=self.project,expected=1))
        self.assertEqual(self.package.read_bytes(),previous)
        main.write_bytes(b'// small_Step()\nOnModLoad(function() { show_debug_message("small_Draw()"); });\n'
                         b'function small_Apply(small_callback) { small_callback(); }')
        self.assertNotIn('function small_Draw(',self.build())

    def test_builder_with_a_fixed_file_list_does_not_replace_a_good_zip(self):
        cli('new_mod.py','small',self.project,'--modules','events')
        self.build()
        previous=self.package.read_bytes()
        old = self.project/'build.py'
        old.write_text("from pathlib import Path\nfrom bundle import write_bundle\n"
                       "write_bundle(Path('small_1.0.0.zip'),'small','1.0.0',123,'// old list')\n",encoding='utf8')
        self.assertIn('starter/build.py.in',cli('build.py',cwd=self.project,expected=1))
        self.assertEqual(self.package.read_bytes(),previous)

    def test_older_configuration_keeps_its_original_scope(self):
        self.project.mkdir()
        self.config.write_bytes(b'{"prefix":"small","pinyin":false}')
        cli('sync.py','--starter',self.project,'--write')
        self.assertEqual({p.relative_to(self.project).as_posix() for p in self.project.rglob('*') if p.is_file()},
                         {'siranlib.json','siranlib.py','src/widgets.gml'})
        self.config.write_bytes(b'{"prefix":"small","modules":["events"]}')
        cli('sync.py','--starter',self.project,'--write')
        self.assertIn('small_Listen', (self.project/'src/events.gml').read_text(encoding='utf-8'))
        self.assertFalse((self.project/'build.py').exists())
        self.assertFalse((self.project/'src/main.gml').exists())


if __name__ == '__main__':
    unittest.main()
