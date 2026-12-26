"""Verified Tinkerlands snapshots. Restoration always targets a new directory."""
import argparse
from contextlib import contextmanager
from datetime import datetime
from hashlib import sha256
import json
import ntpath
import os
from pathlib import Path, PureWindowsPath
import shutil
from uuid import uuid4
from zipfile import ZipFile, ZIP_DEFLATED, BadZipFile
from game_path import SAVES, find_game, public_build

ROOT = Path(__file__).resolve().parent
ARCHIVES = ROOT/'backups'
MANIFEST = 'snapshot.json'


def files(root):
    if not root.is_dir():
        raise FileNotFoundError(root)
    base = root.resolve()
    for name in ('players','worlds'):
        folder = root/name
        if not folder.exists():
            continue
        for p in folder.rglob('*'):
            if p.is_file() and p.resolve().is_relative_to(base) and not p.is_symlink():
                yield p
    for p in root.iterdir():
        if p.is_file() and not p.is_symlink() and p.suffix.lower() in ('.ini','.conf','.json','.tsav'):
            yield p


def catalog(root):
    return {p.relative_to(root).as_posix():sha256(p.read_bytes()).hexdigest() for p in sorted(files(root))}


def require_saves(names):
    if not any(name.startswith(('worlds/', 'players/')) for name in names):
        raise ValueError('没有找到角色或世界文件')


def validate_name(name):
    path = PureWindowsPath(name)
    reserved = ntpath.isreserved if hasattr(ntpath, 'isreserved') else lambda part: PureWindowsPath(part).is_reserved()
    if (not path.parts or path.anchor or path.as_posix() != name or '..' in path.parts or ':' in name
            or any(part.endswith((' ','.')) or reserved(part) for part in path.parts)):
        raise ValueError(f'无效备份路径 {name}')
    if len(path.parts) > 1 and path.parts[0] not in ('players','worlds'):
        raise ValueError(f'备份包含未知目录 {name}')
    if len(path.parts) == 1 and path.suffix.lower() not in ('.ini','.conf','.json','.tsav'):
        raise ValueError(f'备份包含未知文件 {name}')


def verify(archive):
    with ZipFile(archive) as z:
        manifest = json.loads(z.read(MANIFEST))
        if not isinstance(manifest,dict) or manifest.get('format') != 1 or not isinstance(manifest.get('files'),dict):
            raise ValueError('未知备份格式或空备份')
        expected = manifest['files']
        require_saves(expected)
        members = z.namelist()
        if len({s.casefold() for s in members}) != len(members) or set(members) != {MANIFEST,*('save/'+n for n in expected)}:
            raise ValueError('备份目录与清单不一致')
        for name,digest in expected.items():
            validate_name(name)
            if sha256(z.read('save/'+name)).hexdigest() != digest:
                raise ValueError(f'文件校验失败 {name}')
    return manifest


@contextmanager
def staging_directory(parent):
    # On Windows a 0700 TemporaryDirectory gives files an owner-only ACL that
    # survives rename. Inherit the chosen output folder's access rules instead.
    root = parent.resolve()
    work = root / ('.siranlib-' + uuid4().hex)
    work.mkdir(mode=0o777 if os.name == 'nt' else 0o700)
    try:
        yield work
    finally:
        if work.resolve() != work:
            raise ValueError(f'临时目录路径已改变，未清理 {work}')
        shutil.rmtree(work)


def snapshot(source, directory, *, mods=None, build=None):
    source = source.resolve()
    if directory.resolve().is_relative_to(source):
        raise ValueError('备份目录不能放在游戏存档目录内')
    start = datetime.now().astimezone()
    dest = directory / (start.strftime('Tinkerlands-%Y%m%d-%H%M%S-%f')+'.zip')
    directory.mkdir(parents=True,exist_ok=True)
    before = catalog(source)
    require_saves(before)
    meta = dict(format=1,created=start.isoformat(),steam_build=build,mods=mods or {},files=before)
    with staging_directory(directory) as work:
        temp = work/dest.name
        with ZipFile(temp,'x',ZIP_DEFLATED,compresslevel=4) as z:
            for name in before:
                z.write(source/name, 'save/'+name)
            z.writestr(MANIFEST,json.dumps(meta,ensure_ascii=False,indent=2).encode())
        verify(temp)
        if catalog(source) != before:
            raise ValueError('备份期间存档发生变化，请退出游戏后重试')
        temp.rename(dest)
    return dest


def restore(archive, destination):
    if destination.exists() or (SAVES and destination.resolve().is_relative_to(SAVES.resolve())):
        raise ValueError('请选择游戏存档目录之外的新文件夹，已有内容不会被替换')
    manifest = verify(archive)
    destination.parent.mkdir(parents=True,exist_ok=True)
    with staging_directory(destination.parent) as work:
        stage = work/'recovered'
        with ZipFile(archive) as z:
            for name in manifest['files']:
                target = stage/name
                target.parent.mkdir(parents=True,exist_ok=True)
                with target.open('xb') as stream:
                    stream.write(z.read('save/'+name))
        if catalog(stage) != manifest['files']:
            raise ValueError('恢复内容校验失败')
        stage.rename(destination)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action',required=True)
    create = sub.add_parser('create')
    create.add_argument('--source',type=Path,default=SAVES)
    create.add_argument('--game-dir', type=Path, help='Steam Tinkerlands directory for build and mod metadata')
    create.add_argument('--out',type=Path,default=ARCHIVES)
    sub.add_parser('verify').add_argument('archive',type=Path)
    recover = sub.add_parser('restore')
    recover.add_argument('archive',type=Path,nargs='?')
    recover.add_argument('--out',type=Path)
    args = parser.parse_args()
    if args.action == 'create':
        if args.source is None:
            parser.error('Specify the save folder with --source')
        game = args.game_dir.resolve() if args.game_dir else find_game()
        build = public_build(game) if game else None
        mods = {p.name:sha256(p.read_bytes()).hexdigest() for p in (game/'mods').glob('*.zip')} if game else {}
        result = snapshot(args.source,args.out,mods=mods,build=build)
        print(f'备份已保存并通过校验  {result}')
        return
    if args.action == 'verify':
        meta = verify(args.archive)
        print('备份校验通过',len(meta['files']),'个文件')
        return
    archive = args.archive or max(ARCHIVES.glob('Tinkerlands-*.zip'),default=None)
    if archive is None:
        raise ValueError('没有找到备份，可将指定的备份 ZIP 拖到恢复脚本上')
    dest = args.out or ARCHIVES/('恢复-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
    meta = restore(archive,dest)
    print('来源',archive,'备份时间',meta['created'])
    print('已校验并恢复到新文件夹',dest)
    print('日常存档未覆盖。重新使用前请核对游戏和模组版本。')


if __name__ == '__main__':
    try:
        main()
    except (BadZipFile, KeyError, ValueError, OSError, RuntimeError) as error:
        raise SystemExit('操作未完成  '+str(error))
