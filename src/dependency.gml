// Keep the dependency check inside the consumer, including when the ZIP is absent.
OnModLoad(function() {
    variable_global_set("__@MOD@_SiRanLink", {
        owner:"@MOD@", status:"starting", seen:-1, service:undefined, required:@PARTS@,
        needs:[] // @NEEDS_API@
    });
});

function @MOD@_LibraryStatus(_link, _lib) {
    if (variable_global_exists("__ML_UPDATE__") && (variable_global_get("__ML_APPLIED__") ?? "")=="") return "scanning";
    if (!is_struct(_lib)) return "missing";
    // Static entries belong to this mod. Its logic must only see a complete registration.
    var _content = variable_global_get("__@MOD@_Content");
    if (is_struct(_content) && _content.status!="ok") return _content.status=="new" ? "starting" : "content_error";
    if (_link.service != _lib) {
        var _need = _link.required, _got = _lib.parts;
        if (_got[0]!=_need[0] || _got[1]<_need[1] || (_got[1]==_need[1] && _got[2]<_need[2])) return "incompatible";
        for (var _i=0; _i<array_length(_link.needs); _i++) {
            if (is_callable(variable_struct_get(_lib,_link.needs[_i]))) continue;
            if (_link.status!="incompatible") show_debug_message("SiRanLib client=@MOD@ missing API="+_link.needs[_i]);
            return "incompatible";
        }
        _link.service = _lib;
        _link.seen = _lib.tick;
        return "starting";
    }
    if (_link.seen==_lib.tick) return "paused";
    _link.seen = _lib.tick;
    return "ready";
}

OnModUpdate(function() {
    var _link = variable_global_get("__@MOD@_SiRanLink"), _lib = variable_global_get("__SiRanLib_API");
    var _status = @MOD@_LibraryStatus(_link,_lib);
    if (_status==_link.status) return;
    _link.status = _status;
    var _content = variable_global_get("__@MOD@_Content");
    if (is_struct(_content) && _content.status=="ok") _content.locale=-1;
    if (_status=="scanning" || _status=="starting") return;
    var _version = is_struct(_lib) ? _lib.version : "none";
    show_debug_message("SiRanLib client=@MOD@ state="+_status+" required=@REQUIRED@ installed="+_version);
    if (_status=="ready") @MOD@_OnReady();
});

function @MOD@_Library() {
    var _link = variable_global_get("__@MOD@_SiRanLink");
    if (!is_struct(_link) || _link.status!="ready" || _link.seen<_link.service.tick-1) return undefined;
    // The two update counters can freeze together when the player selects All Off.
    var _off = variable_global_get("__ML_DISABLED_SCRIPTS__");
    if (is_struct(_off) && (variable_struct_exists(_off,"siranlib@main") || variable_struct_exists(_off,"@MOD@@main"))) return undefined;
    return _link.service;
}

function @MOD@_Ready() { return !is_undefined(@MOD@_Library()); }

@CALLS@
