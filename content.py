"""Compile project-owned item JSON and recipe declarations for the native loader."""
import json
import re
from zlib import crc32


def registration_id(kind, key):
    """Stable positive loader number. Identity in saves is the qualified key."""
    # Stay above stock rows and within the 24-bit exact integer range of a float.
    return 0x800000 | (crc32(f'{kind}:{key}'.encode('ascii')) & 0x7fffff)


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch('[A-Za-z_][A-Za-z0-9_]*', value):
        raise ValueError(f'Invalid content identifier {value!r}')
    return value


def native_key(name):
    """Translate a public reference, preserving unqualified stock keys."""
    owner, sep, path = name.partition(':')
    if not sep:
        return identifier(name)
    path = identifier(path)
    return path if owner == 'tinkerlands' else identifier(owner) + '@' + path


def positive(value):
    if type(value) is not int or value <= 0:
        raise ValueError(f'Expected positive integer, got {value!r}')
    return value


def unique(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise ValueError('Duplicate content key: ' + name)
        result[name] = value
    return result


def compile_content(root, prefix, script_id, *, references=None, required_api=None):
    path = root / 'src/content.json'
    if not path.exists():
        return {}, ''
    data = json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique)
    if not isinstance(data, dict) or set(data) - {'items', 'recipes', 'sets'}:
        raise ValueError('Expected items, recipes and sets in content.json')
    entries, declarations, recipes = {}, [], []
    used = {script_id: 'main script'}

    def local_definitions(section):
        result = {}
        if not isinstance(data.get(section, {}), dict):
            raise ValueError(f'{section} must be a JSON object')
        for name, definition in data.get(section, {}).items():
            if not isinstance(definition,dict):
                raise ValueError(f'{section}.{name}: expected an object')
            # Old projects declare a local suffix and refer to it with @suffix.
            full = name if ':' in name else prefix + ':' + name
            if not full.startswith(prefix + ':') or prefix == 'tinkerlands':
                raise ValueError(f'{section} must use the {prefix} namespace: {name}')
            key = native_key(full)
            if key in result:
                raise ValueError('Duplicate content key: ' + full)
            result[key] = definition
        return result

    items = local_definitions('items')
    sets = local_definitions('sets')
    if sets or any('slot' in item for item in items.values()):
        from equipment import Equipment
        gear = Equipment(prefix, items, sets, entries, used, required_api)

    def resolve(name):
        if name.startswith('@'):
            name = prefix + ':' + name[1:]
        key = native_key(name)
        if key.startswith(prefix + '@') and key not in items:
            raise ValueError('Unknown local item ' + name)
        return key

    for name, item in items.items():
        if 'slot' not in item and set(item) - {'id','name','icon','stack','building'}:
            raise ValueError(f'Unknown item field in {name}')
        ident = positive(item['id']) if 'id' in item else registration_id('item', name)
        names, icon = item.get('name'), identifier(item.get('icon'))
        if ident in used:
            raise ValueError(f'Duplicate content ID {ident}: {used[ident]} and {name}')
        used[ident] = name
        if not isinstance(names,list) or len(names)!=2 or not all(isinstance(s,str) and s.strip() for s in names):
            raise ValueError('Expected English and Simplified Chinese names for ' + name)
        building = item.get('building')
        row = dict(id=ident,key=name,name=names[0],width=1,height=1,icon=icon,show=1,buy=0,sell=0,
                   quantity_max=positive(item.get('stack',1 if building else 999)),type='Etc')
        definition = [name, names, '', '']
        if 'slot' in item:
            definition.append(gear.compile(name, item, row))
        elif building is not None:
            if set(building) != {'style','sprite'} or building['style'] not in ('stool','working_table'):
                raise ValueError(f'{name} needs a stool or working_table style and sprite')
            style, sprite = building['style'], identifier(building['sprite'])
            definition[2:] = [style, sprite]
            row.update(type='Building' if style=='stool' else 'Crafting Table', auto_swing=1,action=7,
                       speed=100,damage=1,aim_range=4,actions_per_second=1,swing_arc=180)
        entries[f'items/{name}.json'] = json.dumps(row,ensure_ascii=False).encode('utf-8')
        declarations.append(definition)

    for name, recipe in local_definitions('recipes').items():
        if set(recipe) - {'station','output','amount','needs'}:
            raise ValueError('Unknown recipe field in ' + name)
        output = resolve(recipe['output'])
        amount = positive(recipe.get('amount',1))
        if amount != 1:
            raise ValueError('Only single-output recipes are verified with native craft_item: '+name)
        needs = recipe['needs']
        if not isinstance(needs,dict) or not 1 <= len(needs) <= 8:
            raise ValueError('Expected one to eight ingredients: '+name)
        costs = [[resolve(k),positive(n)] for k,n in needs.items()]
        if len({cost[0] for cost in costs}) != len(costs):
            raise ValueError('Repeated ingredient in ' + name)
        if references is not None:
            external = {key.replace('@', ':') for key in [output, *(c[0] for c in costs)]
                        if '@' in key and key not in items}
            if external:
                references[name.replace('@', ':')] = sorted(external)
        recipes.append([name, output, amount, native_key(recipe.get('station','working_table')), costs])
    if not recipes and not declarations:
        return {}, ''
    literal = json.dumps(json.dumps([declarations,recipes],ensure_ascii=False),ensure_ascii=False)
    source = (root/'src/content.gml').read_text(encoding='utf-8').replace('@CONTENT@',literal)
    if any('condition' in item for item in items.values()):
        from equipment_native import health_sample
        source += chr(10) + health_sample(prefix)
    return entries, source
