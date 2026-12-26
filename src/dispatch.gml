function @MOD@_ClientActive(_client, _hub) {
    if (_client.status != "ready" || _client.seen < _hub.tick-1) return false;
    var _off = variable_global_get("__ML_DISABLED_SCRIPTS__");
    return !is_struct(_off) || (!variable_struct_exists(_off,"siranlib@main") && !variable_struct_exists(_off,_client.owner+"@main"));
}

// Replace by subscriber ID. Dispatch works from a snapshot so a handler can unsubscribe.
function @MOD@_Listen(_event, _id, _callback, _client = undefined) {
    var _listeners = @MOD@_Hub().listeners;
    var _key = (is_undefined(_client) ? "@MOD@" : _client.owner) + "/" + _id;
    var _old = variable_struct_get(_listeners, _event) ?? [], _next = [];
    for (var _i = 0; _i < array_length(_old); _i++) {
        if (_old[_i].key != _key) array_push(_next, _old[_i]);
    }
    if (!is_undefined(_callback)) array_push(_next, {key:_key, handler:_callback, client:_client});
    if (array_length(_next) == 0) variable_struct_remove(_listeners, _event);
    else variable_struct_set(_listeners, _event, _next);
}

function @MOD@_Emit(_event, _data) {
    var _hub = @MOD@_Hub(), _list = variable_struct_get(_hub.listeners, _event);
    if (is_undefined(_list)) return 0;
    var _delivered = 0;
    for (var _i = 0; _i < array_length(_list); _i++) {
        // Pausing a client stops its native callbacks, but does not erase subscriptions.
        var _client = variable_struct_get(_list[_i], "client");
        if (!is_undefined(_client) && !@MOD@_ClientActive(_client, _hub)) continue;
        var _callback = _list[_i].handler;
        _callback(_data);
        _delivered++;
    }
    return _delivered;
}
