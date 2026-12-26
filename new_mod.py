"""Create a Tinkerlands project. Standalone by default, --shared for SiRanLib clients."""
import argparse
import json
from pathlib import Path

from sync import snapshot
from widgets import ROOT, read
from content import identifier


def create(target, prefix, script_id=None, pinyin=False, example=False, *, shared=False, equipment=False):
    if identifier(prefix).lower() in ('siranlib','tinkerlands'):
        raise ValueError(f'Reserved namespace: {prefix}')
    if script_id is not None and script_id < 1:
        raise ValueError('Choose a positive script ID')
    if shared and pinyin:
        raise ValueError('Use the standalone template for the pinyin search panel.')
    if equipment and example:
        raise ValueError('Choose one content example')
    config = dict(prefix=prefix, pinyin=pinyin, services=True)
    if shared:
        from build import VERSION
        config['requires'] = {'siranlib':VERSION}
        if example:
            config['needsApi'] = ['row']
    files = dict(snapshot(prefix, starter=True, pinyin=pinyin, services=True, shared=shared))
    source = read(ROOT / 'starter' / ('shared.gml' if shared else 'main.gml')).replace('@MOD@', prefix)
    files['src/main.gml'] = source
    if example:
        files['src/content.json'] = read(ROOT / 'examples/content.json').replace('joinery:', prefix + ':')
    if equipment:
        demo = json.loads(read(ROOT/'examples/equipment.json').replace('wayfarer:', prefix + ':'))
        if shared:
            files['src/main.gml'] = f'function {prefix}_OnReady() {{}}' + chr(10)
        else:
            del demo['items'][prefix+':echo'], demo['recipes'][prefix+':make_echo']
            files['src/main.gml'] = '// Equipment and recipes are defined in content.json.' + chr(10)
        files['src/content.json'] = json.dumps(demo,ensure_ascii=False,indent=2) + chr(10)
    script = str(script_id) if script_id is not None else "registration_id('script', KEY)"
    files['build.py'] = read(ROOT / 'starter/build.py.in').replace('@SCRIPT_ID@', script)
    files['siranlib.json'] = json.dumps(config, indent=2) + '\n'
    files['.gitignore'] = '*.zip\n__pycache__/\nverification/\n'
    for lang in ('', '.en'):
        name = f'README{lang}.md'
        template = read(ROOT / 'starter' / (name + '.in'))
        requirement = ('SiRanLib.zip' if shared else ('None' if lang else '无'))
        files[name] = template.replace('@MOD@', prefix).replace('@REQUIRES@', requirement)
    local = ROOT / 'starter' / ('shared.md.in' if shared else 'AGENTS.md.in')
    if local.is_file():
        files['AGENTS.md'] = read(local)
    target.mkdir(parents=True, exist_ok=False)
    for name, content in files.items():
        file = target / name
        file.parent.mkdir(exist_ok=True)
        file.write_bytes(content.encode('utf-8'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('prefix', help='Unique mod namespace and GML prefix, e.g. joinery')
    parser.add_argument('target', type=Path, help='A new project directory')
    parser.add_argument('--id', type=int, help='Keep a specific numeric script ID instead of generating one')
    parser.add_argument('--pinyin', action='store_true', help='Bundle offline Chinese search and its license')
    parser.add_argument('--shared', action='store_true', help='Share script services via SiRanLib.zip, keeping static content local')
    examples = parser.add_mutually_exclusive_group()
    examples.add_argument('--example-content', action='store_true', help='Include wooden pegs, a stool and a workbench')
    examples.add_argument('--example-equipment',action='store_true',help='Two native accessories, plus a hit counter in shared mode')
    args = parser.parse_args()
    create(args.target, args.prefix, args.id, args.pinyin, args.example_content, shared=args.shared, equipment=args.example_equipment)
    print(args.target / 'build.py')
