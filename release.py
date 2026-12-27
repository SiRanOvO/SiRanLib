"""Stage a new local release from an explicit source list. No network access or installation."""
import argparse
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import sys
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo

from backup import staging_directory
from build import SDK_VERSION

ROOT = Path(__file__).resolve().parent
MODULES = '''backup background_game build bundle compare content dependencies diagnose equipment
             equipment_native game_path game_probe new_mod release shared siranlib sync updates widgets
             windows_process_memory'''
SCRIPTS = '''building_ids content contracts controls dependency dispatch effects events hub item_ui items keys language
             event_bridge native_events panel panel_bridge pinyin pinyin_data records runtime scroll search session settings ui'''
EXAMPLES = '''README.md README.en.md build_all.py content.json equipment.json picker.gml trade.py
              trade/amber.gml trade/joinery.gml'''
TESTS = '''test_content_safety.py test_diagnosis.py test_equipment.py test_starter.py test_modules.py
           equipment_extra.json compatibility.gml'''


def sources():
    docs = ROOT / 'public' if (ROOT/'public/README.md').exists() else ROOT
    for name in ('.gitattributes', '.gitignore', 'README.md', 'README.en.md'):
        yield docs/name, name
    for page in ('quickstart', 'modules', 'content', 'equipment', 'api', 'tools'):
        for suffix in ('.md', '.en.md'):
            path = f'docs/{page}{suffix}'
            yield docs/path, path
    for name in ('LICENSE', 'equipment-layout.json', 'third_party/LICENSE-pypinyin.txt',
                 *(f'{mod}.py' for mod in MODULES.split()), *(f'src/{gml}.gml' for gml in SCRIPTS.split()),
                 *(f'examples/{example}' for example in EXAMPLES.split()),
                 *(f'tests/{test}' for test in TESTS.split()),
                 'starter/build.py.in', 'starter/main.gml', 'starter/shared.gml',
                 'starter/README.md.in', 'starter/README.en.md.in'):
        yield ROOT/name, name


def write_archive(folder, path):
    with ZipFile(path, 'x') as archive:
        for file in sorted(folder.rglob('*')):
            if file.is_file():
                archive.writestr(ZipInfo(file.relative_to(folder).as_posix()), file.read_bytes(),
                                 compress_type=ZIP_DEFLATED)
    with ZipFile(path) as archive:
        bad = archive.testzip()
        if bad:
            raise ValueError(f'CRC mismatch: {path.name}/{bad}')


def stage(destination):
    if destination.exists():
        raise FileExistsError(f'Choose a new staging directory: {destination}')
    destination.parent.mkdir(parents=True, exist_ok=True)
    with staging_directory(destination.parent) as temp:
        root = temp/'release'
        sdk = root/'source'
        for src, name in sources():
            if src.is_symlink() or not src.resolve().is_relative_to(ROOT):
                raise ValueError(f'Unexpected source path: {src}')
            data = src.read_bytes().replace(b'\r\n', b'\n')
            if name != 'src/pinyin_data.gml' and len(data) > 20_000:
                raise ValueError(f'File exceeds the source limit: {name}')
            path = sdk/name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        examples = temp/'examples'
        subprocess.run([sys.executable, '-B', '-X', 'utf8', 'examples/build_all.py', examples],
                       cwd=sdk, check=True)
        shutil.copyfile(examples/'mods/SiRanLib.zip', root/'SiRanLib.zip')
        write_archive(sdk, root/'SiRanLib-SDK.zip')
        write_archive(examples, root/'SiRanLib-Examples.zip')
        sums = [f'{sha256(p.read_bytes()).hexdigest()}  {p.name}\n' for p in sorted(root.glob('*.zip'))]
        (root/'SHA256SUMS.txt').write_bytes(''.join(sums).encode('ascii'))
        root.rename(destination)
    print(f'SiRanLib SDK {SDK_VERSION}', destination, *sums, sep='\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path, nargs='?', default=ROOT/'dist'/SDK_VERSION)
    stage(parser.parse_args().destination.resolve())
