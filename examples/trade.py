"""Create two editable shared projects and build them into a new local directory."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from build import build
from new_mod import create


def project(root, prefix, services, item, names, material):
    folder = root/prefix
    create(folder, prefix, shared=True, modules=['content', 'items', 'events', 'contracts'])
    config = folder/'siranlib.json'
    data = json.loads(config.read_text(encoding='utf-8'))
    data['needsApi'] = services
    config.write_text(json.dumps(data, indent=2), encoding='utf-8')
    key = prefix + ':' + item
    content = {
        'items': {key: dict(name=names, icon='sprItemWood', stack=99)},
        'recipes': {prefix+':make_'+item: dict(output=key, needs={material: 1})},
    }
    (folder/'src/content.json').write_text(json.dumps(content, ensure_ascii=False, indent=2), encoding='utf-8')
    (folder/'src/main.gml').write_bytes((HERE/'trade'/f'{prefix}.gml').read_bytes())
    return folder/'build.py'


def build_pair(root, mods):
    amber = project(root, 'amber', ['provide'], 'plank', ['Wooden plank','木板'], 'tinkerlands:wood')
    joinery = project(root, 'joinery', ['request'], 'peg', ['Wooden peg','木榫'], 'amber:plank')
    python = [sys.executable, '-B', '-X', 'utf8']
    subprocess.run([*python, amber, '--out-dir', mods], check=True)
    subprocess.run([*python, joinery, '--out-dir', mods, '--mods', mods], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target', type=Path, help='New example directory outside the game')
    root = parser.parse_args().target.resolve()
    root.mkdir(parents=True, exist_ok=False)
    mods = root/'mods'
    build(mods)
    build_pair(root, mods)
    python = [sys.executable, '-B', '-X', 'utf8']
    subprocess.run([*python, ROOT/'dependencies.py', mods], check=True)


if __name__ == '__main__':
    main()
