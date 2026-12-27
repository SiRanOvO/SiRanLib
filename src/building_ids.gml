// A distinct descriptor is serialized with each island. World flags would
// instead share a table between islands saved under different loadouts.
function @MOD@_BuildingLayout() {
    var _rows = variable_global_get("__DB_INTERACTABLE");
    var _first = variable_global_get("__DB_INTERACTABLE_ORIGINAL_COUNT") + 1;
    var _keys = [];
    for (var _i = _first; _i < array_length(_rows); _i++) {
        var _row = _rows[_i];
        array_push(_keys, is_array(_row) ? _row[E_INTERACTABLE_DATA.key] : undefined);
    }
    return {island:WORLD.name, first:_first, keys:_keys};
}

function @MOD@_BuildingIndex(_layout) {
    if (!is_struct(_layout)) return undefined;
    var _first = variable_struct_get(_layout,"first"), _keys = variable_struct_get(_layout,"keys");
    if (!is_real(_first) || _first < 1 || floor(_first) != _first || !is_array(_keys)
        || _first + array_length(_keys) > 32768) return undefined;
    var _index = {};
    for (var _i = 0; _i < array_length(_keys); _i++) {
        var _key = _keys[_i];
        if (!is_string(_key) || _key == "" || variable_struct_exists(_index,_key)) return undefined;
        variable_struct_set(_index,_key,_first + _i);
    }
    return _index;
}

function @MOD@_BuildingPlan(_old, _now) {
    var _index = @MOD@_BuildingIndex(_now);
    if (is_undefined(_index) || is_undefined(@MOD@_BuildingIndex(_old))) return {error:"invalid building table"};
    var _targets = [], _changed = false;
    for (var _i = 0; _i < array_length(_old.keys); _i++) {
        var _target = variable_struct_get(_index, _old.keys[_i]);
        array_push(_targets,_target);
        if (_target != _old.first + _i) _changed = true;
    }
    return {error:"", first:_old.first, keys:_old.keys, targets:_targets, changed:_changed};
}

// Read once, then apply the complete plan. No cell is read through an
// already translated ID, including cycles and swaps. -1 is a reserved cell.
function @MOD@_BuildingEdits(_plan, _buffers, _regions, _initial) {
    var _edits = [], _first = _plan.first, _targets = _plan.targets;
    var _end = _first + array_length(_targets);
    for (var _r = 0; _r < array_length(_regions); _r++) {
        var _ids = _buffers[_r], _area = _regions[_r];
        // A ship retained during travel already has live IDs.
        if (_ids == _initial[_r]) continue;
        var _bytes = 2 * _area.width * _area.height;
        if (!buffer_exists(_ids) || _bytes > buffer_get_size(_ids)) return {error:"invalid region buffer"};
        for (var _pos = 0; _pos < _bytes; _pos += 2) {
            var _id = buffer_peek(_ids,_pos,buffer_s16);
            if (_id < _first) continue;
            if (_id >= _end) return {error:"unknown saved row " + string(_id)};
            var _to = _targets[_id - _first];
            if (is_undefined(_to)) return {error:"missing", key:_plan.keys[_id - _first]};
            if (_to != _id) array_push(_edits,[_ids,_pos,_to]);
        }
    }
    return {error:"", edits:_edits};
}

function @MOD@_BuildingConflict(_service, _reason, _key = "") {
    _service.islandLoad = undefined;
    _service.buildingNotice = {key:_key, expires:0, font:undefined};
    show_debug_message("SIRAN_BUILDINGS blocked " + _reason + " " + _key);
    method(undefined,asset_get_index("world_load_cancel"))();
    room_goto(asset_get_index("roomMenuMain"));
}

function @MOD@_LoadBuildings(_service) {
    var _load = _service.islandLoad, _world = variable_global_get("__WORLD_INFORMATION_STRUCT");
    var _saved = variable_struct_get(_world,"siranlib@buildings_v1");
    if (is_undefined(_saved)) return;
    var _buffers = variable_global_get("WORLD_BUFFER_INTERACTABLE_ID");
    var _count = array_length(_world.regions);
    if (!_count || array_length(_buffers) != _count || array_length(_load.initial) != _count) return;
    // During travel TKL retains the active ship, but reloads land and caves.
    // Cold starts also read the ship from disk.
    for (var _i = 0; _i < _count; _i++) {
        if (_load.travel && _world.regions[_i].name == "Ship") continue;
        if (_buffers[_i] == _load.initial[_i]) return;
    }
    var _row = is_struct(_saved) ? @MOD@_DecodeRecord(variable_struct_get(_saved,"current")) : undefined;
    if (is_undefined(_row) || _row.version != 1 || variable_struct_get(_row.data,"island") != _world.name) {
        @MOD@_BuildingConflict(_service,"unreadable building table");
        return;
    }
    var _now = @MOD@_BuildingLayout(), _plan = @MOD@_BuildingPlan(_row.data, _now);
    if (_plan.error != "") { @MOD@_BuildingConflict(_service,_plan.error); return; }
    if (_plan.changed) {
        var _start = get_timer();
        var _result = @MOD@_BuildingEdits(_plan,_buffers,_world.regions,_load.initial);
        if (_result.error != "") {
            @MOD@_BuildingConflict(_service,_result.error,variable_struct_get(_result,"key") ?? "");
            return;
        }
        for (var _i = 0; _i < array_length(_result.edits); _i++) {
            var _edit = _result.edits[_i];
            buffer_poke(_edit[0],_edit[1],buffer_u16,_edit[2]);
        }
        show_debug_message("SIRAN_BUILDINGS mapped " + string(array_length(_result.edits)) + " cells in "
            + string(get_timer() - _start) + " us");
    }
    _load.applied = true;
    _load.layout = _now;
}

