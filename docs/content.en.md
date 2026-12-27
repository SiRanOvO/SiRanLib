# Items, recipes and buildings by name

[Home](../README.en.md) · [简体中文](content.md) · [Full example](../examples/content.json)

Run these commands from the SDK root. The resulting `Woodcraft/src/content.json` defines a peg, a travel stool and a trail workbench. Both templates use the same format.

~~~powershell
python3 -B -X utf8 new_mod.py woodcraft ../Woodcraft --shared --example-content
python3 -B -X utf8 ../Woodcraft/build.py
python3 -B -X utf8 build.py
python3 -B -X utf8 dependencies.py SiRanLib.zip ../Woodcraft/woodcraft_1.0.0.zip
~~~

## Start with one recipe

Replacing `src/content.json` with this subset gives you a recipe for one peg from one wood at a regular workbench. Keep the generated full file to try the buildings as well.

~~~json
{
  "items": {
    "woodcraft:peg": {"name": ["Wooden peg", "木榫"], "icon": "sprItemWood", "stack": 99}
  },
  "recipes": {
    "woodcraft:cut_pegs": {"output": "woodcraft:peg", "needs": {"tinkerlands:wood": 1}}
  }
}
~~~

- `woodcraft` comes from the project `prefix`. Declare new items in your own namespace. `tinkerlands` is reserved for the base game and `siranlib` for the library. On each side of the colon, start with an ASCII letter or underscore, then use letters, digits or underscores. Names are case-sensitive. Lowercase names are recommended.
- `name` contains English, then Simplified Chinese. Use a game asset name for `icon`. Default stack sizes are 999 for ordinary items and 1 for buildings. See [equipment](equipment.en.md) for wearable items.
- `needs` accepts 1 to 8 distinct ingredients in positive integer quantities. `output` names the product. Only single-unit output is supported, so omit `amount` or set it to 1. The optional `station` defaults to `tinkerlands:working_table`.
- `building` requires `style` and `sprite`. Use `stool` for a one-tile decoration or `working_table` to reuse the regular workbench interaction and recipe group. In the full example, add two wood to a peg for a stool or four for a workbench. Custom crafting menus, arbitrary footprints and machine behavior require additional code.

## Look up a name in a script

Add these lines inside the generated `woodcraft_OnReady` with the full content file.

~~~gml
var _seat = woodcraft_Item("woodcraft:seat");
var _object = woodcraft_Row("INTERACTABLE", "woodcraft:seat");
if (!is_undefined(_seat) && !is_undefined(_object)) show_debug_message(_seat.label);
~~~

The builder generates a registration number and the engine key `woodcraft@seat`. The native item ID can be numeric or a string key. `_Row` returns a table position that can change with the loaded mods. Store `woodcraft:seat` in your records and resolve it again on use. You can change a label while keeping a published key, namespace and any explicit `id` stable.

## Use another mod's ingredient

~~~powershell
python3 -B -X utf8 examples/trade.py ../TradeDemo
python3 -B -X utf8 ../TradeDemo/joinery/build.py --out-dir ../TradeDemo/mods --mods ../TradeDemo/mods
python3 -B -X utf8 dependencies.py ../TradeDemo/mods
~~~

`joinery:make_peg` consumes `amber:plank`. Repeat `--mods` for ZIPs or directories. The builder checks external products and ingredients against keys in `items/*.json`. Missing or duplicate definitions fail the build and preserve the previous ZIP. Omitting the argument lists unchecked references. Both templates write `itemRefs`. Referencing another mod's item alone requires no shared runtime. Check stock keys, dynamic items, stations and enablement in the game.

## Existing maps and error messages

Look for `SIRAN_CONTENT_FAIL` and the failed key when an ingredient, sprite or station is unavailable. Recipes and buildings are appended only after the whole batch passes. The native loader may already have read some items. When the runtime is missing, a content mod can still register complete static definitions while dependent scripts pause.

In single-player, runtime 1.1.0 saves building keys and IDs per island. It matches keys to the current IDs and updates affected cells before the game creates buildings. Keep published keys stable. A missing definition for a placed building or a damaged ID record stops the load.

For an existing world, [back up and compare](tools.en.md) first. Keep the building mods and order from your last good save. With the runtime enabled, check positions and interactions on each affected island, then save that island. If buildings were already misplaced before its first record, restore a known good backup.
