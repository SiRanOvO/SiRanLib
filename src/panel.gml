// Gameplay reads panel.saved, while the open panel edits a separate draft.
function @MOD@_CreatePanel(_titles, _hints, _options, _preferred = 118) {
    var _p = {open:false, font:undefined, locale:-1, skin:asset_get_index("sprGUI9SliceShop"),
        titles:_titles, hints:_hints, options:_options, saved:{}};
    @MOD@_ReadSettings(_p, _options);
    @MOD@_RegisterPanel(_p, _preferred);
    @MOD@_PublishChoices(_p);
    return _p;
}

function @MOD@_PublishChoices(_p) {
    for (var _i = 0; _i < array_length(_p.options); _i++) {
        var _o = _p.options[_i];
        variable_struct_set(_p.saved, _o.key, _o.value);
    }
}

function @MOD@_Layout(_p) {
    var _z = _p.z;
    _p.bounds = [_p.x, _p.y, _p.w, _p.h];
    _p.title = [_p.x, _p.y, _p.w, 38*_z];
    _p.field = [_p.x+16*_z, _p.y+40*_z, 280*_z, 27*_z];
    _p.view = [_p.x+16*_z, _p.y+75*_z, 280*_z, 130*_z];
    _p.reset = [_p.x+16*_z, _p.y+216*_z, 92*_z, 27*_z];
    _p.cancel = [_p.x+128*_z, _p.y+216*_z, 79*_z, 27*_z];
    _p.save = [_p.x+217*_z, _p.y+216*_z, 79*_z, 27*_z];
    @MOD@_BindLayout(_p);
}

function @MOD@_Resize(_p) {
    _p.gw = display_get_gui_width(); _p.gh = display_get_gui_height();
    _p.z = min(_p.gw / 800, _p.gh / 450);
    _p.w = 312*_p.z; _p.h = 259*_p.z;
    _p.list.bar = 9*_p.z;
    @MOD@_PlacePanel(_p, _p.gw, _p.gh);
    @MOD@_Layout(_p);
}

function @MOD@_Open(_p) {
    if (!@MOD@_AcquireUI()) return false;
    _p.pendingKey = _p.shortcut; _p.binding = false; _p.conflict = "";
    for (var _i = 0; _i < array_length(_p.options); _i++) {
        var _o = _p.options[_i];
        _o.value = variable_struct_get(_p.saved, _o.key);
    }
    _p.pointer = @MOD@_UIPointer();
    _p.list = @MOD@_UIList("choices", 5, 9); _p.search = @MOD@_Search();
    _p.lang = @MOD@_Chinese() ? 1 : 0;
    @MOD@_Resize(_p);
    _p.open = true;
    return true;
}

function @MOD@_Handle(_p, _outside, _escape) {
    var _u = _p.pointer, _s = _p.search;
    if (_u.closing) return;
    if (_p.binding) { @MOD@_EditBinding(_p, _escape); return; }
    var _editing = @MOD@_UISearch(_s, _u, _p.field, _outside, _escape);
    _p.lang = @MOD@_Chinese() ? 1 : 0;
    var _rows = @MOD@_Filter(_s, _p.list, _p.options, _p.lang);
    if (_editing) { _u.press = false; _u.wheel = 0; }
    if (@MOD@_UIClick(_u, _p.keyButton)) { _p.binding = true; _p.conflict = ""; return; }
    if (!_editing && (_escape || @MOD@_UIClick(_u, _p.cancel))) { _u.closing = true; return; }
    if (@MOD@_UIClick(_u, _p.save)) {
        if (_p.pendingKey != _p.shortcut && !@MOD@_Bind(_p, _p.pendingKey)) {
            _p.binding = true; _p.conflict = @MOD@_KeyOwner(_p.pendingKey); return;
        }
        @MOD@_WriteSettings(_p, _p.options);
        @MOD@_PublishChoices(_p);
        _u.closing = true; return;
    }
    if (@MOD@_UIClick(_u, _p.reset)) {
        @MOD@_ResetSettings(_p, _p.options);
        _s.query = ""; _p.list.first = 0;
        _rows = @MOD@_Filter(_s, _p.list, _p.options, _p.lang);
        @MOD@_Layout(_p);
    }
    @MOD@_UIDragWindow(_u, _p, _p.title, _p.gw, _p.gh);
    if (_p.bounds[0] != _p.x || _p.bounds[1] != _p.y) @MOD@_Layout(_p);
    var _chosen = @MOD@_UIScroll(_u, _p.list, _p.view, array_length(_rows));
    if (_chosen >= 0) {
        var _item = _p.options[_rows[_chosen]];
        _item.value = !_item.value;
    }
}

