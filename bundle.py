"""Build one main script with optional content. Standard library and local helpers only."""
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
from siranlib import LANGUAGES, check_version, script_record, verify_package

METADATA = 'siranlib.json'


def parts(version):
    check_version(version)
    return [int(x) for x in version.split('.')]


def write_bundle(output, prefix, version, script_id, source, *, content=None, license_text=None, manifest=None):
    check_version(version)
    key = prefix + '@main'
    member = f'scripts/{key}.json'
    entries = {lang: b'{}' for lang in LANGUAGES}
    entries.update(content or {})
    notice = 'LICENSE' if prefix == 'siranlib' else 'third_party/LICENSE-SiRanLib.txt'
    entries['LICENSE-SiRanLib.txt'] = (Path(__file__).resolve().parent / notice).read_bytes()
    scripts = {}
    for name, raw in entries.items():
        if name.startswith('scripts/'):
            record = json.loads(raw)
            if name == member or name != 'scripts/'+record['key']+'.json':
                raise ValueError(f'Conflicting script {name}')
            scripts[name] = record['code'].replace('#$#', ',').replace('%$%', '"')
    scripts[member] = source
    entries[member] = json.dumps(script_record(key, script_id, source), ensure_ascii=False).encode('utf-8')
    if license_text is not None:
        entries['LICENSE-pypinyin.txt'] = license_text
    if manifest is not None:
        entries[METADATA] = json.dumps(dict(prefix=prefix, version=version, **manifest)).encode('utf-8')
    output.parent.mkdir(parents=True, exist_ok=True)
    temp = NamedTemporaryFile(dir=output.parent, suffix='.tmp', delete=False)
    staged = Path(temp.name)
    try:
        with temp, ZipFile(temp, 'w') as archive:
            archive.comment = f'{prefix} {version}'.encode()
            for name, payload in entries.items():
                archive.writestr(ZipInfo(name), payload, compress_type=ZIP_DEFLATED)
        with ZipFile(staged) as archive:
            verify_package(archive, scripts)
        staged.replace(output)
    finally:
        staged.unlink(missing_ok=True)
    return output
