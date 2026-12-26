// SiRanLib. One pointer state per panel. All rectangles use [x, y, width, height].
function @MOD@_UIPointer() {
    return {mx: 0, my: 0, left: false, right: false, press: false, wheel: 0,
        drag: "", closing: false, dx: 0, dy: 0};
}

// Call before handling controls. False means the caller can hide the panel now.
function @MOD@_UIBegin(_u, _bounds, _x, _y, _press, _active, _rightPress, _rightActive, _wheel) {
    _u.mx = _x; _u.my = _y;
    var _inside = @MOD@_Hit(_x, _y, _bounds);
    _u.left = _active && (_press ? _inside : _u.left);
    _u.right = _rightActive && (_rightPress ? _inside : _u.right);
    if (!_u.left || _press) _u.drag = "";
    if (_u.left) @MOD@_ClearActions(["__K_USE_ITEM", "__K_USE_ITEM_PRESSED", "__K_USE_ITEM_RELEASED",
        "__K_MENU_LEFT_CLICK", "__K_MENU_LEFT_CLICK_PRESSED", "__K_MENU_LEFT_CLICK_RELEASED",
        "__K_INVENTORY_PICKUP_ITEM_PRESSED", "__K_INVENTORY_PICKUP_ITEM_RELEASED"]);
    if (_u.right) @MOD@_ClearActions(["__K_USE_ITEM_ALT", "__K_USE_ITEM_ALT_PRESSED", "__K_USE_ITEM_ALT_RELEASED",
        "__K_MENU_RIGHT_CLICK", "__K_MENU_RIGHT_CLICK_PRESSED", "__K_MENU_RIGHT_CLICK_RELEASED", "__K_INVENTORY_DROP_ITEM_PRESSED"]);
    if (_inside && _wheel != 0) @MOD@_ClearActions(["__K_SELECT_ITEM_LEFT_PRESSED", "__K_SELECT_ITEM_RIGHT_PRESSED"]);
    _u.press = !_u.closing && _u.left && _press;
    _u.wheel = (!_u.closing && _inside && _u.drag == "") ? _wheel : 0;
    if (_u.closing && !_u.left && !_u.right) { _u.closing = false; return false; }
    return true;
}

function @MOD@_UIMouse(_u, _bounds) {
    var _l = mouse_check_button_pressed(mb_left), _r = mouse_check_button_pressed(mb_right);
    return @MOD@_UIBegin(_u, _bounds, device_mouse_x_to_gui(0), device_mouse_y_to_gui(0),
        _l, _l || mouse_check_button(mb_left) || mouse_check_button_released(mb_left),
        _r, _r || mouse_check_button(mb_right) || mouse_check_button_released(mb_right),
        mouse_wheel_down() - mouse_wheel_up());
}

// Visit topmost controls first. A disabled control still consumes the press.
function @MOD@_UIClick(_u, _rect, _enabled = true) {
    if (!_u.press || !@MOD@_Hit(_u.mx, _u.my, _rect)) return false;
    _u.press = false;
    return _enabled;
}

function @MOD@_UIDragWindow(_u, _panel, _title, _width, _height) {
    if (@MOD@_UIClick(_u, _title)) {
        _u.drag = "window"; _u.dx = _u.mx - _panel.x; _u.dy = _u.my - _panel.y;
    }
    if (_u.drag == "window") { _panel.x = _u.mx - _u.dx; _panel.y = _u.my - _u.dy; }
    _panel.x = clamp(_panel.x, 0, max(0, _width - _panel.w));
    _panel.y = clamp(_panel.y, 0, max(0, _height - _panel.h));
}

function @MOD@_UITipRect(_x, _y, _w, _h, _width, _height, _gap) {
    var _tx = _x + _gap, _ty = _y + _gap;
    if (_tx + _w > _width) _tx = _x - _gap - _w;
    if (_ty + _h > _height) _ty = _y - _gap - _h;
    _w = min(_w, _width); _h = min(_h, _height);
    return [clamp(_tx, 0, _width - _w), clamp(_ty, 0, _height - _h), _w, _h];
}

function @MOD@_UIFill(_rect, _colour) {
    var _old = draw_get_color(), _alpha = draw_get_alpha();
    draw_set_alpha(1); draw_set_color(_colour);
    draw_rectangle(_rect[0], _rect[1], _rect[0] + _rect[2], _rect[1] + _rect[3], false);
    draw_set_color(_old); draw_set_alpha(_alpha);
}

function @MOD@_UIButton(_u, _rect, _label, _scale, _enabled = true) {
    var _hot = _enabled && _u.drag == "" && @MOD@_Hit(_u.mx, _u.my, _rect);
    var _gold = make_color_rgb(245, 207, 138), _edge = _hot ? _gold : make_color_rgb(128, 105, 146);
    @MOD@_UIFill(_rect, _edge);
    @MOD@_UIFill([_rect[0]+1, _rect[1]+1, _rect[2]-2, _rect[3]-2],
        _hot ? make_color_rgb(99, 76, 111) : make_color_rgb(58, 46, 78));
    var _ink = _enabled ? (_hot ? _gold : c_white) : make_color_rgb(150, 136, 162);
    GUI.DrawText(_rect[0]+_rect[2]/2, _rect[1]+_rect[3]/2, _label, 5, _ink, 1, _scale);
}
