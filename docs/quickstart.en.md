# Build your first mod

[Home](../README.en.md) · [简体中文](quickstart.md) · [Examples](../examples/README.en.md)

Extract the SDK outside the game folder. Open a terminal in the directory containing `new_mod.py`. The commands use the Python 3.11+ standard library. On Windows you can replace `python3` with `py -3` after checking `py -3 --version`. Creating and building projects works offline without GameMaker, the official Mod Tool or another mod's source tree.

## Choose a template

| What you need | Option | Players install |
| --- | --- | --- |
| Settings, items, basic buildings, recipes, native stats or sets | Standalone by default | Your ZIP |
| A settings panel with Chinese pinyin and initial search | `--pinyin`, standalone only | Your ZIP |
| Shared services, cross-mod queries or hit counters | `--shared` | Your ZIP and one `SiRanLib.zip` |

Both modes support static items from other mods, inventory helpers, records and events. Shared projects start with `_OnReady`. The default standalone project includes a checklist panel. Equipment examples replace this entry point with minimal gear logic.

These examples select features with `--modules`. Omit it for the full template. See [modules and sync](modules.en.md) to add or remove features or migrate an existing project.

## Standalone settings panel

~~~powershell
python3 -B -X utf8 new_mod.py trailkit ../TrailKit --modules panel --pinyin
python3 -B -X utf8 ../TrailKit/build.py
~~~

Choose a new target folder. Copy `TrailKit/trailkit_1.0.0.zip` into the game's `mods` folder. Enter a single-player world, press F7 and search for `pack`. Select an option, save and reopen. If the key was already taken, use the shortcut shown in the game. With Chinese labels, try `bb` for 整理背包.

Find `trailkit_Options` in your project's `src/main.gml`. Each option takes a stable settings key, an English label, a Simplified Chinese label and an optional default. Read `_p.saved.bag` in gameplay code to apply only saved choices. Both Chinese locales use Simplified Chinese. Other locales use English.

## Shared equipment

~~~powershell
python3 -B -X utf8 build.py --out-dir ../GearMods
python3 -B -X utf8 new_mod.py wayfarer ../Wayfarer --shared --modules equipment items --example-equipment
python3 -B -X utf8 ../Wayfarer/build.py --out-dir ../GearMods
python3 -B -X utf8 dependencies.py ../GearMods
~~~

The first command builds the runtime and the third builds your content mod. Once the check passes, install both ZIPs from `GearMods` in `mods`. Spend four wood at a regular workbench and try the Echo Ring using the [equipment guide](equipment.en.md). Rebuild your project after editing `Wayfarer/src/content.json`.

## Files you maintain

- In `siranlib.json`, `prefix` is your namespace and function prefix. `requires.siranlib` sets the minimum runtime version within the same major version. Put mandatory APIs at the top level, for example `"needsApi": ["row", "request"]`. See `api` in the runtime ZIP's `siranlib.json` for available names. The equipment builder declares the required trigger API automatically.
- Set your mod's `VERSION` in `build.py`. Choose the final namespace at creation. Use `--id` to retain an existing script registration number.
- Keep mod logic in `src/main.gml`. Put [items and recipes](content.en.md) in `src/content.json`. Change the sample namespace to your project's `prefix` when copying a definition.
- Run `python3 -B sync.py --starter ../Wayfarer` from the SDK to list changes to shared files. Add `--write` to replace the listed files and then rebuild. Your entry point, content, configuration and `build.py` stay under your control. Compare older builders with the [current template](../starter/build.py.in).

## Troubleshoot startup

Look for `SiRanLib client=wayfarer state=ready` in the debug log. `missing` means no provider was found, `paused` means the provider stopped updating and `incompatible` means a version or required API mismatch. Check for duplicate copies, disabled mods and files from different previews. For `content_error` search for `SIRAN_CONTENT_FAIL` and inspect the named item, recipe or station. Exit the game before changing ZIPs.

`_OnReady` runs again when service resumes. Use it for registrations and lookups. Make sure rewards cannot be granted twice. In native callbacks check `wayfarer_Ready()`, then `wayfarer_SessionReady()` for inventory or record access. See the [API reference](api.en.md).
