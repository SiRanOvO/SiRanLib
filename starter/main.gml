// The example stores a personal checklist in its own INI, outside game saves.
function @MOD@_Options() {
    return [@MOD@_Option("bag", "Make room in backpack", "整理背包"),
        @MOD@_Option("supplies", "Pack supplies", "备好补给"),
        @MOD@_Option("tools", "Check tools", "检查工具"),
        @MOD@_Option("route", "Plan route", "规划路线"),
        @MOD@_Option("map", "Mark destination", "标记目的地"),
        @MOD@_Option("light", "Pack a light", "带上照明工具"),
        @MOD@_Option("return", "Plan the return trip", "确认返程路线"),
        @MOD@_Option("storage", "Store valuables", "存放贵重物品")];
}

OnModLoad(function() {
    var _panel = @MOD@_CreatePanel(["Trip checklist", "出发前清单"], ["Search checklist", "搜索事项"], @MOD@_Options(), vk_f7);
    variable_global_set("__@MOD@_Panel", _panel);
});
OnModUpdate(function() {
    var _p = variable_global_get("__@MOD@_Panel");
    var _pressed = _p.shortcut != 0 && keyboard_check_pressed(_p.shortcut);
    if (!_p.open && !_pressed) return;
    var _t = @MOD@_BeginSample();
    @MOD@_Step(_p, _pressed);
    @MOD@_EndSample("panel.update", _t);
});
OnModDrawGUIEnd(function() {
    var _p = variable_global_get("__@MOD@_Panel");
    if (!_p.open) return;
    var _t = @MOD@_BeginSample();
    @MOD@_Draw(_p);
    @MOD@_EndSample("panel.draw", _t);
});
