"""Compare or refresh generated SiRanLib files for one starter or a workspace adapter."""
import argparse
import json
from pathlib import Path
from textwrap import indent

from bundle import EQUIPMENT_FILES, project_modules, selection
from dependencies import identifier, library_minimum, unique
from widgets import ROOT, read, render, language_source


def pinyin_files(mod):
    data = read(ROOT/'src/pinyin_data.gml')
    yield 'src/pinyin_data.gml', data.replace('@MOD@', mod)
    yield 'third_party/LICENSE-pypinyin.txt', read(ROOT/'third_party/LICENSE-pypinyin.txt')


def snapshot(mod, *, starter=False, pinyin=True, services=False, shared=False):
    """Keep the pre-module Python interface and existing workspace adapters."""
    if starter:
        config = dict(prefix=mod, pinyin=pinyin, services=services)
        if shared:
            config['requires'] = {}
        yield from starter_files(config, project_modules(config))
        return
    yield 'siranlib.py', read(ROOT/'siranlib.py')
    if pinyin:
        yield 'src/pinyin.gml', read(ROOT/'src/pinyin.gml').replace('@MOD@', mod)
        yield from pinyin_files(mod)


def gml(name):
    return read(ROOT/'src'/f'{name}.gml')


def event_source(panel):
    source = gml('events').replace('@DISPATCH@', gml('dispatch'))
    hooks = gml('native_events')
    if panel:
        bridge = gml('panel_bridge')
    else:
        source = gml('hub') + '\n' + source
        bridge = gml('event_bridge')
        hooks = hooks.replace('@MOD@_Emit(', '@MOD@_ForwardNative(')
    return source.replace('@BRIDGE@', bridge.rstrip()).replace('@NATIVE_EVENTS@', indent(hooks.rstrip(), '    '))


def starter_files(config, selected):
    mod = identifier(config['prefix'])
    pinyin = config.get('pinyin', False)
    modular = 'modules' in config
    shared = 'requires' in config
    yield 'siranlib.py', read(ROOT/'siranlib.py')
    if modular or config.get('services'):
        yield 'third_party/LICENSE-SiRanLib.txt', read(ROOT/'LICENSE')
        builder = read(ROOT/'bundle.py')
        if modular:
            builder = builder.replace('SYNCED_SELECTION = None', f'SYNCED_SELECTION = {selection(config, selected)!r}')
        yield 'bundle.py', builder
    if shared or 'content' in selected:
        yield 'dependencies.py', read(ROOT/'dependencies.py')
    if 'equipment' in selected:
        for name in EQUIPMENT_FILES:
            yield name, read(ROOT/name)
    if 'content' in selected:
        yield 'content.py', read(ROOT/'content.py')
        language = '' if 'widgets' in selected else language_source(mod+'_Chinese') + '\n'
        yield 'src/content.gml', language + gml('content').replace('@MOD@', mod)
    if shared:
        from shared import client_source
        yield 'src/dependency.gml', client_source(mod, selected)
        return
    if 'widgets' in selected:
        yield 'src/widgets.gml', render(mod, search=True, settings=True, pinyin=pinyin)
    if pinyin:
        yield from pinyin_files(mod)
    if 'panel' in selected:
        panel = '\n'.join((gml('hub'), gml('keys'), gml('panel'), ''))
        yield 'src/panel.gml', panel.replace('@MOD@', mod)
    if 'events' in selected:
        yield 'src/events.gml', event_source('panel' in selected).replace('@MOD@', mod)
    if 'records' in selected:
        records = gml('session') + '\n' + gml('records')
        yield 'src/records.gml', records.replace('@MOD@', mod)
    if 'items' in selected:
        items = gml('items')
        if 'records' not in selected:
            items = gml('session') + '\n' + items
        if 'widgets' in selected:
            items += '\n' + gml('item_ui')
        yield 'src/items.gml', items.replace('@MOD@', mod)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--list', action='store_true', help='Also list all managed files without writing')
    mode.add_argument('--write', action='store_true', help='Update snapshots instead of checking them')
    local = (ROOT/'workspace_sync.py').is_file()
    if local:
        import workspace_sync
        workspace_sync.register(parser)
    parser.add_argument('--starter', type=Path, required=not local, help='Check a project created by new_mod.py')
    args = parser.parse_args()
    targets = workspace_sync.targets(parser, args, snapshot) if local else []
    if args.starter:
        try:
            config = json.loads(read(args.starter/'siranlib.json'), object_pairs_hook=unique)
            if not isinstance(config, dict) or 'prefix' not in config:
                raise ValueError('Expected a project configuration with a prefix')
            if 'requires' in config:
                library_minimum(config['requires'])
            selected = project_modules(config)
            files = dict(starter_files(config, selected))
        except (OSError, ValueError) as exc:
            parser.error(str(exc))
        if 'modules' in config or args.list:
            print('Modules:', ', '.join(selected) or '(none)')
        targets = [(config['prefix'], args.starter, files)]
    changed = 0
    for mod, project, files in targets:
        for name, content in files.items():
            if args.list:
                print('managed', mod, name)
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
