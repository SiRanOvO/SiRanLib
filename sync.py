"""Render standalone source snapshots for the selected Tinkerlands projects."""
import argparse
import json
from textwrap import indent
from pathlib import Path

from widgets import ROOT, read, render, language_source


def snapshot(mod, *, starter=False, pinyin=True, services=False, shared=False):
    yield 'siranlib.py', read(ROOT / 'siranlib.py')
    if starter and services:
        yield 'third_party/LICENSE-SiRanLib.txt', read(ROOT / 'LICENSE')
        yield 'bundle.py', read(ROOT / 'bundle.py')
        yield 'content.py', read(ROOT / 'content.py')
        yield 'dependencies.py', read(ROOT / 'dependencies.py')
        for name in ('equipment.py', 'equipment_native.py', 'equipment-layout.json'):
            yield name, read(ROOT / name)
        if shared:
            from shared import client_source
            yield 'src/dependency.gml', client_source(mod)
            # Registry and name updates must work even without a running provider.
            yield 'src/content.gml', (language_source(mod+'_Chinese')+'\n'
                                      +read(ROOT/'src/content.gml').replace('@MOD@',mod))
            return
    if starter:
        yield 'src/widgets.gml', render(mod, search=True, settings=True, pinyin=pinyin)
        # The first template handled F7 in main.gml. Avoid presenting a binding
        # editor that those older projects do not consult when a key is pressed.
        if services:
            panel = '\n'.join((read(ROOT/'src/keys.gml'), read(ROOT/'src/panel.gml'), ''))
            yield 'src/panel.gml', panel.replace('@MOD@', mod)
            events = read(ROOT/'src/events.gml').replace('@DISPATCH@', read(ROOT/'src/dispatch.gml'))
            hooks = indent(read(ROOT/'src/native_events.gml').rstrip(), '    ')
            yield 'src/events.gml', events.replace('@NATIVE_EVENTS@',hooks).replace('@MOD@',mod)
            items = '\n'.join((read(ROOT/'src/items.gml'), read(ROOT/'src/item_ui.gml')))
            yield 'src/items.gml', items.replace('@MOD@',mod)
            for name in ('records', 'content'):
                yield f'src/{name}.gml', read(ROOT / f'src/{name}.gml').replace('@MOD@', mod)
    elif pinyin:
        yield 'src/pinyin.gml', read(ROOT / 'src/pinyin.gml').replace('@MOD@', mod)
    if not pinyin:
        return
    data = read(ROOT / 'src/pinyin_data.gml')
    yield 'src/pinyin_data.gml', data.replace('@MOD@', mod)
    yield 'third_party/LICENSE-pypinyin.txt', read(ROOT / 'third_party/LICENSE-pypinyin.txt')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='Update snapshots instead of checking them')
    local = (ROOT/'workspace_sync.py').is_file()
    if local:
        import workspace_sync
        workspace_sync.register(parser)
    parser.add_argument('--starter', type=Path, required=not local, help='Check a project created by new_mod.py')
    args = parser.parse_args()
    targets = workspace_sync.targets(parser, args, snapshot) if local else []
    if args.starter:
        config = json.loads(read(args.starter / 'siranlib.json'))
        if type(config['pinyin']) is not bool or type(config.get('services', False)) is not bool:
            parser.error('pinyin and services must be booleans')
        files = dict(snapshot(config['prefix'], starter=True, pinyin=config['pinyin'],
                              services=config.get('services', False), shared='requires' in config))
        targets = [(config['prefix'], args.starter, files)]
    changed = 0
    for mod, project, files in targets:
        for name, content in files.items():
            path = project / name
            if path.exists() and read(path) == content:
                continue
            changed += 1
            print('update' if args.write else 'out of sync', mod, name)
            if args.write:
                path.parent.mkdir(exist_ok=True)
                path.write_bytes(content.encode('utf-8'))
    if changed and not args.write:
        raise SystemExit(1)
    print(f'SiRanLib snapshots OK ({changed} updated)')


if __name__ == '__main__':
    main()
