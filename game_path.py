"""Find a Steam install without assuming a drive, library name or user name."""
import os
from pathlib import Path
import re


APP_ID = '2617700'
SAVES = Path(os.environ['LOCALAPPDATA'])/'Tinkerlands' if 'LOCALAPPDATA' in os.environ else None


def libraries():
    if os.name != 'nt':
        return
    import winreg
    for hive, key, field in (
        (winreg.HKEY_CURRENT_USER, r'Software\Valve\Steam', 'SteamPath'),
        (winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\WOW6432Node\Valve\Steam', 'InstallPath'),
    ):
        try:
            with winreg.OpenKey(hive, key) as entry:
                steam = Path(winreg.QueryValueEx(entry, field)[0])
        except OSError:
            continue
        yield steam
        vdf = steam/'steamapps/libraryfolders.vdf'
        if vdf.is_file():
            for folder in re.findall(r'"path"\s+"([^"]+)"', vdf.read_text(encoding='utf-8')):
                yield Path(folder.replace('\\\\', '\\'))


def find_game():
    if os.environ.get('TINKERLANDS_DIR'):
        return Path(os.environ['TINKERLANDS_DIR']).resolve()
    for root in libraries():
        game = root/'steamapps/common/Tinkerlands'
        if (game/'Tinkerlands.exe').is_file():
            return game.resolve()
    return None


def public_build(game):
    if not game or not (game/'Tinkerlands.exe').is_file():
        raise ValueError('Select your Steam Tinkerlands folder with --game-dir PATH or TINKERLANDS_DIR')
    manifest = game.parent.parent / f'appmanifest_{APP_ID}.acf'
    text = manifest.read_text(encoding='utf-8')
    match = re.search(r'"buildid"\s+"(\d+)"', text)
    if (not match or not re.search(r'"appid"\s+"2617700"', text)
            or any(branch.lower() not in ('', 'public') for branch in re.findall(r'"BetaKey"\s+"([^"]*)"', text, re.I))):
        raise ValueError(f'Expected Tinkerlands on the Steam public branch. Check {manifest}')
    return match.group(1)
