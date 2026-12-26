// A single registry is shared by v1 participants, independent of ZIP load order.
function @MOD@_Hub() {
    if (!variable_global_exists("__SiRanLib_v1")) {
        variable_global_set("__SiRanLib_v1", {keys:{}, owner:"", listeners:{}, bridge:"", notices:[]});
    }
    return variable_global_get("__SiRanLib_v1");
}

function @MOD@_KeyOwner(_code) {
    return variable_struct_get(@MOD@_Hub().keys, string(_code)) ?? "";
}

function @MOD@_KeyName(_code) { return _code == 0 ? "-" : "F" + string(_code-111); }

function @MOD@_Bind(_p, _code) {
    var _hub = @MOD@_Hub();
    if (_code < 112 || _code > 123 || floor(_code) != _code) return false;
    var _owner = @MOD@_KeyOwner(_code);
    if (_owner != "" && _owner != "@MOD@") return false;
    if (_p.shortcut != 0) variable_struct_remove(_hub.keys, string(_p.shortcut));
    variable_struct_set(_hub.keys, string(_code), "@MOD@");
    _p.shortcut = _code;
    return true;
}

function @MOD@_RegisterPanel(_p, _preferred) {
    var _hub = @MOD@_Hub();
    _p.shortcut = 0; _p.binding = false;
    ini_open("@MOD@.ini");
    var _requested = ini_read_real("keyboard", "panel", _preferred);
    ini_close();
    if (@MOD@_Bind(_p, _requested)) return;
    // Avoid assigning F6 automatically. The installed QoL uses it for reforging.
    var _choices = [118,119,120,121,112,113,114,115,116,122,123,117];
    for (var _i = 0; _i < array_length(_choices); _i++) if (@MOD@_Bind(_p, _choices[_i])) break;
    array_push(_hub.notices, {client:"@MOD@", code:_p.shortcut, expiresAt:0, font:undefined});
    show_debug_message("SIRAN_BIND " + json_stringify({client:"@MOD@", requested:_requested, owner:@MOD@_KeyOwner(_requested), assigned:_p.shortcut}));
}

// Show reassigned keys in sequence after entering the world, not on the title screen.
function @MOD@_KeyNotice(_hub) {
    if (array_length(_hub.notices)==0 || !instance_exists(MY_PLAYER) || !MINIMAP.initialized) return;
    var _entry = _hub.notices[0];
    if (_entry.expiresAt == 0) _entry.expiresAt = get_timer() + 5000000;
    if (_entry.expiresAt <= get_timer() || (_entry.code != 0 && @MOD@_KeyOwner(_entry.code) != _entry.client)) {
        array_delete(_hub.notices,0,1); return;
    }
    if (_hub.owner != "" || MINIMAP.fullscreen) return;
    var _cn = @MOD@_Chinese(), _gw = display_get_gui_width(), _gh = display_get_gui_height();
    var _z = min(_gw/800,_gh/450), _top = round(_gh*0.16);
    var _msg = _entry.client + (_cn ? "   快捷键已改为 " : "   Shortcut changed to ") + @MOD@_KeyName(_entry.code);
    if (_entry.code == 0) _msg = _entry.client + (_cn ? "   没有可用快捷键" : "   No free shortcut");
    if (_cn && _entry.font != variable_global_get("__FONTS").normal) {
        var _ensure = method(undefined,asset_get_index("font_ttf_ensure"));
        _ensure(_msg,variable_global_get("__FONTS").normalString);
        _entry.font = variable_global_get("__FONTS").normal;
    }
    var _old = draw_get_color(), _alpha = draw_get_alpha(), _gold = make_color_rgb(255,218,150);
    var _w = min(_gw-16*_z, max(224, 12*string_length(_msg))*_z);
    @MOD@_UIFill([(_gw-_w)/2,_top,_w,26*_z],make_color_rgb(43,33,58));
    GUI.DrawText(_gw/2,_top+13*_z,_msg,5,_gold,1,1.18*_z);
    draw_set_color(_old); draw_set_alpha(_alpha);
}

// Call these two functions for custom modal panels that use the same input policy.
function @MOD@_AcquireUI() {
    var _hub = @MOD@_Hub();
    if (_hub.owner != "" && _hub.owner != "@MOD@") return false;
    _hub.owner = "@MOD@";
    return true;
}

function @MOD@_ReleaseUI() {
    var _hub = @MOD@_Hub();
    if (_hub.owner == "@MOD@") _hub.owner = "";
}

function @MOD@_BindLayout(_p) {
    var _z = _p.z;
    _p.keyButton = [_p.x+190*_z, _p.y+11*_z, 41*_z, 22*_z];
    _p.keyCells = [];
    for (var _i = 0; _i < 12; _i++) {
        array_push(_p.keyCells, [_p.x+(16+71*(_i mod 4))*_z,_p.y+(66+36*(_i div 4))*_z,66*_z,30*_z]);
    }
}

function @MOD@_EditBinding(_p, _escape) {
    var _u = _p.pointer;
    if (_escape || @MOD@_UIClick(_u, _p.cancel)) { _p.binding = false; return; }
    for (var _i = 0; _i < 12; _i++) {
        var _code = 112 + _i;
        if (@MOD@_UIClick(_u, _p.keyCells[_i]) || keyboard_check_pressed(_code)) {
            _p.conflict = @MOD@_KeyOwner(_code);
            if (_p.conflict == "" || _p.conflict == "@MOD@") {
                _p.pendingKey = _code; _p.binding = false; _p.conflict = "";
            }
            return;
        }
    }
}

function @MOD@_DrawBinding(_p) {
    var _cn = _p.lang == 1, _z = _p.z, _x = _p.x+16*_z, _u = _p.pointer;
    var _gold = make_color_rgb(251,209,137), _muted = make_color_rgb(210,195,221);
    var _title = _cn ? "窗口快捷键" : "Panel shortcut";
    var _hint = _cn ? "选择按键，返回后点保存生效" : "Choose a key, then Save on the panel";
    GUI.DrawText(_x, _p.y+22*_z, _title, 4, _gold, 1, 1.46*_z);
    GUI.DrawText(_x, _p.y+45*_z, _hint, 4, _muted, 1, 1.07*_z);
    var _status = _p.conflict;
    for (var _i = 0; _i < 12; _i++) {
        var _code = 112+_i, _owner = @MOD@_KeyOwner(_code), _rect = _p.keyCells[_i];
        var _free = _owner == "" || _owner == "@MOD@";
        if (!_free && @MOD@_Hit(_u.mx, _u.my, _rect)) _status = _owner;
        @MOD@_UIButton(_u, _rect, @MOD@_KeyName(_code), 1.28*_z, _free);
        if (_p.pendingKey == _code) @MOD@_UIFill([_rect[0], _rect[1]+_rect[3]-3*_z, _rect[2], 3*_z], _gold);
    }
    var _msg = _status == "" ? ("@MOD@   /   " + @MOD@_KeyName(_p.pendingKey)) : ((_cn ? "已占用  " : "In use by  ") + _status);
    GUI.DrawText(_x, _p.y+190*_z, _msg, 4, _status == "" ? _muted : _gold, 1, 1.16*_z);
    @MOD@_UIButton(_u, _p.cancel, _cn ? "返回" : "Back", 1.16*_z);
}
