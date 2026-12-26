"""Read installed ZIPs, then measure a fresh private copy of Steam public."""
import argparse
from collections import defaultdict
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import re
import time
from zipfile import BadZipFile, ZipFile

from siranlib import LANGUAGES
from dependencies import issues, read_record, read_requirement
from updates import ROW_TABLES, previous, read_baseline, update_report
from equipment_native import EVENT_SAMPLES, LAYOUT, compare_layout, export_layout

import game_probe as native
from game_path import public_build
from windows_process_memory import process_memory

ROOT = Path(__file__).resolve().parent


def inspect_packages(packages):
    owners = {('id',native.SCRIPT_ID):'QA', ('key',native.KEY):'QA'}
    item_owners = defaultdict(list)
    filenames = {native.PROBE_NAME.casefold()}
    warnings, scripts, assets, dependencies = [], {}, {}, []
    for path in packages:
        if path.name.casefold() in filenames:
            warnings.append(f'ZIP name collision: {path.name}')
        filenames.add(path.name.casefold())
        scripts[path.name] = []
        assets[path.name] = set()
        try:
            with ZipFile(path) as archive:
                names = archive.namelist()
                if len(names) != len(set(names)):
                    warnings.append(f'{path.name}: duplicate ZIP entry')
                bad = archive.testzip()
                if bad:
                    warnings.append(f'{path.name}: failed CRC {bad}')
                requirement = read_requirement(archive)
                if requirement:
                    dependencies.append((path,requirement))
                for lang in LANGUAGES:
                    if lang not in names or not isinstance(json.loads(archive.read(lang)),dict):
                        warnings.append(f'{path.name}: missing or invalid {lang}')
                for name in names:
                    if not name.startswith(('scripts/', 'items/', 'buffs/')) or not name.endswith('.json'):
                        continue
                    row = read_record(archive, name)
                    if name.startswith('buffs/'):
                        if '@' not in row['key']:
                            continue
                        tag = ('buff',row['key'])
                        if tag in owners:
                            warnings.append(f"{path.name} / {owners[tag]}: duplicate buff key {row['key']}")
                        owners[tag] = path.name
                        continue
                    if name.startswith('items/'):
                        key = row['key']
                        if '@' in key and row.get('type') in ('Accesory','Head','Body','Legs'):
                            for field in ('icon','ingame_sprite','ingame_hand_sprite'):
                                asset = row.get(field)
                                if isinstance(asset,str) and asset.startswith('spr'):
                                    assets[path.name].add(asset)
                        if '@' in key:
                            if key in item_owners:
                                warnings.append(f'{path.name} / {item_owners[key][-1]}: duplicate item key {key}')
                            item_owners[key].append(path.name)
                        continue
                    if not isinstance(row.get('code'),str):
                        raise ValueError(f'bad script: {name}')
                    scripts[path.name].append(row['key'])
                    source = row['code'].replace('%$%', '"').replace('#$#', ',')
                    assets[path.name].update(re.findall(r'''\basset_get_index\s*\(\s*["']([a-zA-Z0-9_]+)["']\s*\)''', source))
                    for field in ('id','key'):
                        key = (field, row[field])
                        if key in owners:
                            warnings.append(f'{path.name} / {owners[key]}: duplicate script {field} {row[field]}')
                        owners[key] = path.name
        except (BadZipFile, ValueError, KeyError, TypeError, RuntimeError, OSError) as exc:
            warnings.append(f'{path.name}: {exc}')
    warnings.extend(issues(dependencies, item_owners))
    return scripts, warnings, {name:sorted(keys) for name,keys in assets.items()}


