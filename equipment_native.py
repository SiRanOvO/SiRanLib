"""Tinkerlands export format. Regenerate the layout from a successful title-screen diagnosis."""
import argparse
import base64
import json
from pathlib import Path

# Native rows whose event semantics were verified in the equipment study.
EVENT_SAMPLES = {'melee_damage_10':'passive', 'bottled_ghost':'onHurt', 'lifesteal_5':'onHit'}
LAYOUT = Path(__file__).with_name('equipment-layout.json')

# Item/stat spellings and units belong to the exporter. Public stats use percentages.
SLOTS = {'accessory':'Accesory', 'head':'Head', 'body':'Body', 'legs':'Legs'}
STATS = {
    'maxHealth': ('hp_max', 'Max HP', '生命上限'),
    'maxMana': ('mp_max', 'Max MP', '魔力上限'),
    'movementSpeedPercent': ('speed_additive', 'Move speed', '移动速度'),
    'meleeDamagePercent': ('melee_damage', 'Melee damage', '近战伤害'),
    'rangedDamagePercent': ('ranged_damage', 'Ranged damage', '远程伤害'),
    'magicDamagePercent': ('magic_damage', 'Magic damage', '魔法伤害'),
    'criticalChancePercent': ('crit_chance', 'Crit chance', '暴击率'),
    'musicDamagePercent': ('musical_damage', 'Music damage', '音乐伤害'),
    'musicCritPercent': ('musical_crit_chance', 'Music crit chance', '音乐暴击率'),
    'summonDamagePercent': ('summon_damage', 'Summon damage', '召唤伤害'),
    'manaCostPercent': ('mana_consumption_multiplier', 'Mana cost', '魔力消耗'),
}


def stat_value(name, value):
    if name == 'movementSpeedPercent':
        return value / 100
    if name == 'manaCostPercent':
        return 1 + value / 100
    return value


def native_list(keys):
    # When any key belongs to a mod, TKL expands an unquoted reference list.
    if any(isinstance(k,str) for k in keys):
        return '[' + ','.join(f'[{k}]' for k in keys) + ']'
    return [[key] for key in keys] or None


def buff(layout, ident, key, event, values):
    # Selecting a stat alone is insufficient. The engine iterates this list at runtime.
    compiled = []
    for name in values:
        if name not in layout['columns']:
            raise ValueError(f"{key}: no BUFF.{name} in build {layout['build']}")
        tag = '($)' + name if name.startswith('cs_') else name
        compiled.append(dict(key=tag, ID=layout['columns'][name]))
    row = dict(id=ident,key=key,event=layout['events'][event],mode=0,unique=0,custom_script_chance=100,
               speed_multiplier=1,water_speed_penalty=1,knockback_received=1,dash_amount=1,
               hp_regen=1,mp_regen=1,spawn_rate_multiplier=1,tile_friction_penalty=1,luck_multiplier=1,
               consumable_duration_multiplier=1,buff_duration_multiplier=1,debuff_duration_multiplier=1,
               mana_consumption_multiplier=1,explosion_damage=1,explosion_damage_reduction=1)
    row.update(values)
    row['compiled'] = base64.b64encode(json.dumps(compiled).encode()).decode('ascii')
    return row


def health_sample(prefix):
    # equipment() asks for conditions while still rebuilding bonuses. Read the completed
    # total once per update, outside that pass, even when several items use a threshold.
    return f'''OnModUpdate(function() {{
    var _c=variable_global_get("__{prefix}_Content"), _p=MY_PLAYER;
    if (!instance_exists(_p) || !MINIMAP.initialized || _p.netRegion!=WORLD.currentRegion) {{
        _c.healthPlayer=noone;
        return;
    }}
    if (variable_struct_get(_c,"healthPlayer")!=_p) {{
        _c.healthPlayer=_p;
        _c.readCap=method(_p,asset_get_index("calculate_max_hp"));
    }}
    _c.healthCap=_c.readCap();
}});'''


def health_condition(fn, prefix, threshold):
    return f'''function {fn}(_carrier) {{
    var _c=variable_global_get("__{prefix}_Content");
    return is_struct(_c) && variable_struct_get(_c,"healthPlayer")==_carrier
        && _carrier.hp>0 && _carrier.hp*100 < _c.healthCap*{threshold};
}}'''


def trigger_source(prefix,fn,own,event,hits,seconds,cooldown,heal):
    target = 'hitInstance' if event=='onHit' else 'attackerEntity'
    effect = own + '.' + event
    return f'''function {fn}(_buff,_params) {{
    var _p = _params.entity;
    if (_p!=MY_PLAYER || _params.damage<=0 || !{prefix}_Ready()) return;
    var _target = variable_struct_get(_params,"{target}");
    if (!instance_exists(_target)) return;
    var _result = {prefix}_AdvanceEffect("{effect}",_target,{hits},{seconds},{cooldown},"{own}");
    if (_result.status!="triggered") return;
    var _max = method(_p,asset_get_index("calculate_max_hp"))();
    if (_p.hp<_max) method(_p,asset_get_index("entity_hp_recover"))(min({heal},_max-_p.hp));
    {prefix}_Emit("{effect}",{{owner:_p,target:_target,damage:_params.damage,item:"{own}"}});
}}'''


def export_layout(report):
    from updates import complete_snapshot
    if not complete_snapshot(report) or report.get('absent'):
        raise ValueError('Use a complete, successful game diagnosis')
    rows, fields = report['layout']['rows'], report['layout']['fields']
    if not rows.get('BUFF') or set(fields.get('BUFF_EVENT', {})) != set(EVENT_SAMPLES.values()):
        raise ValueError('Missing buff database or equipment events')
    return dict(build=report['steam_build'], columns=fields['BUFF'], events=fields['BUFF_EVENT'],
                stock={k:v for k,v in rows['BUFF'].items() if '@' not in k})


def compare_layout(current, expected):
    """Compare even when the user's previous installed check predates equipment support."""
    changed, added = [], []
    for section, label in [('columns','BUFF'), ('events','BUFF_EVENT'), ('stock','tinkerlands')]:
        old, new = expected[section], current[section]
        for key, before in old.items():
            if new.get(key)!=before:
                changed.append(f"{label}:{key}  {before} → {new.get(key,'未找到')}")
        added.extend(f'{label}:{key}' for key in sorted(new.keys()-old.keys()))
    return dict(build=expected['build'],changed=changed,added=added)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('diagnosis', type=Path)
    parser.add_argument('--out', required=True, type=Path)
    args=parser.parse_args()
    layout=export_layout(json.loads(args.diagnosis.read_text(encoding='utf-8')))
    args.out.write_text(json.dumps(layout,sort_keys=True,separators=(',',':'))+chr(10), encoding='utf-8')
    print(args.out, layout['build'], len(layout['stock']), 'native buffs')
