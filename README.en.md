# SiRanLib for Tinkerlands

[简体中文](README.md) · [Quick start](docs/quickstart.en.md) · [Playable examples](examples/README.en.md) · [License](LICENSE)

SiRanLib lets you use names such as `foundry:machine` in item definitions, recipes and equipment effects. Ship a standalone ZIP for a small mod, or share one runtime across mods for queries and per-target counters.

**SDK 1.1.0** lets you [choose modules](docs/modules.en.md). Shared mods still use **runtime 1.0.0**. This developer preview targets single-player games on the Windows Steam public build of Tinkerlands. Check affected content in a test world after game updates.

## Choose a download

Find the following assets under Releases in this repository.

| Goal | Download | What to do |
| --- | --- | --- |
| Play a mod that requires SiRanLib | `SiRanLib.zip` | Exit Tinkerlands, browse its local files in Steam and put the runtime and the mod ZIPs in `mods`. Leave the ZIPs intact. |
| Make a mod | `SiRanLib-SDK.zip` | Extract outside the game. Use Python 3.11 or later. The SDK includes the generators and an offline pinyin dictionary. |
| Try a working mod and edit it | `SiRanLib-Examples.zip` | Extract and follow the README. Pick one set of ZIPs. Editable source is in `projects/`. The runtime is included. |

Keep one copy of the runtime. To update, exit the game, replace the file and remove any duplicate copies under old names. If you use ModList, enable both the mod and the runtime. ModList is optional. SiRanLib has no menu of its own. The mod using it supplies the gameplay. Standalone mods need no extra download.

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
