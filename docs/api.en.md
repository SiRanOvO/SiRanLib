# Script API reference

[Home](../README.en.md) · [简体中文](api.md) · [Triggers and timers](equipment.en.md) · [Service list](../shared.py)

Replace the example function prefix with your own `prefix`. A project called `amber` calls `amber_Item`. In shared mode register callbacks in `_OnReady`, which runs again on service recovery. In standalone mode use the generated `OnModLoad` or your own native callback. The two modes deliver events on separate channels.

## Items and inventory

| Call | Result and scope |
| --- | --- |
| `amber_Ready()` | Shared only. Whether the runtime is available this frame. |
| `amber_SessionReady()` | True for a living single-player character with the map initialized and region in sync. Required for inventory and records. |
| `amber_Item("tinkerlands:wood")` | Returns `id, key, label, icon, stack, tier` or `undefined`. The returned `key` is the native key. |
| `amber_Row("ITEM", "amber:plank")` | Looks up the current row in `ITEM`, `BUFF`, `RECIPE` or `INTERACTABLE`. Returns `undefined` on failure. |
| `amber_BagCount("amber:plank")` | Quantity in the bag or `undefined` for an unknown item or unavailable session. |
| `amber_BagChange("tinkerlands:wood", -3)` | Positive to give, negative to take. Use the actual signed `moved` value for settlement. |

Change quantities only for ordinary stackable base-game items. Equipment, blueprints, string IDs and matching stacks with favorites, upgrades or extra data are protected. `ok` means complete, `partial` means some moved, `full` means no space and `insufficient` means nothing was deducted. `unknown`, `invalid`, `unsupported`, `protected` and `unavailable` leave quantities unchanged. An inventory operation and a record write can fail independently.

## Save mod data

Records are scoped to a mod and a `player`, `world` or specific `island` within the world. Store JSON-compatible structs. Use persistent names instead of instances or temporary row numbers. The game writes records to disk on save.

~~~gml
var _record = amber_ReadRecord("player", "visits");
if (_record.status == "missing") {
    var _result = amber_WriteRecord("player", "visits", 1, {total:1});
    show_debug_message(_result);
}
~~~

- `_ReadRecord(scope, key, backup)` accepts an optional third argument. Pass `true` for the previous copy. With `ok` or `backup` read `version` and `data`. Other statuses are `missing`, `corrupt` and `unavailable`. A damaged current copy with a usable previous one returns `backup` without overwriting anything.
- `_WriteRecord(scope, key, version, data)` returns a status string. New records and same-version updates can return `ok`. Invalid arguments return `invalid` and a version conflict returns `version_mismatch`. Call `_RestoreRecord(scope, key)` to explicitly restore the previous valid copy.
- `_MigrateRecord(scope, key, target, convert)` calls `convert(oldVersion, data)` for each version. Return the next version's struct at each step. It commits only after all steps succeed. A non-struct result returns `migration_failed`.

## Events and cross-mod queries

`amber_Listen("bag.change", "audit", amber_LogChange)` registers by event and subscriber name. Register again to replace a callback or pass `undefined` to unsubscribe. `amber_Emit("amber:open", data)` dispatches synchronously and returns the number of deliveries.

| Event | Payload |
| --- | --- |
| `drop.create` | Drop instance. The item ID may arrive later. Check the instance still exists next frame. |
| `harvest.hit`, `object.destroy` | `object, kind, px, py` and `kind, i, j` respectively. |
| `mob.death`, `player.death` | Mob instance or local player. |
| `bag.change` | `client, key, moved, after` for changes made through this channel. |

For a single reply, both projects use shared mode. The [supplier](../examples/trade/amber.gml) calls `amber_Provide("price", 1, amber_Price)` inside `amber_OnReady`. This adds the supplier's namespace and returns a boolean. Register again to replace the handler or pass `undefined` to withdraw it. The number 1 is the API major version agreed by both mods.

~~~gml
var _reply = joinery_Request("amber:price", 1, {quantity:3});
if (_reply.status == "ok") show_debug_message(_reply.value);
~~~

The [consumer](../examples/trade/joinery.gml) subscribes to `amber:open` and requests a quote immediately to handle either startup order. Read `value` only on `ok`, which gives 21 here. `missing` means no registration, `incompatible` includes the provider's `major`, and `unavailable` means a service is inactive. Calls are synchronous and handler errors propagate to the caller.

## Standalone tools

The [settings entry point](../starter/main.gml) shows how to call `_Option`, `_CreatePanel`, `_Step` and `_Draw`. For custom controls, see the [color picker snippet](../examples/picker.gml). Rectangles use `[x,y,width,height]`. Run `_UIMouse` before `_UIClick` and `_UIScroll` each frame. When `pointer.closing` is true, retain input until `_UIMouse` returns false. See [item_ui.gml](../src/item_ui.gml) for item slots and tooltips.

Enable sampling with `_Profile(true)`. Capture the start with `_BeginSample()`, accumulate with `_EndSample("label", start)` and log `SIRAN_PROFILE` with `_Report()`. Use `_Profile(false)` to clear and stop sampling.
