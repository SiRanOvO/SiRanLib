# SiRanLib examples

[简体中文](README.md)

Start with **Wayfarer**. In a single-player test world, use four wood at a regular workbench to craft the Echo Ring. Equip it while below full health, hit the same enemy three times in quick succession and watch your HP.

## Pick one set

If you are reading the SDK source, run `python3 -B -X utf8 examples/build_all.py ../Demos` at the SDK root and open `Demos`. If you downloaded the examples, just extract the archive.

Exit the game. Copy **only the ZIPs from one row** from `mods/` into the game's `mods` folder. Leave these ZIPs intact and keep one copy of the runtime. Some examples share display names and stock icons. Use a test character and world, especially if you plan to place buildings and remove the content mod later.

| Example | Install together | Try it in the game |
| --- | --- | --- |
| Wayfarer · Shared gear | `SiRanLib.zip`, `wayfarer_1.0.0.zip` | Spend 2, 3 or 4 wood on Windstep Ring (+15% move speed), Last Stand (+25% melee damage below 30% HP) or Echo Ring (up to 12 HP on hit three). A gap of 4 seconds resets the count. Each enemy has a 2-second cooldown. |
| Hillside · Standalone gear | `hillside_1.0.0.zip` | Craft the first two accessories without a runtime dependency. |
| Woodcraft · Items and buildings | `SiRanLib.zip`, `woodcraft_1.0.0.zip` | Craft a peg with 1 wood, then combine it with 2 or 4 wood to make a travel stool or trail workbench. |
| Amber + Joinery · Cross-mod recipes | `SiRanLib.zip`, `amber_1.0.0.zip`, `joinery_1.0.0.zip` | Wood → plank → peg, one item per step. The debug log shows `3 planks = 21`. The quote does not charge the player. |
| TrailKit · Standalone panel | `trailkit_1.0.0.zip` | Press F7 in a world. Search for `pack` in English, check an option, save and reopen. With Chinese labels, try `bb` for 背包. Watch for a shortcut reassignment notice on entry. |

## Change a value and rebuild

Each project's `siranlib.json` lists its selected `modules`. TrailKit requests `panel` with pinyin enabled. Hillside requests just `equipment`. To change modules, run `python3 -B sync.py --starter PATH --list` from SDK 1.2.0 to preview the selection. Replace `--list` with `--write` to sync, then rebuild. If you only edit values or scripts, build directly in the project.

The extracted `projects/` folder contains six independent projects. With Python 3.11 or later, open a terminal at the example root. Change `heal` from 12 to 6 in `projects/wayfarer/src/content.json`. These commands preserve the samples and put your build in `rebuilt/`.

~~~powershell
python3 -B -X utf8 projects/wayfarer/build.py --out-dir rebuilt
python3 -B -X utf8 projects/wayfarer/dependencies.py mods/SiRanLib.zip rebuilt/wayfarer_1.0.0.zip
~~~

Exit the game, replace the ZIP with your build and restart. Check the tooltip and the healing on hit three. Edit `src/main.gml` for behavior and `src/content.json` for content. For the trading pair, build the supplier first.

~~~powershell
python3 -B -X utf8 projects/amber/build.py --out-dir rebuilt
python3 -B -X utf8 projects/joinery/build.py --mods rebuilt --out-dir rebuilt
python3 -B -X utf8 projects/joinery/dependencies.py mods/SiRanLib.zip rebuilt
~~~

[SiRanLib license](../LICENSE) · MITNC-1.1. Keep the applicable notices in `third_party/` and the built ZIPs, including the pypinyin MIT notice for TrailKit.
