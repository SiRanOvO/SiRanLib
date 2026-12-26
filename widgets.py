"""Generate a standalone Tinkerlands UI module for a new mod."""
import argparse
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent


def read(path):
    return path.read_text(encoding='utf-8')


def language_source(function, result=''):
    return read(ROOT/'src/language.gml').replace('@LANGUAGE@',function).replace('@RESULT@',result)


def compose_ui(mod, params):
    source = ('// Generated from SiRanLib/src/ui.gml. Native actions are selected by the caller.\n'
              + language_source(params.pop('LANGUAGE'),params.pop('RESULT')) + '\n'
              + read(ROOT / 'src/ui.gml').replace('@MOD@', mod))
    params.setdefault('LEFT', '_r[0]')
    params.setdefault('TOP', '_r[1]')
    for key, value in params.items():
        source = source.replace(f'@{key}@', value)
    return source


def render(prefix, *, search=False, settings=False, pinyin=False):
    if not re.fullmatch('[A-Za-z_][A-Za-z0-9_]*', prefix):
        raise ValueError('Use a GML identifier for the mod prefix')
    params = dict(LANGUAGE=f'{prefix}_Chinese', RESULT='', HIT=f'{prefix}_Hit(_x, _y, _r)',
                  RIGHT='_r[0] + _r[2]', BOTTOM='_r[1] + _r[3]')
    parts = [compose_ui(prefix, params)]
    modules = ['controls', 'scroll']
    if settings:
        modules.append('settings')
    if pinyin:
        modules.append('pinyin')
    if search or pinyin:
        modules.append('search')
    for name in modules:
        parts.append(read(ROOT / f'src/{name}.gml').replace('@MOD@', prefix))
    return chr(10).join(parts).replace('@READING@', f'{prefix}_Pinyin(_label)' if pinyin else '""')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('prefix')
    parser.add_argument('output', type=Path)
    parser.add_argument('--search', action='store_true', help='Include a native text field and literal filtering')
    parser.add_argument('--settings', action='store_true', help='Include local preferences and window position')
    args = parser.parse_args()
    source = render(args.prefix, search=args.search, settings=args.settings)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(source.encode('utf-8'))
    args.output.with_name('LICENSE-SiRanLib.txt').write_bytes((ROOT / 'LICENSE').read_bytes())
    print(args.output)
