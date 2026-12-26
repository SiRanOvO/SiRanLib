"""Run the diagnostic script in a disposable copy on an inactive Windows desktop."""
from contextlib import contextmanager
import ctypes
import json
import os
from pathlib import Path
import shutil
import struct
import tempfile
import time
from zipfile import ZIP_DEFLATED, ZipFile

from background_game import launch_background_game
from game_path import APP_ID, SAVES, find_game
from siranlib import LANGUAGES, script_record

GAME = find_game()
PROBE_NAME = 'ZZ_Qol_QA.zip'
KEY = 'QolQA@main'
SCRIPT_ID = 64297


@contextmanager
def scratch(output, base):
    if Path(__file__).with_name('workspace_qa.py').is_file():
        import workspace_qa
        with workspace_qa.scratch_run('siran-check', evidence=output, screenshots=('game/*.png',)) as root:
            yield root, workspace_qa.game_env(root, APP_ID)
            workspace_qa.copy_evidence(root, output/root.name, ('*.log', 'game/*.png'))
        return
    base.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=base, prefix='siran-check-') as tmp:
        root = Path(tmp)
        temp = root/'temp'
        temp.mkdir()
        env = dict(os.environ, LOCALAPPDATA=str(root/'localappdata'), APPDATA=str(root/'appdata'),
                   TEMP=str(temp), TMP=str(temp), TMPDIR=str(temp), SteamAppId=APP_ID)
        try:
            yield root, env
        finally:
            for log in root.glob('*.log'):
                dest = output/root.name
                dest.mkdir(exist_ok=True)
                shutil.copy2(log, dest/log.name)


def script_package(path, key, ident, source):
    with ZipFile(path, 'w', ZIP_DEFLATED) as package:
        for language in LANGUAGES:
            package.writestr(language, '{}')
        package.writestr(f'scripts/{key}.json', json.dumps(script_record(key, ident, source)))


def check_location(path, install):
    location = path.resolve()
    if (install and location.is_relative_to(install.resolve())) or (SAVES and location.is_relative_to(SAVES.resolve())):
        raise ValueError('Keep reports and scratch folders outside the game and live saves')
    return location


def run_copy(install, packages, source, output, inspect, language, world, player, scratch_dir):
    if os.name != 'nt' or SAVES is None:
        raise ValueError('Game diagnosis requires Windows. For offline checks use dependencies.py or --offline.')
    base = check_location(scratch_dir or output, install)
    config = SAVES/'useroptions.conf'
    if not config.is_file():
        raise ValueError('Start Tinkerlands once and exit to create useroptions.conf before running diagnosis.')
    with scratch(output, base) as (root, env):
        game = root/'game'
        game.mkdir()
        for path in install.iterdir():
            if path.is_file() and path.suffix.lower() in ('.exe', '.dll', '.ini', '.ttf', '.win'):
                shutil.copy2(path, game / path.name)
        for name in ('data', 'languages', 'fonts'):
            shutil.copytree(install/name, game/name)
        (game/'mods').mkdir()
        for package in packages:
            shutil.copy2(package, game/'mods'/package.name)
        # Redirect the GameMaker sandbox name in the copy only. Never run an unknown layout.
        with (game/'data.win').open('r+b') as data:
            data.seek(20)
            offset, = struct.unpack('<I', data.read(4))
            data.seek(offset)
            if data.read(12) != b'Tinkerlands\0':
                raise ValueError('Unrecognized data.win. Cannot isolate the save directory.')
            data.seek(offset)
            data.write(b'TKQolQA0001')
        (game/'steam_appid.txt').write_text(APP_ID+'\n', encoding='ascii')
        saves = root/'localappdata/TKQolQA0001'
        saves.mkdir(parents=True)
        settings = json.loads(config.read_text(encoding='utf-8'))
        settings.update(fullscreen=False, resolution=1, language=language)
        (saves/'useroptions.conf').write_text(json.dumps(settings), encoding='utf-8')
        (saves/'modlist.ini').write_text('[ui]\nopen="0.000000"\n', encoding='utf-8')
        if world:
            staged = saves/'worlds'/world.name
            shutil.copytree(world, staged)
            (saves/'players').mkdir()
            character = saves/'players'/player.name
            shutil.copy2(player, character)
            source = (source.replace('@QA_WORLD@', staged.as_posix()).replace('@QA_WORLD_SLOT@', staged.name)
                      .replace('@QA_PLAYER@', character.as_posix()))
        script_package(game/'mods'/PROBE_NAME, KEY, SCRIPT_ID, source.replace('@QA_GAME@', game.as_posix()+'/'))
        inspect(game, env, root)


def run_probe(game, env, log, launch):
    command = [str(game/'Tinkerlands.exe'), '-noaudio', '-nosteamrestart',
               '-output', str(log), '-debugoutput', str(log)]
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    previous = kernel.SetErrorMode(kernel.GetErrorMode() | 0x0001 | 0x0002)
    try:
        with launch(command, game, env) as process:
            deadline = time.monotonic() + 190
            while process.poll() is None and time.monotonic() < deadline:
                body = log.read_text(encoding='utf-8', errors='replace') if log.exists() else ''
                if any(marker in body for marker in ('Failed to load: mod', '[[error]', 'Game crashed!')):
                    break
                time.sleep(0.25)
            status = process.poll()
    finally:
        kernel.SetErrorMode(previous)
    if status != 0:
        raise RuntimeError(f'Isolated game failed or timed out (exit {status}). See {log.name} in the report.')
