// One native editor at a time. Filter results are source indices, never row copies.
function @MOD@_Search() {
    return {query:"", editor:noone, wait:false, previous:undefined, language:-1,
        matches:[], readings:{}, label:undefined, measure:method(undefined,asset_get_index("scribble")),
        textScale:method(undefined,asset_get_index("draw_get_text_scale"))};
}

function @MOD@_FocusSearch(_s) {
    if (instance_exists(objGUITextInput)) return;
    variable_global_set("__@MOD@_SearchOwner", _s);
    create_text_input(_s.query, function(_data) {
        var _owner = variable_global_get("__@MOD@_SearchOwner");
        _owner.query = _data.text;
        _owner.editor = noone;
        _owner.wait = true;
        variable_global_set("__@MOD@_SearchOwner", undefined);
    });
    _s.editor = instance_find(objGUITextInput, 0);
    if (instance_exists(_s.editor)) {
        _s.editor.visible = false;
        _s.editor.maxLength = 64;
    }
}

function @MOD@_BlurSearch(_s) {
    if (!instance_exists(_s.editor)) return;
    _s.query = _s.editor.text;
    instance_destroy(_s.editor);
    _s.editor = noone;
    _s.wait = true;
    variable_global_set("__@MOD@_SearchOwner", undefined);
}

// Return true while clicks and keys belong to the editor. Clicking outside the
// panel ends editing without consuming a press owned by a different window.
function @MOD@_UISearch(_s, _u, _r, _outsidePress, _escape) {
    var _editing = instance_exists(_s.editor);
    if ((_editing || _s.wait) && _escape) @MOD@_ClearActions(["__K_PAUSE_PRESSED"]);
    if (_s.wait) {
        if (!_u.left && !_u.right && !_escape && !keyboard_check(vk_enter) && !keyboard_check_released(vk_enter)) _s.wait = false;
        return true;
    }
    if (_editing) _s.query = _s.editor.text;
    if (@MOD@_UIClick(_u, _r)) {
        if (_s.query != "" && _u.mx >= _r[0]+_r[2]-_r[3]) {
            if (_editing) @MOD@_BlurSearch(_s);
            _s.query = "";
        } else if (!_editing) @MOD@_FocusSearch(_s);
        return true;
    }
    if (!_editing) return false;
    var _ime = variable_global_exists("__IME_TYPING") && variable_global_get("__IME_TYPING");
    if (_outsidePress || _u.press || (_escape && !_ime)) @MOD@_BlurSearch(_s);
    return _ime || _escape || _outsidePress;
}

function @MOD@_Filter(_s, _list, _options, _language) {
    if (_s.previous == _s.query && _s.language == _language) return _s.matches;
    _s.previous = _s.query; _s.language = _language; _list.first = 0;
    var _needle = string_lower(string_trim(_s.query)), _letters = "", _rows = [];
    if (_language == 1 && string_byte_length(_needle) == string_length(_needle))
        _letters = string_replace_all(_needle, " ", "");
    for (var _i = 0; _i < array_length(_options); _i++) {
        var _label = _options[_i].labels[_language];
        if (_needle == "" || string_pos(_needle, string_lower(_label)) > 0) {
            array_push(_rows, _i);
        } else if (_letters != "") {
            var _reading = variable_struct_get(_s.readings, _label);
            if (is_undefined(_reading)) {
                _reading = @READING@;
                variable_struct_set(_s.readings, _label, _reading);
            }
            if (string_pos(_letters, _reading) > 0) array_push(_rows, _i);
        }
    }
    _s.matches = _rows;
    return _rows;
}

function @MOD@_SearchWidth(_s, _text, _font) {
    var _line = _s.measure("[" + _font + "]" + _text);
    _line.starting_format(_font, c_white);
    return _line.get_width();
}

function @MOD@_SearchLabel(_s, _hint, _editing, _width, _scale) {
    var _fonts = variable_global_get("__FONTS"), _last = _s.label;
    var _unit = _s.textScale(_scale), _locale = variable_global_get("__LANG_ENUM");
    if (is_struct(_last) && _last.query == _s.query && _last.hint == _hint && _last.locale == _locale
        && _last.editing == _editing && _last.width == _width && _last.scale == _unit && _last.font == _fonts.normal) return _last.text;
    var _text = _s.query == "" && !_editing ? _hint : _s.query;
    _text = string_replace_all(string_replace_all(_text, "[", "［"), "]", "］");
    if (_editing) _text += "|";
    if (string_byte_length(_text) != string_length(_text)) {
        var _ensure = method(undefined, asset_get_index("font_ttf_ensure"));
        _ensure(_text, _fonts.normalString);
    }
    // Keep the end that is being typed visible. Measure only on text or layout changes.
    if (@MOD@_SearchWidth(_s, _text, _fonts.normalString) * _unit > _width) {
        var _n = string_length(_text), _low = 0, _high = _n;
        while (_low < _high) {
            var _mid = ceil((_low + _high) / 2);
            var _suffix = "..." + string_copy(_text, _n - _mid + 1, _mid);
            if (@MOD@_SearchWidth(_s, _suffix, _fonts.normalString) * _unit <= _width) _low = _mid;
            else _high = _mid - 1;
        }
        _text = "..." + string_copy(_text, _n - _low + 1, _low);
    }
    _s.label = {query:_s.query, hint:_hint, locale:_locale, editing:_editing, width:_width, scale:_unit, font:_fonts.normal, text:_text};
    return _text;
}

function @MOD@_UIDrawSearch(_s, _r, _hint, _z) {
    var _editing = instance_exists(_s.editor), _mid = _r[1]+_r[3]/2;
    var _muted = make_color_rgb(193, 176, 206), _gold = make_color_rgb(251, 209, 137);
    var _label = @MOD@_SearchLabel(_s, _hint, _editing, _r[2]-_r[3]-12*_z, 1.17*_z);
    @MOD@_UIFill(_r, _editing ? _gold : make_color_rgb(116, 94, 135));
    @MOD@_UIFill([_r[0]+1,_r[1]+1,_r[2]-2,_r[3]-2], make_color_rgb(39, 29, 52));
    GUI.DrawText(_r[0]+9*_z, _mid, _label, 4, _s.query == "" && !_editing ? _muted : c_white, 1, 1.17*_z);
    if (_s.query != "") GUI.DrawText(_r[0]+_r[2]-_r[3]/2, _mid, "x", 5, _muted, 1, 1.18*_z);
}
