// Per-mod preferences. IDs are stable across translation and list reordering.
function @MOD@_Option(_key, _english, _chinese, _default = false) {
    return {key:_key, labels:[_english, _chinese], initial:_default, value:_default};
}

function @MOD@_ReadSettings(_panel, _options) {
    ini_open("@MOD@.ini");
    _panel.anchorX = clamp(ini_read_real("window", "x", 0.5), 0, 1);
    _panel.anchorY = clamp(ini_read_real("window", "y", 0.5), 0, 1);
    for (var _i = 0; _i < array_length(_options); _i++) {
        var _o = _options[_i];
        _o.value = ini_read_real("options", _o.key, _o.initial ? 1 : 0) != 0;
    }
    ini_close();
}

function @MOD@_PlacePanel(_panel, _gw, _gh) {
    _panel.x = round(max(0, _gw - _panel.w) * _panel.anchorX);
    _panel.y = round(max(0, _gh - _panel.h) * _panel.anchorY);
}

function @MOD@_WriteSettings(_panel, _options) {
    var _dx = display_get_gui_width() - _panel.w, _dy = display_get_gui_height() - _panel.h;
    if (_dx > 0) _panel.anchorX = clamp(_panel.x / _dx, 0, 1);
    if (_dy > 0) _panel.anchorY = clamp(_panel.y / _dy, 0, 1);
    ini_open("@MOD@.ini");
    ini_write_real("window", "x", _panel.anchorX);
    ini_write_real("window", "y", _panel.anchorY);
    if (variable_struct_exists(_panel, "shortcut")) ini_write_real("keyboard", "panel", _panel.shortcut);
    for (var _i = 0; _i < array_length(_options); _i++) {
        var _o = _options[_i];
        ini_write_real("options", _o.key, _o.value ? 1 : 0);
    }
    ini_close();
}

function @MOD@_ResetSettings(_panel, _options) {
    for (var _i = 0; _i < array_length(_options); _i++) _options[_i].value = _options[_i].initial;
    _panel.x = round(max(0, display_get_gui_width() - _panel.w) / 2);
    _panel.y = round(max(0, display_get_gui_height() - _panel.h) / 2);
}

function @MOD@_UIDrawSwitch(_x, _y, _z, _on) {
    var _bg = _on ? make_color_rgb(62, 132, 118) : make_color_rgb(84, 69, 101);
    var _fg = _on ? make_color_rgb(158, 248, 209) : make_color_rgb(187, 170, 201);
    @MOD@_UIFill([_x, _y, 24*_z, 12*_z], _bg);
    @MOD@_UIFill([_x+(_on ? 14 : 2)*_z, _y+2*_z, 8*_z, 8*_z], _fg);
}
