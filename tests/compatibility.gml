// Startup probe only. No world, player, or persistent changes.
function SLC_Require(_ok,_message) {
    show_debug_message((_ok ? "QOLPROBE_PASS " : "QOLPROBE_FAIL ") + _message);
}
function SLC_Layout(_kind,_names,_prior=undefined) {
    var _data=variable_global_get("__DB_"+_kind), _columns=variable_global_get("__STR_E_"+_kind+"_DATA");
    var _fields={}, _rows=[];
    if (!is_array(_data) || !is_struct(_columns)) { SLC_Require(false,"missing "+_kind); return; }
    for (var _i=0; _i<array_length(_names); _i++) {
        var _index=variable_struct_get(_columns,_names[_i]);
        if (!is_real(_index)) SLC_Require(false,"missing "+_kind+"."+_names[_i]);
        else variable_struct_set(_fields,_names[_i],_index);
    }
    show_debug_message("SIRAN_FIELDS " + _kind + " " + json_stringify(_fields));
    if (is_undefined(_prior) || !variable_struct_exists(_fields,"key")) return;
    // Look up the earlier slots even if a native row now occupies one of them.
    // Keep these observations separate from the keys tracked on future runs.
    var _ids=variable_struct_get(_prior,_kind) ?? [], _slots=[];
    for (var _i=0; _i<array_length(_ids); _i++) {
        var _id=_ids[_i], _row=_id<array_length(_data) ? _data[_id] : undefined;
        var _key=is_array(_row) && array_length(_row)>_fields.key ? _row[_fields.key] : undefined;
        array_push(_slots,[_id,_key]);
        if (array_length(_slots)==16) { show_debug_message("SIRAN_SLOTS "+_kind+" "+json_stringify(_slots)); _slots=[]; }
    }
    show_debug_message("SIRAN_SLOTS "+_kind+" "+json_stringify(_slots));
    for (var _i=1; _i<array_length(_data); _i++) {
        var _row=_data[_i];
        if (!is_array(_row) || array_length(_row)<=_fields.key || !is_string(_row[_fields.key])) continue;
        var _key=_row[_fields.key];
        if (_kind!="BUFF" && string_pos("@",_key)==0 && _key!="wood" && _key!="stool" && _key!="working_table"
            && _key!="copper_raw" && string_pos("storagepreview_",_key)!=1 && string_pos("storage_ground_",_key)!=1) continue;
        array_push(_rows,[_key,_i]);
        if (array_length(_rows)==16) { show_debug_message("SIRAN_ROWS "+_kind+" "+json_stringify(_rows)); _rows=[]; }
    }
    show_debug_message("SIRAN_ROWS "+_kind+" "+json_stringify(_rows));
}
OnModLoad(function() { global.SLCFrame = 0; });
OnModUpdate(function() {
    global.SLCFrame++;
    if (global.SLCFrame != 70) return;
    if (is_struct(Mod)) show_debug_message("SIRAN_MOD_API " + json_stringify(variable_struct_get_names(Mod)));
    var _refs = @STATIC_ASSETS@, _absent = [];
    for (var _i=0; _i<array_length(_refs); _i++) {
        if (asset_get_index(_refs[_i]) == -1) array_push(_absent, _refs[_i]);
    }
    show_debug_message("SIRAN_ABSENT " + json_stringify(_absent));
    var _prior=json_parse(@PRIOR_IDS@);
    SLC_Layout("ITEM",["id","key","name","icon","quantity_max","build_block","drop_text_color","ref_mob",
        "type","buff_list","description","damage_reduction","set_buff","set_requirements","set_description","buff_apply_on_inventory"],_prior);
    var _bf=variable_global_get("__STR_E_BUFF_DATA");
    if (is_struct(_bf)) {
        SLC_Layout("BUFF",variable_struct_get_names(_bf),_prior);
        var _dbuffs=variable_global_get("__DB_BUFF"), _events={}, _watched=json_parse(@EQUIPMENT_EVENTS@);
        for (var _i=1;_i<array_length(_dbuffs);_i++) {
            var _buff=_dbuffs[_i];
            if (!is_array(_buff)) continue;
            var _event=variable_struct_get(_watched,_buff[_bf.key]);
            if (is_string(_event)) variable_struct_set(_events,_event,_buff[_bf.event]);
        }
        show_debug_message("SIRAN_FIELDS BUFF_EVENT "+json_stringify(_events));
    }
    SLC_Layout("RECIPE",["id","key","product","craft_table","recipe","product_quantity","unlockable","folder","locked","affected_by_global_multiplier"],_prior);
    SLC_Layout("INTERACTABLE",["id","key","sprite","item","object","crafting_table","loot"],_prior);
    SLC_Layout("CRAFT_TABLE",["item_list"]);
    SLC_Layout("MOB",["name"]);
    // Instance properties are outside the static item table on Steam public 27515571.
    var _quantity=E_ITEM_DATA.quantity;
    SLC_Require(is_real(_quantity) && _quantity>=0,"stack quantity property");
    if (is_real(_quantity)) show_debug_message("SIRAN_FIELDS ITEM_INSTANCE "+json_stringify({quantity:_quantity}));
    var _functions = ["container_count_item", "container_item_add", "container_item_delete_up_to_quantity",
        "net_is_connected", "calculate_max_hp", "entity_hp_recover", "create_text_input", "font_ttf_ensure", "scribble", "draw_get_text_scale",
        "player_save", "world_save", "change_language"];
    for (var _i=0; _i<array_length(_functions); _i++) {
        var _name = _functions[_i];
        SLC_Require(asset_get_index(_name) != -1, "script " + _name);
    }
    var _assets = ["sprGUI9SliceShop", "objGUITextInput", "objGUIMenuController", "objGUICodexController",
        "objGUIShopController", "objGUICraftingController"];
    for (var _i=0; _i<array_length(_assets); _i++) {
        var _name = _assets[_i];
        SLC_Require(asset_get_index(_name) != -1, "asset " + _name);
    }
    var _fields = variable_global_get("__STR_E_ITEM_DATA"), _db = variable_global_get("__DB_ITEM");
    SLC_Require(is_struct(_fields) && is_array(_db), "native item schema and rows");
    if (is_struct(_fields) && is_array(_db)) {
        var _schema = ["id","key","name","icon","quantity_max","drop_text_color"];
        var _positions = [0,1,2,5,6];
        for (var _i=0; _i<array_length(_schema); _i++) {
            var _field = variable_struct_get(_fields,_schema[_i]);
            SLC_Require(is_numeric(_field) && (_i>=5 || _field==_positions[_i]),"item field "+_schema[_i]);
        }
        var _wood = array_length(_db)>2 ? _db[2] : undefined;
        SLC_Require(is_array(_wood) && _wood[1]=="wood" && _wood[6]>1 && sprite_exists(_wood[5]),"known material and sprite");
    }
    var _langs = variable_global_get("__ALL_LANGS__");
    var _objects = variable_global_get("__DB_INTERACTABLE");
    if (is_array(_objects)) {
        var _found = false;
        for (var _i=1; _i<array_length(_objects); _i++) {
            if (is_array(_objects[_i]) && _objects[_i][1]=="working_table" && _objects[_i][10]==asset_get_index("objInteractableCraftingTable")) _found=true;
        }
        SLC_Require(_found,"workbench template and interaction object");
    }
    SLC_Require(is_array(_langs) && json_stringify(_langs)==json_stringify(@LANGUAGES@), "language slots");
    if (variable_global_exists("__JEI_API")) SLC_Require(variable_global_get("__JEI_API").version==1, "JEI API v1");
    if (variable_global_exists("__SIRAN_MOD_SETTINGS")) SLC_Require(variable_global_get("__SIRAN_MOD_SETTINGS").version==1, "QoL settings API v1");
    show_debug_message("QOLPROBE_DONE"); game_end();
});
