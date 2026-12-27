# SiRanLib for Tinkerlands

[简体中文](README.md) · [Quick start](docs/quickstart.en.md) · [Playable examples](examples/README.en.md) · [License](LICENSE)

SiRanLib is a shared runtime for Tinkerlands on the Windows Steam public build in single-player. **Runtime 1.1.0** records building IDs for each island and matches placed buildings by key when the mod load order changes.

For [Tinkerlands Storage](https://github.com/SiRanOvO/TinkerlandsStorage/releases/latest), install both `Tinkerlands_Storage_1.0.0.zip` and [SiRanLib.zip](https://github.com/SiRanOvO/SiRanLib/releases/latest/download/SiRanLib.zip). **SDK 1.2.0** is for mod authors.

## Choose a download

[Download the latest release](https://github.com/SiRanOvO/SiRanLib/releases/latest)

| Goal | Download | What to do |
| --- | --- | --- |
| Play a mod that requires SiRanLib | `SiRanLib.zip` | Exit Tinkerlands, browse its local files in Steam and put the runtime and the mod ZIPs in `mods`. Leave the ZIPs intact. |
| Make a mod | `SiRanLib-SDK.zip` | Extract outside the game. Use Python 3.11 or later. The SDK includes the generators and an offline pinyin dictionary. |
| Try a working mod and edit it | `SiRanLib-Examples.zip` | Extract and follow the README. Pick one set of ZIPs. Editable source is in `projects/`. The runtime is included. |

Keep one copy of the runtime. To update, exit the game, replace the file and remove any duplicate copies under old names. If you use ModList, enable both the mod and the runtime. ModList is optional. SiRanLib has no menu of its own.

## First use in an existing world

Back up your character and world. Keep the building mods and load order from your last good save. With the runtime enabled, visit each island where you placed mod buildings. Check their positions and interactions, then save each island once. That save establishes its first ID record. If buildings have already changed into other objects, restore a known good backup first.

Keep the runtime enabled. If a placed building is missing its definition, loading stops at the main menu. Restore the mod that provides the missing building and try again.

## Make a ring

Run these commands at the SDK root. You can move the generated project and build it independently.

~~~powershell
python3 -B -X utf8 new_mod.py hillside ../Hillside --modules equipment --example-equipment
python3 -B -X utf8 ../Hillside/build.py
~~~

Put `Hillside/hillside_1.0.0.zip` in the game's `mods` folder. At a regular workbench in a single-player test world, spend two wood on a Windstep Ring and equip it for +15% movement speed. Change `movementSpeedPercent` in `src/content.json` to try a different bonus. The [shared example](docs/equipment.en.md) also heals the player on repeated hits.

## Developer guides

- [Create a project, refresh shared files and troubleshoot dependencies](docs/quickstart.en.md)
- [Item names, recipes, buildings and existing maps](docs/content.en.md)
- [Accessories, armor, sets, timers and triggers](docs/equipment.en.md)
- [API reference, inventory, records, events and cross-mod queries](docs/api.en.md)
- [Packaging, offline checks, isolated diagnostics and save recovery](docs/tools.en.md)

SiRanOvO maintains this community project independently of the official Mod Tool. Include the game build, relevant ZIP names, steps to reproduce and useful log lines when reporting issues. Check for personal data and local paths before sharing any report.

## License

Original SiRanLib code, examples and documentation use [MIT + No Capture License 1.1](LICENSE) (`LicenseRef-MITNC-1.1`), a source-available license with exclusions. Keep the full license and attribution when redistributing covered material or direct modifications. The template automatically includes a copy in each built ZIP. Authors choose the terms for independent, unrelated work. The dictionary was generated with [pypinyin 0.55.0](https://github.com/mozillazg/python-pinyin) and carries its [MIT notice](third_party/LICENSE-pypinyin.txt). Tinkerlands and its assets belong to their respective owners.
