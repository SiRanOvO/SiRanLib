"""Check the public create, update and independent packaging workflow."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


def cli(*args, cwd=ROOT, expected=0):
    result = subprocess.run([sys.executable, '-B', '-X', 'utf8', *args], cwd=cwd,
                            capture_output=True, encoding='utf-8')
    if result.returncode != expected:
        raise AssertionError(result.stdout + result.stderr)
    return result.stdout + result.stderr


class Starter(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(dir=ROOT)
        self.addCleanup(folder.cleanup)
        self.project = Path(folder.name) / 'Sample'

    def test_encoding_failure_preserves_previous_package(self):
        cli('new_mod.py', 'MapNotes', self.project, '--id', '64352')
        cli('build.py', cwd=self.project)
        package = self.project/'MapNotes_1.0.0.zip'
        good = package.read_bytes()
        with (self.project/'src/main.gml').open('a',encoding='utf-8') as f:
            f.write('\n// Literal native encoding marker: #$#\n')
        cli('build.py', cwd=self.project, expected=1)
        self.assertEqual(package.read_bytes(),good)

    def test_shared_project_and_offline_dependency_check(self):
        mods = self.project.parent/'mods'
        cli('new_mod.py','amber',self.project,'--shared')
        cli('build.py','--out-dir',mods,cwd=self.project)
        package = mods/'amber_1.0.0.zip'
        original = package.read_bytes()
        self.assertIn('SiRanLib.zip',cli('dependencies.py',mods,expected=1))
        cli('build.py','--out-dir',mods)
        cli('dependencies.py',mods)
        runtime = mods/'SiRanLib.zip'
        with ZipFile(runtime) as z:
            version=json.loads(z.read('siranlib.json'))['version']
            self.assertEqual(z.read('LICENSE-SiRanLib.txt'), (ROOT/'LICENSE').read_bytes())
        with ZipFile(package) as z:
            self.assertEqual(z.read('LICENSE-SiRanLib.txt'), (ROOT/'LICENSE').read_bytes())
            self.assertEqual(json.loads(z.read('siranlib.json'))['requires'],{'siranlib':version})
            self.assertFalse(any(s.startswith('items/') for s in z.namelist()))
        duplicate = mods/'older-copy.zip'
        shutil.copyfile(runtime,duplicate)
        self.assertIn('older-copy.zip',cli('dependencies.py',mods,expected=1))
        duplicate.unlink()
        # Updating generated helpers must preserve both the minimum version and the mod's source.
        config = self.project/'siranlib.json'
        info = json.loads(config.read_text(encoding='utf-8'))
        info['requires']['siranlib']='99.0.0'
        config.write_text(json.dumps(info),encoding='utf-8')
        main = self.project/'src/main.gml'
        main.write_text(main.read_text(encoding='utf-8')+'\n// my mod\n',encoding='utf-8')
        custom = main.read_bytes()
        (self.project/'src/dependency.gml').write_text('// outdated',encoding='utf-8')
        cli('sync.py','--starter',self.project,'--write')
        cli('sync.py','--starter',self.project)
        self.assertEqual(custom,main.read_bytes())
        self.assertEqual(original,package.read_bytes())
        cli('build.py','--out-dir',mods,cwd=self.project)
        self.assertIn('99.0.0',cli('dependencies.py',mods,expected=1))

    def test_shared_content_keeps_the_standalone_item_keys_and_ids(self):
        other=self.project.parent/'standalone'
        cli('new_mod.py','amber',other,'--example-content')
        cli('build.py',cwd=other)
        cli('new_mod.py','amber',self.project,'--shared','--example-content')
        cli('build.py',cwd=self.project)
        package=self.project/'amber_1.0.0.zip'
        with ZipFile(package) as shared, ZipFile(other/package.name) as standalone:
            names={n for n in shared.namelist() if n.startswith('items/')}
            self.assertEqual(names,{f'items/amber@{key}.json' for key in ('peg','seat','bench')})
            for name in names:
                self.assertEqual(shared.read(name),standalone.read(name))
            self.assertIn('requires',json.loads(shared.read('siranlib.json')))
        previous=package.read_bytes()
        path=self.project/'src/content.json'
        data=json.loads(path.read_text(encoding='utf-8'))
        data['recipes']['amber:join_bench']['needs']['amber:missing']=1
        path.write_text(json.dumps(data),encoding='utf-8')
        self.assertIn('amber:missing',cli('build.py',cwd=self.project,expected=1))
        self.assertEqual(previous,package.read_bytes())

    def test_external_recipe_checks_static_item_keys_before_replacing_a_zip(self):
        mods = self.project.parent/'mods'
        mods.mkdir()
        foundry = mods/'Other name.zip'
        with ZipFile(foundry,'w') as bundle:
            bundle.writestr('items/any.json','{"key":"foundry@rod", "id":41,}')
            bundle.writestr('items/product.json','{"key":"foundry@frame", "id":42}')
        cli('new_mod.py','joinery',self.project)
        path = self.project/'src/content.json'
        recipe = dict(output='foundry:frame', needs={'foundry:rod':2,'tinkerlands:wood':1})
        def build(expected=0):
            path.write_text(json.dumps(dict(recipes={'make':recipe})),encoding='utf-8')
            return cli('build.py','--mods',mods,cwd=self.project,expected=expected)
        build()
        package = self.project/'joinery_1.0.0.zip'
        good = package.read_bytes()
        cli('dependencies.py',mods,package)
        self.assertIn('foundry:rod',cli('dependencies.py',package,expected=1))
        copy = mods/'copy.zip'
        shutil.copyfile(foundry,copy)
        self.assertIn('copy.zip',build(1))
        copy.unlink()
        recipe['output']='foundry:gone'
        recipe['needs']['foundry:wrong']=1
        error = build(1)
        for name in ('joinery:make','foundry:gone','foundry:wrong'):
            self.assertIn(name,error)
        self.assertEqual(package.read_bytes(),good)

    def test_api_requirement_is_independent_of_the_package_version(self):
        cli('new_mod.py','amber',self.project,'--shared','--example-content')
        cli('build.py',cwd=self.project)
        cli('build.py','--out-dir',self.project)
        cli('dependencies.py',self.project)
        with ZipFile(self.project/'SiRanLib.zip') as provider:
            version = json.loads(provider.read('siranlib.json'))['version']
        with ZipFile(self.project/'SiRanLib.zip','w') as older:
            older.writestr('siranlib.json',json.dumps(dict(prefix='siranlib',version=version)))
            older.writestr('scripts/siranlib@main.json','{"key":"siranlib@main"}')
        self.assertIn('row',cli('dependencies.py',self.project,expected=1))
        # A stale generated link must not silently omit a requirement advertised in the ZIP.
        package = self.project/'amber_1.0.0.zip'
        previous = package.read_bytes()
        (self.project/'src/dependency.gml').write_text('// legacy client',encoding='utf-8')
        self.assertIn('sync.py',cli('build.py',cwd=self.project,expected=1))
        self.assertEqual(package.read_bytes(),previous)

    def test_refresh_preserves_mod_and_rebuilds_offline(self):
        cli('new_mod.py', 'MapNotes', self.project, '--id', '64352')
        main = self.project / 'src/main.gml'
        edited = main.read_text(encoding='utf-8').replace('Trip checklist', 'Map notes').replace('vk_f7', 'vk_f9')
        main.write_bytes(edited.encode())
        builder = self.project / 'build.py'
        builder.write_bytes(builder.read_bytes().replace(b'1.0.0', b'1.1.0'))
        cli('build.py', cwd=self.project)
        package = self.project / 'MapNotes_1.1.0.zip'
        reference = package.read_bytes()
        with ZipFile(package) as mod:
            self.assertNotIn('LICENSE-pypinyin.txt', mod.namelist())
            script = json.loads(mod.read('scripts/MapNotes@main.json'))
            self.assertEqual(script['id'], 64352)
            self.assertIn('Map notes', script['code'])
            self.assertNotIn('PinyinData', script['code'])
        stale = self.project / 'src/panel.gml'
        stale.write_bytes(b'// earlier snapshot')
        args = ['sync.py', '--starter', self.project]
        self.assertIn('src/panel.gml', cli(*args, expected=1))
        self.assertEqual(stale.read_bytes(), b'// earlier snapshot')
        cli(*args, '--write')
        self.assertEqual(main.read_bytes(), edited.encode())
        self.assertEqual(package.read_bytes(), reference)
        cli('build.py', '--out-dir', 'rebuilt', cwd=self.project)
        self.assertEqual((self.project / 'rebuilt' / package.name).read_bytes(), reference)

    def test_independent_pinyin_and_existing_folder(self):
        cli('new_mod.py', 'Garden', self.project, '--id', '64353', '--pinyin')
        cli('build.py', cwd=self.project)
        with ZipFile(self.project / 'Garden_1.0.0.zip') as mod:
            self.assertEqual(mod.read('LICENSE-pypinyin.txt'), (ROOT/'third_party/LICENSE-pypinyin.txt').read_bytes())
            self.assertEqual(mod.read('LICENSE-SiRanLib.txt'), (ROOT/'LICENSE').read_bytes())
            record = json.loads(mod.read('scripts/Garden@main.json'))
            self.assertIn('Garden_PinyinData', record['code'])
            self.assertNotIn('JEI_PinyinData', record['code'])
        main = self.project / 'src/main.gml'
        main.write_bytes(b'// local work')
        cli('new_mod.py', 'Other', self.project, '--id', '64354', expected=1)
        self.assertEqual(main.read_bytes(), b'// local work')


if __name__ == '__main__':
    unittest.main()
