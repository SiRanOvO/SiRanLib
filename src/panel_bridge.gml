if (_slHub.bridge == "") {
    _slHub.bridge = "@MOD@";
    OnModDrawGUIEnd(function() { @MOD@_KeyNotice(@MOD@_Hub()); });
@NATIVE_EVENTS@
}
