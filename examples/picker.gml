// Example consumer. Create once, call Garden_Update in Step and Garden_Draw in Draw GUI End.
function Garden_Create() {
    var _z = min(display_get_gui_width()/800, display_get_gui_height()/450);
    return {x: round(display_get_gui_width()/2-142*_z), y: round(display_get_gui_height()/2-119*_z),
        z: _z, w: 284*_z, h: 238*_z, open: true, pointer: Garden_UIPointer(), list: Garden_UIList("colors", 5, 9*_z),
        selected: 0, font: undefined, frameSprite: asset_get_index("sprGUI9SliceShop"),
        names: [["Amber", "琥珀"], ["Coral", "珊瑚"], ["Rose", "玫瑰"], ["Lilac", "丁香"],
            ["Iris", "鸢尾"], ["Sky", "天空"], ["Lake", "湖蓝"], ["Mint", "薄荷"], ["Pine", "松绿"]],
        colors: [make_color_rgb(253,198,98), make_color_rgb(250,133,90), make_color_rgb(236,100,139),
            make_color_rgb(201,148,239), make_color_rgb(142,131,242), make_color_rgb(100,190,248),
            make_color_rgb(73,169,199), make_color_rgb(110,216,189), make_color_rgb(88,164,120)]};
}

function Garden_Bounds(_p) { return [_p.x, _p.y, _p.w, _p.h]; }

function Garden_Update(_p) {
    if (!_p.open) return;
    _p.open = Garden_UIMouse(_p.pointer, Garden_Bounds(_p));
    if (_p.open) Garden_Handle(_p);
}

function Garden_Handle(_p) {
    var _u = _p.pointer, _z = _p.z;
    Garden_UIDragWindow(_u, _p, [_p.x, _p.y, _p.w, 36*_z], display_get_gui_width(), display_get_gui_height());
    _p.view = [_p.x+16*_z, _p.y+40*_z, 252*_z, 140*_z];
    _p.done = [_p.x+179*_z, _p.y+194*_z, 89*_z, 28*_z];
    var _choice = Garden_UIScroll(_u, _p.list, _p.view, array_length(_p.colors));
    if (_choice >= 0) _p.selected = _choice;
    if (Garden_UIClick(_u, _p.done)) _u.closing = true;
}

function Garden_Draw(_p) {
    if (!_p.open) return;
    var _u = _p.pointer, _z = _p.z, _v = _p.view, _list = _p.list, _cn = Garden_Chinese();
    var _fonts = variable_global_get("__FONTS");
    if (_cn && _p.font != _fonts.normal) {
        var _ensure = method(undefined, asset_get_index("font_ttf_ensure"));
        _ensure("标记颜色当前完成拖动窗口琥珀珊瑚玫瑰丁香鸢尾天空湖蓝薄荷松绿", _fonts.normalString);
        _p.font = _fonts.normal;
    }
    var _old = draw_get_color(), _alpha = draw_get_alpha();
    draw_set_color(c_white); draw_set_alpha(1);
    GUI.DrawContainer(_p.x, _p.y, _p.w, _p.h, _p.frameSprite, _z, false);
    var _gold = make_color_rgb(251,209,137), _muted = make_color_rgb(199,183,213);
    GUI.DrawText(_v[0], _p.y+22*_z, _cn ? "标记颜色" : "Marker color", 4, _gold, 1, 1.55*_z);
    var _end = min(_list.first+_list.visible, array_length(_p.colors));
    var _range = string(_list.first+1)+" - "+string(_end)+" / "+string(array_length(_p.colors));
    GUI.DrawText(_v[0]+_v[2], _p.y+22*_z, _range, 6, _muted, 1, 1.07*_z);
    Garden_UIFill(_v, make_color_rgb(46,36,62));
    for (var _i = 0; _i < min(_list.visible, array_length(_p.colors)-_list.first); _i++) {
        var _index = _list.first + _i, _top = _v[1]+_i*28*_z;
        if (_p.selected == _index || _list.hovered == _index) Garden_UIFill([_v[0],_top,239*_z,28*_z],
            _p.selected == _index ? make_color_rgb(100,78,105) : make_color_rgb(74,59,93));
        Garden_UIFill([_v[0]+10*_z,_top+8*_z,12*_z,12*_z], _p.colors[_index]);
        GUI.DrawText(_v[0]+33*_z, _top+14*_z, _p.names[_index][_cn ? 1 : 0], 4, c_white, 1, 1.24*_z);
        if (_p.selected == _index) Garden_UIFill([_v[0],_top,3*_z,28*_z], _gold);
    }
    Garden_UIDrawScroll(_list);
    Garden_UIFill([_v[0], _p.y+202*_z, 12*_z, 12*_z], _p.colors[_p.selected]);
    GUI.DrawText(_v[0]+20*_z, _p.y+208*_z, (_cn ? "当前  " : "Current  ")+_p.names[_p.selected][_cn ? 1 : 0], 4, c_white, 1, 1.25*_z);
    Garden_UIButton(_u, _p.done, _cn ? "完成" : "Done", 1.25*_z);
    if (_u.drag == "" && Garden_Hit(_u.mx, _u.my, [_p.x, _p.y, _p.w, 36*_z])) {
        var _anchor = _p.y >= 30*_z ? _p.y-36*_z : _p.y+36*_z;
        var _t = Garden_UITipRect(_u.mx, _anchor, 108*_z, 24*_z, display_get_gui_width(), display_get_gui_height(), 6*_z);
        Garden_UIFill(_t, _muted);
        Garden_UIFill([_t[0]+1, _t[1]+1, _t[2]-2, _t[3]-2], make_color_rgb(35,27,46));
        GUI.DrawText(_t[0]+_t[2]/2, _t[1]+_t[3]/2, _cn ? "拖动窗口" : "Drag to move", 5, c_white, 1, 1.12*_z);
    }
    draw_set_color(_old); draw_set_alpha(_alpha);
}
