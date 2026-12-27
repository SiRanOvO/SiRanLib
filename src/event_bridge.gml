// Older panels register shortcut notices and native events as one bridge.
// Leave that slot free and forward only while there is no panel bridge.
function @MOD@_ForwardNative(_event, _data) {
    if (@MOD@_Hub().bridge == "") @MOD@_Emit(_event, _data);
}
if (_slHub.bridge == "" && !variable_struct_exists(_slHub, "eventBridge")) {
    _slHub.eventBridge = "@MOD@";
@NATIVE_EVENTS@
}
