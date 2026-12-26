// The view includes the track. Counts are in rows, so a partial last row is reachable.
function @MOD@_UIList(_id, _visible, _barWidth) {
    return {id: _id, visible: _visible, bar: _barWidth, first: 0, hovered: -1,
        track: undefined, thumb: undefined, hot: false};
}

function @MOD@_UIScroll(_u, _list, _view, _count) {
    var _limit = max(0, _count - _list.visible), _h = _view[3], _bar = _list.bar;
    var _over = @MOD@_Hit(_u.mx, _u.my, _view), _id = "scroll:" + _list.id;
    _list.hovered = -1;
    if (_limit == 0) {
        _list.first = 0; _list.thumb = undefined; _list.track = undefined; _list.hot = false;
        if (_u.drag == _id) _u.drag = "";
    } else {
        if (_over) { _list.first += _u.wheel; _u.wheel = 0; }
        _list.first = clamp(_list.first, 0, _limit);
        var _x = _view[0] + _view[2] - _bar, _y = _view[1];
        var _height = max(min(_bar * 2, _h / 2), _h * _list.visible / _count);
        var _travel = _h - _height;
        var _top = _y + _travel * _list.first / _limit;
        _list.track = [_x, _y, _bar, _h];
        if (@MOD@_UIClick(_u, _list.track)) {
            _u.drag = _id;
            _u.dy = _u.my >= _top && _u.my < _top + _height ? _u.my - _top : _height / 2;
        }
        if (_u.drag == _id) {
            _list.first = round(clamp((_u.my - _y - _u.dy) / _travel, 0, 1) * _limit);
            _top = _y + _travel * _list.first / _limit;
        }
        _list.thumb = [_x, _top, _bar, _height];
        _list.hot = _u.drag == _id || (_u.drag == "" && @MOD@_Hit(_u.mx, _u.my, _list.track));
        if (_u.mx >= _x) return -1;
    }
    if (!_over || _u.drag != "") return -1;
    var _row = _list.first + floor((_u.my - _view[1]) * _list.visible / _h);
    if (_row >= _count) return -1;
    _list.hovered = _row;
    return @MOD@_UIClick(_u, _view) ? _row : -1;
}

function @MOD@_UIDrawScroll(_list) {
    if (is_undefined(_list.thumb)) return;
    @MOD@_UIFill(_list.track, make_color_rgb(42, 32, 54));
    @MOD@_UIFill(_list.thumb, _list.hot ? make_color_rgb(245, 207, 138) : make_color_rgb(156, 132, 174));
}
