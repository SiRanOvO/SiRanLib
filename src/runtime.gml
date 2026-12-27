// This service is separate from the embedded __SiRanLib_v1 UI/event registry.
function @MOD@_Hub() {
    return variable_global_get("__SiRanLib_API");
}

OnModLoad(function() {
    variable_global_set("__SiRanLib_API", {
        version:"@VERSION@", parts:@PARTS@, tick:0, listeners:{}, contracts:{}, effects:[],
        islandLoad:undefined, buildingNotice:undefined,
        countItem:method(undefined,asset_get_index("container_count_item")),
        @EXPORTS@
    });
    show_debug_message("SiRanLib @VERSION@ loaded");
});
OnModUpdate(function() {
    var _service = @MOD@_Hub();
    _service.tick++;
    if (is_struct(_service.islandLoad) && !_service.islandLoad.applied) @MOD@_LoadBuildings(_service);
    if (array_length(_service.effects)>0) @MOD@_UpdateEffects(_service);
});
