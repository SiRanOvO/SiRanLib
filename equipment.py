"""Equipment declarations consumed by the content builder. Native layout lives in equipment_native."""
import json
import math

from bundle import registration_id
from content import positive
from dependencies import identifier, native_key
from equipment_native import LAYOUT, SLOTS, STATS, buff, native_list, stat_value, trigger_source, health_condition
from siranlib import script_record


def number(value, label):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError(f'{label}: expected a finite number')
    return value


def check_keys(data, allowed, label):
    if not isinstance(data,dict):
        raise ValueError(f'{label}: expected an object')
    extra = set(data) - allowed
    if extra:
        raise ValueError(f'{label}: unknown field {sorted(extra)[0]}')


def lines(parts):
    return [chr(10).join(part[lang] for part in parts) for lang in (0,1)]


def stats_for(name, stats):
    check_keys(stats, set(STATS), name)
    if not stats:
        raise ValueError(f'{name}: empty stats')
    fields, tips = {}, []
    for stat, amount in stats.items():
        number(amount, f'{name}.{stat}')
        if not amount or (stat.endswith('Percent') and amount < -100) or (stat in ('criticalChancePercent','musicCritPercent') and amount>100):
            raise ValueError(f'{name}.{stat}: invalid amount {amount}')
        key, en, zh = STATS[stat]
        fields[key] = stat_value(stat, amount)
        label = f'{amount:+}' + ('%' if stat.endswith('Percent') else '')
        tips.append([f'{en} {label}', f'{zh}{label}'])
    return fields, tips


