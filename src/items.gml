// Row numbers are local to a table and may change when ModList filters it.
function @MOD@_Row(_table, _key) {
    if (!is_string(_key) || (_table!="ITEM" && _table!="BUFF" && _table!="RECIPE" && _table!="INTERACTABLE")) return undefined;
    if (string_pos(":",_key)>0) {
        _key = string_pos("tinkerlands:",_key)==1
            ? string_delete(_key,1,string_length("tinkerlands:"))
            : string_replace(_key,":","@");
    }
    var _db = variable_global_get("__DB_"+_table), _hub = @MOD@_Hub();
    if (!variable_struct_exists(_hub,"rowIndex")) _hub.rowIndex = {};
    var _index = variable_struct_get(_hub.rowIndex,_table);
    if (is_undefined(_index)) {
        _index = {};
        variable_struct_set(_hub.rowIndex,_table,_index);
    }
    var _i = variable_struct_get(_index,_key);
    if (!is_undefined(_i) && _i<array_length(_db) && is_array(_db[_i]) && _db[_i][1]==_key) return _i;
    for (var _j=1; _j<array_length(_db); _j++) {
        var _candidate = _db[_j];
        if (!is_array(_candidate) || _candidate[1]!=_key) continue;
        variable_struct_set(_index,_key,_j);
        return _j;
    }
    return undefined;
}

function @MOD@_Item(_key) {
    var _db = variable_global_get("__DB_ITEM");
    var _i = is_string(_key) ? @MOD@_Row("ITEM",_key) : _key;
    if (!is_real(_i) || _i <= 0 || _i != floor(_i) || _i >= array_length(_db)) return undefined;
    var _row = _db[_i];
    if (!is_array(_row)) return undefined;
    var _fields = variable_global_get("__STR_E_ITEM_DATA");
    var _label = _row[2];
    if (string_pos("{$refMob}", _label) > 0) {
        var _mob = variable_global_get("__DB_MOB")[_row[_fields.ref_mob]];
        _label = string_replace_all(_label, "{$refMob}", _mob[variable_global_get("__STR_E_MOB_DATA").name]);
    }
    return {id:_row[0], key:_row[1], label:_label, icon:_row[5], stack:_row[_fields.quantity_max],
        tier:_row[_fields.drop_text_color]};
}

function @MOD@_BagCount(_key) {
    var _item = @MOD@_Item(_key);
    if (is_undefined(_item) || !@MOD@_SessionReady()) return undefined;
    var _count = method(undefined, asset_get_index("container_count_item"));
    return _count(variable_global_get("__INVENTORY"), _item.id);
}

// Signed quantities. Insert at most one stack per native call and stop on partial acceptance.
function @MOD@_BagChange(_key, _delta, _client = "@MOD@") {
    if (!@MOD@_SessionReady()) return {status:"unavailable", moved:0};
    var _item = @MOD@_Item(_key);
    if (is_undefined(_item)) return {status:"unknown", moved:0};
    if (!is_real(_delta) || _delta == 0 || _delta != floor(_delta)) return {status:"invalid", moved:0};
    if (_item.stack <= 1 || _item.key == "recipe_blueprint" || !is_real(_item.id)) return {status:"unsupported", moved:0};
    var _bag = variable_global_get("__INVENTORY"), _id = _item.id;
    var _count = method(undefined, asset_get_index("container_count_item"));
    var _before = _count(_bag, _id);
    if (_before + _delta < 0) return {status:"insufficient", moved:0};
    if (_before > 0) {
        var _contents = json_parse(Container.Export(_bag)).items;
        for (var _i = 0; _i < array_length(_contents); _i++) {
            var _entry = _contents[_i];
            if (_entry[0] == _id && (_entry[4] != 0 || !is_undefined(_entry[5]) || _entry[6]))
                return {status:"protected", moved:0};
        }
    }
    if (_delta > 0) {
        var _add = method(undefined, asset_get_index("container_item_add"));
        var _left = _delta, _last = _before;
        while (_left > 0) {
            var _batch = min(_left, _item.stack);
            _add(_id, _bag, _batch);
            _left -= _batch;
            if (_left <= 0) break;
            var _total = _count(_bag, _id);
            if (_total - _last != _batch) break;
            _last = _total;
        }
    } else {
        var _remove = method(undefined, asset_get_index("container_item_delete_up_to_quantity"));
        _remove(_bag, _id, -_delta);
    }
    var _changed = _count(_bag, _id) - _before;
    var _result = {status:_changed == _delta ? "ok" : (_changed == 0 && _delta > 0 ? "full" : "partial"),
        moved:_changed, before:_before, after:_before+_changed};
    if (_changed != 0) @MOD@_Emit("bag.change", {client:_client, key:_item.key, moved:_changed, after:_result.after});
    return _result;
}
