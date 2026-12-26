OnItemCreate(function(_drop) {
    if (variable_struct_exists(@MOD@_Hub().listeners, "drop.create")) @MOD@_Emit("drop.create", _drop);
});
OnInteractableHarvest(function(_inst, _type, _x, _y) {
    if (variable_struct_exists(@MOD@_Hub().listeners, "harvest.hit"))
        @MOD@_Emit("harvest.hit", {object:_inst, kind:_type, px:_x, py:_y});
});
OnInteractableDestroy(function(_type, _i, _j) {
    if (variable_struct_exists(@MOD@_Hub().listeners, "object.destroy"))
        @MOD@_Emit("object.destroy", {kind:_type, i:_i, j:_j});
});
OnMobDeath(function(_mob) { @MOD@_Emit("mob.death", _mob); });
OnPlayerDeath(function() { @MOD@_Emit("player.death", MY_PLAYER); });