class Equipment:
    def __init__(self, prefix, items, sets, entries, used, required_api):
        self.prefix = prefix
        self.entries = entries
        self.used = used
        self.required_api = required_api
        self.layout = json.loads(LAYOUT.read_text(encoding='utf-8'))
        self.sets = {}
        members = set()
        for key, spec in sets.items():
            check_keys(spec, {'pieces','stats'}, key)
            pieces = spec.get('pieces')
            if not isinstance(pieces, list) or len(pieces)<2:
                raise ValueError(f'{key}: expected at least two pieces')
            keys, slots = [], set()
            for ref in pieces:
                if not isinstance(ref,str) or not ref.startswith(prefix+':'):
                    raise ValueError(f'{key}: expected a local qualified item name, got {ref}')
                piece = native_key(ref)
                slot = items.get(piece,{}).get('slot')
                if not isinstance(slot,str) or slot not in SLOTS or piece in members or (slot!='accessory' and slot in slots):
                    raise ValueError(f'{key}: unknown, repeated or conflicting set piece {ref}')
                members.add(piece)
                keys.append(piece)
                slots.add(slot)
            self.sets[keys[0]] = (key, keys[1:], spec.get('stats'))

    def add(self, kind, key, data):
        ident = registration_id(kind, key)
        if ident in self.used:
            raise ValueError(f'Duplicate content ID {ident}: {self.used[ident]} and {key}')
        self.used[ident] = key
        if kind=='script':
            row = script_record(key, ident, data)
            if row['code'].replace('#$#',',').replace('%$%','"') != data:
                raise ValueError(f'Native encoding changed {key}')
        else:
            event, values = data
            row = buff(self.layout, ident, key, event, values)
        self.entries[f'{kind}s/{key}.json'] = json.dumps(row).encode()
        return key

    def passive(self, key, stats, condition=None):
        values, tips = stats_for(key, stats)
        if condition is not None:
            check_keys(condition, {'healthBelowPercent'}, key)
            threshold = number(condition.get('healthBelowPercent'), key+'.healthBelowPercent')
            if not 0 < threshold <= 100:
                raise ValueError(f'{key}: healthBelowPercent must be in (0,100]')
            fn = self.prefix+'_GearCondition_'+key.split('@')[1]
            if 'maxHealth' in stats:
                raise ValueError(f'{key}: a health threshold cannot change its own maximum')
            source = health_condition(fn, self.prefix, threshold)
            values['cs_onbuffcondition'] = self.add('script',fn,source)
            tips.insert(0,[f'Below {threshold}% HP',f'生命低于{threshold}%时'])
        return self.add('buff',key,('passive',values)), tips

    def trigger(self, key, event, spec):
        check_keys(spec, {'hits','windowSeconds','cooldownSeconds','heal'}, key)
        if self.required_api is None:
            raise ValueError(f'{key}: {event} requires a --shared project')
        if 'advanceEffect' not in self.required_api:
            self.required_api.append('advanceEffect')
        hits = spec.get('hits',1)
        seconds = number(spec.get('windowSeconds',0),key+'.windowSeconds')
        cooldown = number(spec.get('cooldownSeconds',0),key+'.cooldownSeconds')
        heal = spec.get('heal')
        if type(hits) is not int or hits<1 or type(heal) is not int or heal<1:
            raise ValueError(f'{key}.{event}: hits and heal must be positive integers')
        if cooldown < 0 or seconds < 0 or (hits>1) != (seconds>0):
            raise ValueError(f'{key}: multi-hit effects need windowSeconds > 0, cooldownSeconds must be nonnegative')
        own = key.replace('@',':')
        fn = self.prefix+'_Gear_'+event+'_'+key.split('@')[1]
        source = trigger_source(self.prefix,fn,own,event,hits,seconds,cooldown,heal)
        callback = self.add('script',fn,source)
        trigger = self.add('buff',key+'_'+event,(event,dict(cs_onbuffupdate=callback,unique=1)))
        if event=='onHit':
            tips = [[f'Hit the same target {hits} times',f'命中同一目标{hits}次'] if hits>1 else ['On hit','命中时']]
        else:
            tips = [[f'Take {hits} hits from one enemy',f'受到同一敌人攻击{hits}次'] if hits>1 else ['When hit','受击时']]
        if hits>1:
            tips.append([f'Count resets after {seconds}s',f'间隔达{seconds}秒重置计数'])
        tips.append([f'Restore {heal} HP',f'恢复{heal}点生命'])
        if cooldown:
            tips.append([f'{cooldown}s cooldown per target',f'每个目标独立冷却{cooldown}秒'])
        return trigger, tips

    def compile(self, key, item, row):
        check_keys(item,{'id','name','icon','slot','sprite','handSprite','defense','stats','condition',
                         'effects','description','onHit','onHurt','inInventory'},key)
        slot = item['slot']
        if not isinstance(slot,str) or slot not in SLOTS:
            raise ValueError(f'{key}: unknown equipment slot {slot}')
        row.update(type=SLOTS[slot], quantity_max=1, show=0, action=0, speed=100, damage=1,
                   crit_damage=1, aim_range=1, actions_per_second=1, swing_arc=180)
        if slot!='accessory':
            row.update(ingame_sprite=identifier(item.get('sprite')),show_hair=0)
            if 'defense' in item:
                row['damage_reduction'] = positive(item['defense'])
            if slot=='body':
                row['ingame_hand_sprite'] = identifier(item.get('handSprite'))
        if (slot!='body' and 'handSprite' in item) or (slot=='accessory' and ('sprite' in item or 'defense' in item)):
            raise ValueError(f'{key}: field does not match slot {slot}')
        if 'inInventory' in item:
            if slot!='accessory' or type(item['inInventory']) is not bool:
                raise ValueError(f'{key}: inInventory is a boolean for accessories')
            row['buff_apply_on_inventory'] = int(item['inInventory'])
        tips, set_tips, effects = [], [], []
        if item.get('inInventory'):
            tips.append(['Also works in your bag','放在背包内也生效'])
        if 'description' in item:
            desc = item['description']
            if not isinstance(desc,list) or len(desc)!=2 or not all(isinstance(s,str) and s.strip() for s in desc):
                raise ValueError(f'{key}: expected English and Chinese descriptions')
            tips.append(desc)
        if not isinstance(item.get('effects', []), list):
            raise ValueError(f'{key}: expected a list of native effects')
        for ref in item.get('effects',[]):
            if not isinstance(ref,str) or not ref.startswith('tinkerlands:') or native_key(ref) not in self.layout['stock']:
                raise ValueError(f'{key}: unknown native buff {ref}')
            effects.append(self.layout['stock'][native_key(ref)])
        if 'condition' in item and ('stats' not in item or item['condition'] is None):
            raise ValueError(f'{key}: condition requires stats and a threshold')
        if 'stats' in item:
            passive, labels = self.passive(key+'_stats',item['stats'],item.get('condition'))
            effects.append(passive)
            tips.extend(labels)
        paused = []
        if 'onHit' in item or 'onHurt' in item:
            paused = lines(tips + [['SiRanLib effect unavailable','SiRanLib 触发效果未启用']])
        for event in ('onHit','onHurt'):
            if event not in item:
                continue
            if slot!='accessory' or item.get('inInventory'):
                raise ValueError(f'{key}: {event} requires a worn accessory')
            trigger, labels = self.trigger(key,event,item[event])
            effects.append(trigger)
            tips.extend(labels)
        if key in self.sets:
            name, pieces, stats = self.sets[key]
            passive, set_tips = self.passive(name+'_set',stats)
            row.update(set_requirements=native_list(pieces),set_buff=native_list([passive]),
                       set_description=lines(set_tips)[0])
        row['buff_list'] = native_list(effects)
        description = lines(tips)
        # The stock importer tries to resolve empty strings as asset names.
        if tips:
            row['description'] = description[0]
        return [description,lines(set_tips),paused]