def summary(report):
    mode = f"Steam 正式版 {report['steam_build']}" if report['steam_build'] else '离线检查，未启动游戏'
    lines = [f"{mode}，共 {len(report['scripts'])} 个 Mod。", '']
    if report['issues']:
        lines.extend(['检查异常', *report['issues'], ''])
    if report.get('assets_checked'):
        comparison = report.get('comparison', {})
        lines.extend(report.get('update_notes', []))
        gear=report.get('equipment')
        if gear:
            lines.append(f"装备构建表来自 Steam {gear['build']}，本次核对 {gear['buffs']} 个原版增益、{gear['columns']} 个字段和 {gear['events']} 个触发事件。")
            if gear['changed']:
                lines.append('装备构建表与当前游戏不匹配。请复核以下项目，更新构建表并重建使用这些效果的 Mod。')
                lines.extend(gear['changed'])
            else:
                lines.append('构建表中已有的增益、字段和事件编号与当前游戏一致。')
            if gear['added']:
                lines.append('游戏新增  '+', '.join(gear['added']))
        if not report['issues'] and not report['absent']:
            count = len(set().union(*report['assets'].values()))
            lines.append(f'启动通过，找到 {count} 个不同的直接引用资源。')
        elif report['absent']:
            lines.append(f"有 {len(report['absent'])} 个直接引用资源未找到，请核对下方对应的 Mod。")
        quantity = report.get('layout', {}).get('fields', {}).get('ITEM_INSTANCE', {}).get('quantity')
        if quantity is not None:
            lines.append(f'当前堆叠数量字段 E_ITEM_DATA.quantity = {quantity}')
        if comparison:
            lines.append('对照报告  ' + comparison['reference'])
        lines.append('')
    loaded = [set(run.get('loaded', [])) for run in report['runs']]
    for name, keys in report['assets'].items():
        state = '已加载' if loaded and all(name in group for group in loaded) else '未确认加载'
        lines.append(f'{name}  {state}')
        if report.get('assets_checked'):
            absent = sorted(set(keys) & set(report['absent']))
            if absent:
                lines.append('  需复查的引用  ' + ', '.join(absent))
            elif keys:
                lines.append(f'  找到 {len(keys)} 个直接引用的游戏资源')
    lines.append('')
    for stage in report['runs']:
        status = '完成' if stage.get('complete') else '中断'
        label = '重启' if stage['stage'] == 'reload' else '启动'
        lines.append(f"{label}  {status}，通过 {stage['passed']} 项")
        if 'peak_working_set_mib' in stage:
            lines.append(f"  游戏进程峰值工作集 {stage['peak_working_set_mib']} MiB")
        for profile in stage['profiles']:
            rows = sorted(profile['samples'].items(),key=lambda pair:pair[1]['total_us'],reverse=True)
            for key, row in rows:
                lines.append(f"  {profile['client']} / {key}  {int(row['calls'])} 次，平均 {row['mean_us']/1000:.3f} ms，最长 {row['max_us']/1000:.3f} ms")
        for entry in stage.get('remapped', []):
            assigned = int(entry['assigned'])
            label = f'F{assigned-111}' if assigned else '无可用按键'
            lines.append(f"  {entry['client']} 的原按键已被 {entry['owner']} 占用，当前为 {label}")
    if report.get('assets_checked'):
        lines += ['', '资源核对覆盖脚本中直接写出的 asset_get_index 名称和模组装备的图标、穿戴贴图引用。缺失项可能属于可选功能。',
                  '启动检查不涵盖存档和实际玩法。']
    if report['runs']:
        lines.append('内存为整个隔离游戏进程的用量。')
    return chr(10).join(lines) + chr(10)


