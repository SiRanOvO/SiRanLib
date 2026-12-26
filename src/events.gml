// Timing is opt-in. Record bounded aggregates, never one struct per frame.
function @MOD@_Profile(_enable) {
    variable_global_set("__@MOD@_Timing", _enable ? {} : undefined);
}

function @MOD@_BeginSample() {
    return is_struct(variable_global_get("__@MOD@_Timing")) ? get_timer() : -1;
}

function @MOD@_EndSample(_label, _start) {
    if (_start < 0) return;
    var _elapsed = get_timer() - _start, _stats = variable_global_get("__@MOD@_Timing");
    var _row = variable_struct_get(_stats, _label);
    if (is_undefined(_row)) {
        _row = {calls:0, total_us:0, max_us:0};
        variable_struct_set(_stats, _label, _row);
    }
    _row.calls++; _row.total_us += _elapsed; _row.max_us = max(_row.max_us, _elapsed);
}

function @MOD@_Report() {
    var _data = {client:"@MOD@", samples:variable_global_get("__@MOD@_Timing")};
    show_debug_message("SIRAN_PROFILE " + json_stringify(_data));
    return _data;
}

@DISPATCH@
// Register the native callbacks once, even when several independent ZIPs are present.
@MOD@_Profile(false);
var _slHub = @MOD@_Hub();
if (_slHub.bridge == "") {
    _slHub.bridge = "@MOD@";
    OnModDrawGUIEnd(function() { @MOD@_KeyNotice(@MOD@_Hub()); });
@NATIVE_EVENTS@
}
