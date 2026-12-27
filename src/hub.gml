// A single registry is shared by v1 participants, independent of ZIP load order.
function @MOD@_Hub() {
    if (!variable_global_exists("__SiRanLib_v1")) {
        variable_global_set("__SiRanLib_v1", {keys:{}, owner:"", listeners:{}, bridge:"", notices:[]});
    }
    return variable_global_get("__SiRanLib_v1");
}
