"""Compare the stable names behind runtime indices before any saved map is opened."""
import json
from pathlib import Path
import sys

LEGACY_TABLES = {'ITEM', 'RECIPE', 'INTERACTABLE'}
ROW_TABLES = LEGACY_TABLES | {'BUFF'}


def complete_snapshot(data):
    layout = data.get('layout', {})
    return (data.get('assets_checked') and layout.get('fields')
            and set(layout.get('rows', {})) in (LEGACY_TABLES, ROW_TABLES)
            and not data['issues'] and data['runs'] and all(run.get('complete') for run in data['runs']))


def previous(root):
    for report in sorted(Path(root).glob('check-*/diagnosis.json'), reverse=True):
        try:
            data = json.loads(report.read_text(encoding='utf-8'))
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            print(f'已跳过无法解析的历史报告 {report}（{exc}）',file=sys.stderr)
            continue
        if (data.get('installed_check') and complete_snapshot(data) and not data['absent']
                and not data.get('equipment',{}).get('changed')
                and not data.get('comparison',{}).get('alerts')):
            return report
    return None


def read_baseline(path):
    if path is None:
        return None
    data = json.loads(path.read_text(encoding='utf-8'))
    if not complete_snapshot(data):
        raise ValueError('对照报告缺少完整的启动检查，或检查中存在异常。')
    for table, rows in data['layout']['rows'].items():
        if any(type(index) is not int or index < 1 for index in rows.values()):
            raise ValueError(f'对照报告中的 {table} 编号无效。')
    return data


def package_changes(old, new):
    before, after = old['sha256'], new['sha256']
    removed, added = before.keys()-after.keys(), after.keys()-before.keys()
    # A complete, non-empty script key set identifies a renamed package in a
    # checked loadout. Packages without scripts keep their separate notices.
    names = {frozenset(keys):name for name,keys in old.get('scripts',{}).items() if name in removed and keys}
    for name in sorted(added):
        former = names.pop(frozenset(new.get('scripts',{}).get(name, ())), None)
        if former:
            removed.remove(former)
            yield f'更换包  {former} → {name}'
        else:
            yield '新增包  '+name
    for name in sorted(removed):
        yield '缺少旧包  '+name
    for name in sorted(before.keys() & after.keys()):
        if before[name] != after[name]:
            yield '内容变化  '+name


def changes(old, new):
    notes, alerts, buildings = [], [], []
    if old['steam_build'] != new['steam_build']:
        notes.append(f"游戏构建 {old['steam_build']} → {new['steam_build']}")
    notes.extend(package_changes(old, new))
    a,b = old['layout'], new['layout']
    if 'BUFF' in b['rows'] and 'BUFF' not in a['rows']:
        notes.append('旧报告未记录 Buff，本次开始跟踪增益、装备字段和触发事件。')
    for table, fields in a['fields'].items():
        for key, index in fields.items():
            now = b['fields'].get(table,{}).get(key)
            if now != index:
                label = '堆叠数量 E_ITEM_DATA.quantity' if table == 'ITEM_INSTANCE' and key == 'quantity' else f'{table}.{key}'
                alerts.append(f'{label} 字段编号 {index} → {now if now is not None else "未找到"}')
    for table, rows in a['rows'].items():
        current = b['rows'].get(table,{})
        occupied = {v:k for k,v in current.items()}
        slots = b.get('slots',{}).get(table,{})
        for key, old_id in rows.items():
            now = current.get(key)
            if now != old_id:
                new_id = str(now) if now is not None else '未找到'
                other = occupied.get(old_id, slots.get(str(old_id)))
                if other:
                    detail = f'原编号当前指向 {other}'
                elif str(old_id) in slots:
                    detail = '原编号已无对应的键'
                else:
                    detail = '未采集原编号的当前对象'
                target = buildings if table == 'INTERACTABLE' else alerts
                target.append(f'{table} {key} 编号 {old_id} → {new_id}，{detail}')
        for key in sorted(current.keys()-rows.keys()):
            notes.append(f'新增 {table} {key}  编号 {current[key]}')
    for name, assets in new['assets'].items():
        missing = (set(new['absent'])-set(old['absent'])) & set(assets)
        if missing:
            alerts.append(name+' 新缺失资源  '+', '.join(sorted(missing)))
    diff = dict(notes=notes, alerts=buildings+alerts)
    if buildings:
        diff['building_alerts'] = len(buildings)
    return diff


def update_report(report, baseline, old=None):
    if baseline is None:
        return ['已记录当前物品、配方、建筑和 Buff 编号以及相关字段，供后续更新对照。']
    if old is None:
        old = read_baseline(baseline)
    diff = changes(old,report)
    if 'quantity' not in old['layout']['fields'].get('ITEM_INSTANCE', {}):
        diff['notes'].append('旧报告未记录堆叠数量字段，本次开始跟踪。')
    report['comparison'] = dict(reference=str(baseline),**diff)
    if diff.get('building_alerts'):
        message = f"有 {diff['building_alerts']} 个建筑编号变化，旧地图上的建筑可能被读成其他对象。请先用存档副本核对原坐标。"
    elif diff['alerts']:
        message = '发现编号或接口变化。请核对受影响的功能，编号变化本身不能证明存档已损坏。'
    else:
        message = '两份报告共同跟踪的编号和字段未发现变化。'
    return [message, *diff['alerts'], *diff['notes']]
