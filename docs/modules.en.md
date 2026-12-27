# Create, sync and build selected modules

[Quick start](quickstart.en.md) · [简体中文](modules.md) · [API reference](api.en.md)

## Start with an event listener

Run these commands from the SDK 1.2.0 root. Choose a new directory for `../SignalMod`.

~~~powershell
python3 -B -X utf8 new_mod.py signalmod ../SignalMod --modules events
python3 -B -X utf8 sync.py --starter ../SignalMod --list
python3 -B -X utf8 ../SignalMod/build.py
~~~

`--list` shows the resolved modules and managed files. This project syncs only `siranlib.py`, `bundle.py`, `third_party/LICENSE-SiRanLib.txt` and `src/events.gml`. Install only `signalmod_1.0.0.zip`. To watch events, use the following code in your own `src/main.gml`. Each harvest hit logs the type of object you struck.

~~~gml
function signalmod_HitLog(_event) {
    show_debug_message("harvest " + string(_event.kind));
}
OnModLoad(function() {
    signalmod_Listen("harvest.hit", "log", signalmod_HitLog);
});
~~~

## Choose modules

Separate names with spaces. For a standalone settings panel use `--modules panel`. For shared equipment with item lookups use `--shared --modules equipment items`. New shared projects require runtime 1.1.0 by default.

| Module | Features | Dependencies and scope |
| --- | --- | --- |
| `widgets` | Standalone controls, scrolling, preferences and search | `--pinyin` selects widgets and includes the dictionary and its license. Widgets alone open no panel. |
| `panel` | Standalone settings window and shortcut management | Includes `widgets` and `events`. New projects include an F7 checklist example. |
| `events` | Subscribe and dispatch events | Standalone mode includes timing helpers and works without a panel. |
| `records` | Read, write, restore and migrate mod records | Includes a single-player session check. |
| `items` | Named lookups, bag counts and changes | Standalone mode includes `events` and a session check. Add `widgets` for standalone slots and tooltips. |
| `content` | Define items, buildings and recipes in `src/content.json` | Includes the compiler, external item checks and language detection. Select `items` for script lookups. |
| `equipment` | Gear, native stats, conditions and sets | Includes `content` and the equipment layout. Shared mode also includes `effects` and `events` for hit triggers. |
| `contracts` | Provide or request data across mods | Shared only. |
| `effects` | Counters, cooldowns and state queries | Shared only. Works without gear definitions. |

Shared projects get selected services through `src/dependency.gml`. They keep `_Ready`, `_SessionReady` and your `_OnReady` entry point. Content definitions stay in your mod. `--example-content` requires `content` and `--example-equipment` requires `equipment`. Omit `--modules` to keep the full template. Older projects without `modules` retain their original sync scope.

## Add or remove modules later

Edit `siranlib.json` to add records to the event project. Only change `modules`. Keep your version, runtime requirements and other fields.

~~~json
{
  "prefix": "signalmod",
  "pinyin": false,
  "services": true,
  "modules": ["events", "records"]
}
~~~

~~~powershell
python3 -B -X utf8 sync.py --starter ../SignalMod --list
python3 -B -X utf8 sync.py --starter ../SignalMod --write
python3 -B -X utf8 sync.py --starter ../SignalMod
python3 -B -X utf8 ../SignalMod/build.py
~~~

- The first preview exits with code 1 when files differ. `--write` refreshes the selected shared files in this project. A clean check returns 0. Reordering the list does not change the build order.
- Deselected files remain on disk. The template excludes them from builds. Sync preserves `build.py`, `siranlib.json`, `src/main.gml`, `src/content.json` and existing ZIPs. When adding a panel, adapt the [panel entry point](../starter/main.gml). Remove calls from your own entry point when dropping the panel.
- Keep `content` if you have `src/content.json`. Gear or sets require `equipment`. The builder reports missing modules and common unresolved direct calls, leaving the last ZIP intact on failure. Check dynamic callbacks in the game.
- For an SDK 1.0.0 project or a custom builder, first merge module selection and packaging from the [build template](../starter/build.py.in). Keep your original script IDs, item keys, assets and version. `sync.py` leaves your build script under your control.