function @MOD@_Step(_p, _toggle) {
    var _player = MY_PLAYER;
    if (!instance_exists(_player) || _player.isDead || !MINIMAP.initialized || MINIMAP.fullscreen
        || instance_exists(objGUIMenuController) || instance_exists(objGUICodexController)
        || instance_exists(objGUIShopController) || instance_exists(objGUICraftingController)) {
        if (_p.open) { @MOD@_BlurSearch(_p.search); _p.open = false; @MOD@_ReleaseUI(); }
        return;
    }
    if (!_p.open) {
        if (!_toggle || instance_exists(objGUITextInput) || !@MOD@_Open(_p)) return;
    } else if (_toggle && !_p.binding && !instance_exists(objGUITextInput)) _p.pointer.closing = true;
    if (_p.gw != display_get_gui_width() || _p.gh != display_get_gui_height()) @MOD@_Resize(_p);
    var _esc = keyboard_check_pressed(vk_escape);
    if (_esc || keyboard_check(vk_escape) || keyboard_check_released(vk_escape)) {
        @MOD@_ClearActions(["__K_PAUSE_PRESSED"]);
        if (_p.pointer.closing) return;
    }
    _p.open = @MOD@_UIMouse(_p.pointer, _p.bounds);
    if (!_p.open) { @MOD@_ReleaseUI(); return; }
    var _outside = !_p.pointer.press && (mouse_check_button_pressed(mb_left) || mouse_check_button_pressed(mb_right));
    @MOD@_Handle(_p, _outside, _esc);
}

function @MOD@_Draw(_p) {
    var _z = _p.z, _list = _p.list, _v = _p.view, _rows = _p.search.matches, _cn = _p.lang == 1;
    var _fonts = variable_global_get("__FONTS"), _locale = variable_global_get("__LANG_ENUM");
    if (_cn && (_p.font != _fonts.normal || _p.locale != _locale)) {
        var _glyphs = _p.titles[1] + _p.hints[1] + "没有匹配项重置取消保存窗口快捷键选择按键，返回后点保存生效已占用";
        for (var _i = 0; _i < array_length(_p.options); _i++) _glyphs += _p.options[_i].labels[1];
        var _ensure = method(undefined, asset_get_index("font_ttf_ensure"));
        _ensure(_glyphs, _fonts.normalString); _p.font = _fonts.normal;
    }
    _p.locale = _locale;
    var _old = draw_get_color(), _alpha = draw_get_alpha();
    draw_set_color(c_white); draw_set_alpha(1);
    GUI.DrawContainer(_p.x, _p.y, _p.w, _p.h, _p.skin, _z, false);
    if (_p.binding) {
        @MOD@_DrawBinding(_p); draw_set_color(_old); draw_set_alpha(_alpha); return;
    }
    @MOD@_UIButton(_p.pointer, _p.keyButton, @MOD@_KeyName(_p.pendingKey), 1.08*_z);
    var _gold = make_color_rgb(251,209,137), _mint = make_color_rgb(158,248,209), _muted = make_color_rgb(198,183,215);
    var _done = 0, _n = array_length(_p.options);
    for (var _i = 0; _i < _n; _i++) if (_p.options[_i].value) _done++;
    var _title = _p.titles[_p.lang], _progress = string(_done) + " / " + string(_n);
    GUI.DrawText(_v[0], _p.y+22*_z, _title, 4, _gold, 1, 1.54*_z);
    GUI.DrawText(_v[0]+_v[2], _p.y+22*_z, _progress, 6, _mint, 1, 1.2*_z);
    @MOD@_UIDrawSearch(_p.search, _p.field, _p.hints[_p.lang], _z);
    @MOD@_UIFill(_v, make_color_rgb(46,36,62));
    if (array_length(_rows) == 0) GUI.DrawText(_v[0]+140*_z, _v[1]+65*_z, _cn ? "没有匹配项" : "No matches", 5, _muted, 1, 1.2*_z);
    var _width = is_undefined(_list.thumb) ? 280 : 267;
    for (var _i = 0; _i < min(_list.visible, array_length(_rows)-_list.first); _i++) {
        var _index = _list.first+_i, _option = _p.options[_rows[_index]], _top = _v[1]+26*_z*_i;
        if (_list.hovered == _index) @MOD@_UIFill([_v[0],_top,_width*_z,26*_z], make_color_rgb(80,63,101));
        else if (_i mod 2 == 1) @MOD@_UIFill([_v[0],_top,_width*_z,26*_z], make_color_rgb(52,41,70));
        var _label = _option.labels[_p.lang];
        GUI.DrawText(_v[0]+10*_z, _top+13*_z, _label, 4, _option.value ? _mint : c_white, 1, 1.2*_z);
        @MOD@_UIDrawSwitch(_v[0]+(_width-33)*_z, _top+7*_z, _z, _option.value);
    }
    @MOD@_UIDrawScroll(_list);
    @MOD@_UIButton(_p.pointer, _p.reset, _cn ? "重置" : "Reset", 1.16*_z);
    @MOD@_UIButton(_p.pointer, _p.cancel, _cn ? "取消" : "Cancel", 1.16*_z);
    @MOD@_UIButton(_p.pointer, _p.save, _cn ? "保存" : "Save", 1.16*_z);
    draw_set_color(_old); draw_set_alpha(_alpha);
}
