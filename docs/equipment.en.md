# Equipment and triggers

[Home](../README.en.md) · [简体中文](equipment.md) · [Accessories](../examples/equipment.json) · [Armor and incoming hits](../tests/equipment_extra.json)

Follow the [quick start](quickstart.en.md) to create the shared `wayfarer` project. Edit `src/content.json`. The builder creates the native items, buffs, callbacks and bilingual tooltips. Try these accessories at a regular workbench.

| Accessory | Wood | Effect |
| --- | ---: | --- |
| `wayfarer:windstep` Windstep Ring | 2 | +15% movement speed. |
| `wayfarer:last_stand` Last Stand | 3 | +25% melee damage while strictly below 30% of effective maximum HP. |
| `wayfarer:echo` Echo Ring | 4 | Restore up to 12 HP on the third hit against the same target. Each valid hit refreshes a 4-second window. Each target has its own 2-second cooldown. |

Use `new_mod.py hillside ../Hillside --example-equipment` for the standalone version with the first two accessories. The content mod owns the static items and native bonuses. If the runtime is missing, disabled or incompatible, Echo remains craftable and its tooltip says the trigger is unavailable.

## Define an item

| Field | Format and scope |
| --- | --- |
| `slot` | `accessory`, `head`, `body` or `legs`. Equipment stacks are limited to 1. |
| `name`, `description` | `["English", "简体中文"]`. Name is required. Description is optional. |
| `icon`, `sprite`, `handSprite` | Use game asset names. All pieces need an icon. Armor needs a worn sprite, and chest armor also needs a hand sprite. Optional armor `defense` is a positive integer. |
| `inInventory` | Accessories only. `true` enables passive bonuses in the bag and rules out hit triggers. |
| `effects` | An array of native buff names, e.g. `["tinkerlands:mp_max_100"]`. The game controls stacking of duplicate entries. |
| `stats` | Map stat names to nonzero values. Enter percentages directly as 15 or -25. |
| `condition` | `{"healthBelowPercent":30}` gates only the item's `stats`. Use a threshold above 0 and up to 100. This group cannot change its own HP cap. A new cap after equipping gear may take one update to register. |
| `sets` | A top-level map from qualified set names to `pieces` and `stats`. Use at least two distinct local items. Each item belongs to one set at most. Armor slots must be unique. The first piece carries the bonus. Equip all pieces outside vanity slots. |

Supported `stats` keys are grouped below. Percentages have a lower bound of -100. Critical chances are capped at 100.

- Caps use `maxHealth` and `maxMana`.
- Speed and cost use `movementSpeedPercent` and `manaCostPercent`.
- Damage uses `meleeDamagePercent`, `rangedDamagePercent`, `magicDamagePercent`, `summonDamagePercent` and `musicDamagePercent`.
- Critical chance uses `criticalChancePercent` and `musicCritPercent`.

## Hits and timers

This fragment comes from the Echo Ring. Triggers require a worn accessory in shared mode. `onHit` counts per victim and `onHurt` counts per attacker. Both require positive damage and a valid instance. One swing may generate multiple native damage callbacks.

~~~json
{"onHit": {"hits": 3, "windowSeconds": 4, "cooldownSeconds": 2, "heal": 12}}
~~~

`heal` is a required positive integer. `hits` defaults to 1. Omit `windowSeconds` for one hit and supply a positive window for multiple hits. `cooldownSeconds` defaults to 0. Hits during cooldown do not count. Triggering at full HP consumes the count. Listen for `wayfarer:echo.onHit` with `_Listen` to read `owner`, `target`, `damage` and `item`. The event indicates a trigger. The HP cap still limits actual healing.

For custom counters use this snippet in your callback with a valid `_target` instance. List mandatory script APIs in `needsApi` using `advanceEffect`, `effectState` or `clearEffect`.

~~~gml
var _hit = wayfarer_AdvanceEffect("mark", _target, 3, 4, 2, "wayfarer:echo");
if (_hit.status == "triggered") show_debug_message("mark ready");
var _state = wayfarer_EffectState("mark", _target);
~~~

- `_AdvanceEffect(name, target, hits, window, cooldown, worn)` accepts an optional final argument. Status is `stacking`, `triggered`, `cooldown`, `invalid` or `unavailable`. Pass `undefined` as the target for a global timer.
- `_EffectState(name, target)` returns `idle`, `stacking`, `cooldown` or `unavailable`. Read `stacks` and `remaining` seconds when available. `_ClearEffect(name, target)` returns whether a counter was removed. Omitting the target from either call selects a global timer.
- Counters are separate per mod, name and target. Pauses and cutscenes freeze them. Changing players or regions, losing a target or unequipping the last bound accessory clears the corresponding state and cooldown. Counters do not survive a restart.

The [native adapter](../equipment_native.py) and [layout](../equipment-layout.json) supply the fields and IDs used at build time. After a game update, [compare the layout](tools.en.md) and rebuild affected content mods if native IDs changed.