OnWorldGenerationStart(function() {
    var _service = @MOD@_Hub();
    _service.islandLoad = undefined;
    _service.buildingNotice = undefined;
    if (method(undefined,asset_get_index("net_is_connected"))()) return;
    var _buffers = variable_global_get("WORLD_BUFFER_INTERACTABLE_ID");
    _service.islandLoad = {initial:array_concat([],_buffers), applied:false, fresh:false, travel:instance_exists(MY_PLAYER)};
});

// A newly generated island can inherit the previous world's custom fields.
// Its cells already use the live table and have no saved buffers to translate.
OnIslandFirstArrive(function() {
    var _load = @MOD@_Hub().islandLoad;
    if (is_struct(_load)) _load.fresh = true;
});

OnWorldGenerationEnd(function() {
    var _service = @MOD@_Hub(), _load = _service.islandLoad;
    if (is_undefined(_load)) return;
    _service.islandLoad = undefined;
    var _world = variable_global_get("__WORLD_INFORMATION_STRUCT"), _key = "siranlib@buildings_v1";
    var _saved = variable_struct_get(_world,_key);
    if (!is_undefined(_saved) && !_load.applied && !_load.fresh) {
        @MOD@_BuildingConflict(_service,"missed load window");
        return;
    }
    var _now = _load.applied ? _load.layout : @MOD@_BuildingLayout();
    if (is_undefined(_saved) && array_length(_now.keys) == 0) return;
    if (is_undefined(@MOD@_BuildingIndex(_now))) {
        show_debug_message("SIRAN_BUILDINGS ambiguous definitions");
        return;
    }
    // Use only the record belonging to this exact grid, never an older backup.
    @MOD@_CommitRecord({store:_world,field:_key,pair:undefined},1,_now);
    show_debug_message("SIRAN_BUILDINGS recorded " + string(array_length(_now.keys)) + " keys");
});

OnModDrawGUIEnd(function() {
    var _service = @MOD@_Hub(), _notice = _service.buildingNotice;
    if (is_undefined(_notice) || !instance_exists(objMenuMain) || instance_exists(objTransition)) return;
    if (_notice.expires == 0) _notice.expires = get_timer() + 10000000;
    if (get_timer() >= _notice.expires) { _service.buildingNotice = undefined; return; }
    var _cn = @MOD@_Chinese();
    var _title = _cn ? "建筑编号无法核对，已停止读档" : "Building ID check failed. Load cancelled.";
    var _body = _cn ? "请恢复上次保存时的模组组合" : "Restore the mods used for the last save.";
    if (_notice.key != "") {
        _title = (_cn ? "缺少建筑  " : "Missing building  ") + _notice.key;
        _body = _cn ? "已停止读档，请恢复对应模组后重试" : "Load cancelled. Restore the mod and try again.";
    }
    var _fonts = variable_global_get("__FONTS");
    if (_cn && _notice.font != _fonts.normal) {
        method(undefined,asset_get_index("font_ttf_ensure"))(_title+_body,_fonts.normalString);
        _notice.font = _fonts.normal;
    }
    var _font = draw_get_font(), _alpha = draw_get_alpha(), _colour = draw_get_color();
    var _h = draw_get_halign(), _v = draw_get_valign();
    draw_set_font(_fonts.normal);
    draw_set_halign(fa_center);
    draw_set_valign(fa_middle);
    var _gw = display_get_gui_width(), _gh = display_get_gui_height();
    var _z = min(_gw/960,_gh/540), _y = round(_gh*0.056);
    var _size = min(0.48*_z, (_gw*0.51)/max(1,string_width(_title)));
    var _small = min(0.4*_z, (_gw*0.51)/max(1,string_width(_body)));
    var _w = max(string_width(_title)*_size,string_width(_body)*_small) + 32*_z;
    var _x = _gw - 16*_z - _w/2;
    draw_set_alpha(0.94);
    draw_set_color(make_color_rgb(34,30,52));
    draw_roundrect_ext(_x-_w/2,_y-15*_z,_x+_w/2,_y+38*_z,6*_z,6*_z,false);
    draw_set_alpha(1);
    draw_set_color(make_color_rgb(255,218,150));
    draw_text_transformed(_x,_y,_title,_size,_size,0);
    draw_set_color(c_white);
    draw_text_transformed(_x,_y+23*_z,_body,_small,_small,0);
    draw_set_halign(_h);
    draw_set_valign(_v);
    draw_set_font(_font);
    draw_set_color(_colour);
    draw_set_alpha(_alpha);
});
