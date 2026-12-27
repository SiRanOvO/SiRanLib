// Store only the mod's own JSON in fields already saved by the native game.
function @MOD@_SessionReady() {
    var _p = MY_PLAYER;
    if (!instance_exists(_p) || _p.isDead || !MINIMAP.initialized || _p.netRegion != WORLD.currentRegion) return false;
    var _online = method(undefined, asset_get_index("net_is_connected"));
    return !_online();
}
