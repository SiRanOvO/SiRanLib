// SiRanLib palette for the native drop_text_color labels.
function @MOD@_ItemColor(_tier) {
    switch (_tier) {
        case "Tier 1": return make_color_rgb(116,223,166);
        case "Tier 2": return make_color_rgb(112,197,255);
        case "Tier 3": return make_color_rgb(199,152,250);
        case "Tier 4": return make_color_rgb(255,137,162);
        case "Tier 5": return make_color_rgb(253,205,108);
    }
    return make_color_rgb(214,203,224);
}

function @MOD@_ItemSlot(_item, _amount, _r, _mx, _my) {
    var _hot = @MOD@_Hit(_mx, _my, _r), _z = min(_r[2], _r[3])/44;
    var _old = draw_get_color(), _a = draw_get_alpha();
    draw_set_alpha(1); draw_set_color(c_white);
    @MOD@_UIFill(_r, _hot ? make_color_rgb(255,222,155) : @MOD@_ItemColor(_item.tier));
    @MOD@_UIFill([_r[0]+2*_z, _r[1]+2*_z, _r[2]-4*_z, _r[3]-4*_z],
        _hot ? make_color_rgb(92,76,111) : make_color_rgb(48,38,65));
    var _sprite = _item.icon;
    if (sprite_exists(_sprite)) {
        var _w = sprite_get_width(_sprite), _h = sprite_get_height(_sprite), _s = 24*_z/max(_w,_h);
        var _cx = _r[0]+_r[2]/2+(sprite_get_xoffset(_sprite)-_w/2)*_s;
        var _cy = _r[1]+_r[3]/2-4*_z+(sprite_get_yoffset(_sprite)-_h/2)*_s;
        draw_sprite_ext(_sprite,0,_cx,_cy,_s,_s,0,c_white,1);
    }
    var _text = string(_amount);
    GUI.DrawText(_r[0]+_r[2]-5*_z, _r[1]+_r[3]-8*_z, _text, 6, c_white, 1, 1.08*_z);
    draw_set_color(_old); draw_set_alpha(_a);
    return _hot;
}

function @MOD@_ItemTip(_item, _amount, _mx, _my, _z) {
    var _fonts = variable_global_get("__FONTS"), _cn = @MOD@_Chinese();
    var _label = _item.label, _info = (_cn ? "数量  " : "Count  ") + string(_amount)
        + (_cn ? "    堆叠上限  " : "    Stack limit  ") + string(_item.stack);
    if (_cn) {
        var _ensure = method(undefined, asset_get_index("font_ttf_ensure"));
        _ensure(_label + _info, _fonts.normalString);
    }
    var _measure = method(undefined, asset_get_index("scribble"));
    var _scale = method(undefined, asset_get_index("draw_get_text_scale"));
    var _width = 0, _lines = [_label, _info], _scales = [1.31*_z, 1.1*_z];
    for (var _i=0; _i<2; _i++) {
        var _line = _measure("["+_fonts.normalString+"]"+_lines[_i]);
        _line.starting_format(_fonts.normalString, c_white);
        var _pixels = _line.get_width()*_scale(_scales[_i]);
        _scales[_i] *= min(1,(display_get_gui_width()-24*_z)/max(1,_pixels));
        _width = max(_width,_pixels);
    }
    var _r = @MOD@_UITipRect(_mx,_my,_width+22*_z,46*_z,display_get_gui_width(),display_get_gui_height(),12*_z);
    var _old = draw_get_color(), _alpha = draw_get_alpha();
    var _ink = @MOD@_ItemColor(_item.tier);
    @MOD@_UIFill(_r, _ink);
    @MOD@_UIFill([_r[0]+1,_r[1]+1,_r[2]-2,_r[3]-2],make_color_rgb(32,24,44));
    GUI.DrawText(_r[0]+10*_z,_r[1]+14*_z,_label,4,_ink,1,_scales[0]);
    GUI.DrawText(_r[0]+10*_z,_r[1]+32*_z,_info,4,c_white,1,_scales[1]);
    draw_set_color(_old); draw_set_alpha(_alpha);
}
