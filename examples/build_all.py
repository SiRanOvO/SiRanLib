"""Generate the example download with editable projects and ready-to-install ZIPs."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys

from trade import HERE, ROOT, build_pair
from build import build
from new_mod import create


def generate(target):
    target.mkdir(parents=True, exist_ok=False)
    mods, projects = target/'mods', target/'projects'
    build(mods)
    python = [sys.executable, '-B', '-X', 'utf8']
    for prefix, options in (
        ('trailkit', dict(pinyin=True, modules=['panel'])),
        ('woodcraft', dict(shared=True, example=True, modules=['content', 'items'])),
        ('hillside', dict(equipment=True, modules=['equipment'])),
        ('wayfarer', dict(shared=True, equipment=True, modules=['equipment', 'items'])),
    ):
        folder = projects/prefix
        create(folder, prefix, **options)
        subprocess.run([*python, folder/'build.py', '--out-dir', mods], check=True)
    build_pair(projects, mods)
    subprocess.run([*python, ROOT/'dependencies.py', mods], check=True)
    for name in ('README.md', 'README.en.md'):
        guide = (HERE/name).read_text(encoding='utf-8').replace('](../LICENSE)', '](LICENSE)')
        (target/name).write_bytes(guide.encode('utf-8'))
    shutil.copyfile(ROOT/'LICENSE', target/'LICENSE')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target', type=Path, help='A new folder outside the game')
    generate(parser.parse_args().target.resolve())
