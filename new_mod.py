"""Create a Tinkerlands project. Standalone by default, --shared for SiRanLib clients."""
import argparse
import json
from pathlib import Path

from sync import starter_files
from widgets import ROOT, read
from dependencies import identifier
from bundle import STANDALONE, SHARED, project_modules


def create(target, prefix, script_id=None, pinyin=False, example=False, *, shared=False, equipment=False, modules=None):
    if identifier(prefix).lower() in ('siranlib','tinkerlands'):
        raise ValueError(f'Reserved namespace: {prefix}')
    if script_id is not None and script_id < 1:
        raise ValueError('Choose a positive script ID')
    if equipment and example:
        raise ValueError('Choose one content example')
    config = dict(prefix=prefix, pinyin=pinyin, services=True)
    if modules is not None:
        config['modules'] = modules
    if shared:
        from build import VERSION
        config['requires'] = {'siranlib':VERSION}
    selected = project_modules(config)
    if shared and example and 'items' in selected:
        config['needsApi'] = ['row']
    if example and 'content' not in selected:
        raise ValueError('--example-content needs the content module')
    if equipment and 'equipment' not in selected:
        raise ValueError('--example-equipment needs the equipment module')
    files = dict(starter_files(config, selected))
    if shared and 'items' not in selected:
        source = 'function @MOD@_OnReady() {}\n'
    elif not shared and 'panel' not in selected:
        source = 'OnModLoad(function() {});\n'
    else:
        source = read(ROOT / 'starter' / ('shared.gml' if shared else 'main.gml'))
    files['src/main.gml'] = source.replace('@MOD@', prefix)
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
    parser.add_argument('--modules', nargs='+', metavar='NAME',
                        help='Choose modules (space separated). Standalone: ' + ', '.join(STANDALONE)
                             + '. Shared: ' + ', '.join(SHARED) + '. Omit for the full template.')
    parser.add_argument('--shared', action='store_true', help='Share script services via SiRanLib.zip, keeping static content local')
    examples = parser.add_mutually_exclusive_group()
    examples.add_argument('--example-content', action='store_true', help='Include wooden pegs, a stool and a workbench')
    examples.add_argument('--example-equipment',action='store_true',help='Two native accessories, plus a hit counter in shared mode')
    args = parser.parse_args()
    try:
        create(args.target, args.prefix, args.id, args.pinyin, args.example_content,
               shared=args.shared, equipment=args.example_equipment, modules=args.modules)
    except (ValueError, FileExistsError) as exc:
        raise SystemExit(str(exc)) from exc
    print(args.target / 'build.py')