def run(packages, output, script, world=None, player=None, restart=False, language=8, *, installed=False, baseline=None, game_dir=None, scratch_dir=None, offline=False):
    prior = read_baseline(baseline)
    prior_ids = {table:sorted(rows.values()) for table, rows in prior['layout']['rows'].items()} if prior else {}
    install = game_dir or native.GAME
    native.check_location(output, install)
    scripts, problems, assets = inspect_packages(packages)
    build = None if offline or problems else public_build(install)
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    scenario = dict(probe=sha256(script.read_bytes()).hexdigest(), language=language)
    if world:
        scenario['player'] = sha256(player.read_bytes()).hexdigest()
        scenario['world'] = {p.relative_to(world).as_posix():sha256(p.read_bytes()).hexdigest()
                             for p in world.rglob('*') if p.is_file()}
    report = dict(steam_build=build, scripts=scripts, assets=assets, absent=[], issues=problems, runs=[],
                  scenario=scenario, installed_check=installed,
                  sha256={p.name:sha256(p.read_bytes()).hexdigest() for p in packages if p.is_file()})
    path = output / 'diagnosis.json'

    def save():
        # Only complete JSON files are visible to subsequent baseline lookups.
        staged = path.with_suffix('.tmp')
        staged.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        staged.replace(path)
        (output/'summary.txt').write_text(summary(report),encoding='utf-8-sig')

    save()
    if problems:
        raise SystemExit(chr(10).join(problems))
    if offline:
        print('Offline ZIP checks passed:', len(packages), path)
        return

    @contextmanager
    def measured(command, game, env):
        begin = time.perf_counter()
        with native.launch_background_game(command,game,env) as proc:
            poll = proc.poll
            samples = []
            def sample():
                status = poll()
                if status is None:
                    counters = process_memory(proc.handle)
                    if counters:
                        samples.append(dict(seconds=round(time.perf_counter()-begin,3),**counters))
                return status
            proc.poll = sample
            try:
                yield proc
            finally:
                proc.poll = poll
                report['runs'][-1]['memory'] = samples
                if samples:
                    report['runs'][-1]['peak_working_set_mib'] = round(max(s['peak_working_set_bytes'] for s in samples)/1048576,2)

    def inspect_game(game, env, root):
        for stage in (['start','reload'] if restart else ['start']):
            if stage == 'reload':
                (game / 'second-run').touch()
            record = dict(stage=stage, passed=0, profiles=[])
            report['runs'].append(record)
            current = root/(stage+'.log')
            try:
                native.run_probe(game,env,current,measured)
            except (RuntimeError, OSError) as exc:
                problems.append(str(exc))
                raise
            finally:
                if current.exists():
                    lines = current.read_text(encoding='utf-8',errors='replace').splitlines()
                    record['loaded'] = [s.split('<',1)[1].split('>')[0] for s in lines if s.startswith('Loaded mod <')]
                    for package in packages:
                        if package.name not in record['loaded']:
                            problems.append('Not loaded: '+package.name)
                    for line in lines:
                        if line.startswith('QOLPROBE_PASS '):
                            record['passed'] += 1
                        if line.startswith(('QOLPROBE_FAIL','Failed to load:', '[[error]', 'Game crashed!', 'ERROR in action','SIRAN_CONTENT_FAIL')):
                            problems.append(line[:350])
                        if line.startswith('SIRAN_PROFILE '):
                            profile = json.loads(line.split(' ',1)[1])
                            for sample in (profile.get('samples') or {}).values():
                                sample['mean_us'] = round(sample['total_us']/sample['calls'],2)
                            if profile.get('samples'):
                                record['profiles'].append(profile)
                        if line.startswith('SIRAN_BIND '):
                            record.setdefault('remapped',[]).append(json.loads(line.split(' ',1)[1]))
                        if line.startswith('SIRAN_ABSENT '):
                            report['absent'] = json.loads(line.split(' ',1)[1])
                            report['assets_checked'] = True
                        if line.startswith(('SIRAN_FIELDS ','SIRAN_ROWS ','SIRAN_SLOTS ')):
                            kind,table,payload = line.split(' ',2)
                            layout = report.setdefault('layout',dict(fields={},rows={},slots={}))
                            if kind == 'SIRAN_FIELDS':
                                layout['fields'][table] = {k:int(v) for k,v in json.loads(payload).items()}
                            elif kind == 'SIRAN_SLOTS':
                                slots = layout['slots'].setdefault(table,{})
                                slots.update((str(int(index)),key) for index,key in json.loads(payload))
                            else:
                                rows = layout['rows'].setdefault(table,{})
                                for name,index in json.loads(payload):
                                    if name in rows:
                                        problems.append(f'Ambiguous {table} key: {name}')
                                    rows[name] = int(index)
                    record['complete'] = any(line.split(' ',1)[0]=='QOLPROBE_DONE' for line in lines)
                    if script.name == 'compatibility.gml' and record['complete']:
                        layout = report.get('layout', {})
                        if (not report.get('assets_checked') or set(layout.get('rows',{})) != ROW_TABLES
                                or 'quantity' not in layout.get('fields',{}).get('ITEM_INSTANCE',{})
                                or any(set(layout['slots'].get(t,{})) != set(map(str,ids)) for t,ids in prior_ids.items())):
                            problems.append('Incomplete database snapshot')
                        else:
                            report['update_notes'] = update_report(report,baseline,prior)
                            events = layout['fields'].get('BUFF_EVENT', {})
                            for sample,event in EVENT_SAMPLES.items():
                                if event not in events:
                                    problems.append(f'缺少装备事件参考 {sample} ({event})')
                            if not problems and not report['absent']:
                                current_layout=export_layout(report)
                                checked=compare_layout(current_layout,json.loads(LAYOUT.read_text(encoding='utf-8')))
                                report['equipment']=dict(checked,buffs=len(current_layout['stock']),
                                    columns=len(current_layout['columns']),events=len(current_layout['events']))
                if not record.get('complete'):
                    problems.append('Probe did not complete: '+stage)
                save()

    source = script.read_text(encoding='utf-8')
    if script.name == 'compatibility.gml':
        refs = sorted(set().union(*assets.values()))
        source = (source.replace('@STATIC_ASSETS@', json.dumps(refs))
                  .replace('@LANGUAGES@', json.dumps(LANGUAGES))
                  .replace('@EQUIPMENT_EVENTS@', json.dumps(json.dumps(EVENT_SAMPLES)))
                  .replace('@PRIOR_IDS@', json.dumps(json.dumps(prior_ids))))
    native.run_copy(install, packages, source, output, inspect_game, language, world, player, scratch_dir)
    if problems:
        raise SystemExit(chr(10).join(problems))
    print('Steam', build, 'packages', len(packages), 'checks', sum(r['passed'] for r in report['runs']), path)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT/'verification'/time.strftime('check-%Y%m%d-%H%M%S'))
    parser.add_argument('--package',type=Path,action='append',help='Use only the selected ZIPs instead of installed mods')
    parser.add_argument('--game-dir', type=Path, help='Steam public Tinkerlands folder (or TINKERLANDS_DIR)')
    parser.add_argument('--scratch-dir', type=Path, help='Parent for the disposable game copy')
    parser.add_argument('--offline', action='store_true', help='Inspect only the selected ZIP files without launching the game')
    parser.add_argument('--show',action='store_true',help='Print the Chinese summary after the check')
    parser.add_argument('--without',help='Omit one installed ZIP in the isolated copy for comparison')
    parser.add_argument('--baseline',type=Path,help='Earlier diagnosis directory for a game or content update')
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Provide a new output directory')
    game = args.game_dir.resolve() if args.game_dir else native.GAME
    if args.offline and (not args.package or args.baseline or args.scratch_dir):
        parser.error('--offline needs --package ZIP and cannot use --baseline or --scratch-dir')
    if not args.package and game is None:
        parser.error('Select a Steam public install with --game-dir PATH')
    packages = args.package or sorted((game/'mods').glob('*.zip'))
    if args.without:
        if args.package or args.without not in [p.name for p in packages]:
            parser.error('--without expects an installed ZIP filename and cannot be combined with --package')
        packages = [p for p in packages if p.name != args.without]
    installed = not args.package and not args.without
    baseline = args.baseline/'diagnosis.json' if args.baseline else (previous(ROOT/'verification') if installed else None)
    try:
        run(packages,args.output,ROOT/'tests/compatibility.gml',installed=installed,baseline=baseline,
            game_dir=game, scratch_dir=args.scratch_dir, offline=args.offline)
    except (ValueError, RuntimeError, OSError) as exc:
        parser.error(str(exc))
    finally:
        if args.show and (args.output/'summary.txt').is_file():
            print((args.output/'summary.txt').read_text(encoding='utf-8-sig'))
