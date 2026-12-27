"""Read-only SiRanLib dependency check. Accept a mods directory or a selection of ZIPs."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
from zipfile import BadZipFile, ZipFile

from bundle import METADATA, parts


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


def unique(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise ValueError('Duplicate content key: ' + name)
        result[name] = value
    return result


def check_api(names):
    if not isinstance(names, list):
        raise ValueError('Expected a list of SiRanLib API names')
    return [identifier(name) for name in names]


def library_minimum(requires):
    if not isinstance(requires, dict) or set(requires) != {'siranlib'}:
        raise ValueError('Expected only requires.siranlib with a minimum version')
    version = requires['siranlib']
    if not isinstance(version, str):
        raise ValueError('requires.siranlib must be a version string')
    parts(version)
    return version


def read_requirement(archive):
    if METADATA not in archive.namelist():
        return None
    data = json.loads(archive.read(METADATA), object_pairs_hook=unique)
    prefix = identifier(data['prefix'])
    parts(data['version'])
    main = f'{prefix}@main'
    if read_record(archive, f'scripts/{main}.json')['key'] != main:
        raise ValueError(f'Cannot identify {main}')
    if prefix == 'siranlib':
        if 'requires' in data:
            raise ValueError('SiRanLib cannot require itself')
        check_api(data.get('api', []))
    elif 'requires' in data:
        library_minimum(data['requires'])
        check_api(data.get('needsApi', []))
    elif not data.get('itemRefs'):
        raise ValueError('Missing SiRanLib requirement')
    refs = data.get('itemRefs', {})
    if not isinstance(refs, dict):
        raise ValueError('Expected itemRefs by recipe')
    for recipe, items in refs.items():
        if not recipe.startswith(prefix + ':') or not isinstance(items, list):
            raise ValueError(f'Invalid itemRefs for {recipe}')
        for item in items:
            if not isinstance(item, str) or '@' not in native_key(item):
                raise ValueError(f'Invalid external item {item}')
    return data


def read_record(archive, name):
    # Native Mod Tool can emit a trailing comma and literal newlines.
    raw = archive.read(name).decode('utf-8-sig')
    row = json.loads(re.sub(r',\s*}\s*$', '}', raw), strict=False)
    if not isinstance(row, dict) or not isinstance(row.get('key'), str) or not row['key']:
        raise ValueError(f'bad record key: {name}')
    return row


def packages(sources):
    seen = set()
    for source in sources:
        for path in sorted(source.glob('*.zip')) if source.is_dir() else [source]:
            if path.resolve() not in seen:
                seen.add(path.resolve())
                yield path


def collect_items(archive, owners, filename):
    for name in archive.namelist():
        if name.startswith('items/') and name.endswith('.json'):
            key = read_record(archive, name)['key']
            if '@' in key:
                owners[key].append(filename)


def reference_issues(refs, owners):
    for recipe, items in refs.items():
        for item in items:
            found = owners.get(native_key(item), [])
            if not found:
                yield f'{recipe} 缺少物品 / Missing item: {item}'
            elif len(found) > 1:
                yield f'{recipe} 的物品 {item} 来自多个定义 / Multiple definitions: {", ".join(found)}'


def check_references(refs, sources, output):
    owners = defaultdict(list)
    for path in packages(sources):
        if path.resolve() == output.resolve():
            continue
        with ZipFile(path) as archive:
            collect_items(archive, owners, path.name)
    errors = list(reference_issues(refs, owners))
    if errors:
        raise ValueError('\n'.join(errors))


def issues(entries, items):
    owners = defaultdict(list)
    warnings = []
    for path, data in entries:
        owners[data['prefix']].append(path.name)
        warnings.extend(f'{path.name} {e}' for e in reference_issues(data.get('itemRefs', {}), items))
    for owner,names in owners.items():
        if len(names)>1:
            warnings.append(f'{owner} 重复安装，退出游戏后只保留一份。Keep one copy: {", ".join(names)}')
    providers = owners['siranlib']
    if len(providers)>1:
        return warnings
    provider = next((v for _,v in entries if v['prefix']=='siranlib'),None)
    actual = parts(provider['version']) if provider else None
    for path, data in entries:
        if 'requires' not in data:
            continue
        minimum = data['requires']['siranlib']
        need = parts(minimum)
        if not actual:
            warnings.append(f'{path.name} 缺少 SiRanLib.zip / Missing SiRanLib.zip (>= {minimum}, same major version)')
        elif actual[0]!=need[0] or actual<need:
            installed = '.'.join(map(str,actual))
            warnings.append(f'{path.name} 需要 SiRanLib {minimum} 或同主版本的更新版本，当前为 {installed} '
                            f'/ Requires >= {minimum} (same major), found {installed}')
        else:
            missing = set(data.get('needsApi', [])) - set(provider.get('api', []))
            if missing:
                warnings.append(f'{path.name} 需要当前 SiRanLib 未声明的接口 / Missing APIs: {", ".join(sorted(missing))}')
    return warnings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('paths',type=Path,nargs='+')
    args = parser.parse_args()
    entries, errors = [], []
    items = defaultdict(list)
    for path in packages(args.paths):
        try:
            with ZipFile(path) as archive:
                dep = read_requirement(archive)
                collect_items(archive, items, path.name)
            if dep:
                entries.append((path,dep))
        except (OSError, BadZipFile, ValueError, KeyError, TypeError, RuntimeError) as exc:
            errors.append(f'{path.name} 读取失败 / Cannot read ZIP: {exc}')
    errors.extend(issues(entries, items))
    if errors:
        raise SystemExit('\n'.join(errors))
    print(f'SiRanLib 依赖检查通过 / Dependency check passed ({len(entries)} manifests)' if entries else
          '未找到带 SiRanLib 声明的 ZIP / No SiRanLib manifests found')


if __name__ == '__main__':
    main()
