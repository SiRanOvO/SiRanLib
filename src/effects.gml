// Transient counters only. One record per active (client, name, target) and no save writes.
function @MOD@_EffectIndex(_states,_client,_name,_target) {
    for (var _i=0; _i<array_length(_states); _i++) {
        var _s=_states[_i];
        if (_s.client==_client && _s.name==_name && _s.target==_target) return _i;
    }
    return -1;
}

function @MOD@_Worn(_key,_hub) {
    if (is_undefined(_key)) return true;
    var _count=_hub.countItem;
    return _count(MY_PLAYER.equipmentContainer,_key)>0;
}

function @MOD@_EffectActive(_s,_hub) {
    return _s.player==MY_PLAYER && _s.region==MY_PLAYER.netRegion && _s.island==WORLD.name
        && (is_undefined(_s.target) || instance_exists(_s.target))
        && @MOD@_ClientActive(_s.client,_hub);
}

function @MOD@_UpdateEffects(_hub) {
    if (!@MOD@_SessionReady()) { _hub.effects=[]; return; }
    var _dt=variable_global_get("__PAUSE_ENTITIES") || MY_PLAYER.in_cutscene ? 0 : variable_global_get("__DT");
    var _last=undefined, _worn=true;
    for (var _i=array_length(_hub.effects)-1; _i>=0; _i--) {
        var _s=_hub.effects[_i];
        // Consecutive targets of the same ring share the equipment lookup for this update.
        if (_s.worn!=_last) {
            _last=_s.worn;
            _worn=@MOD@_Worn(_last,_hub);
        }
        _s.left-=_dt;
        if (!_worn || _s.left<=0 || !@MOD@_EffectActive(_s,_hub)) array_delete(_hub.effects,_i,1);
    }
}

function @MOD@_EffectState(_name,_target,_client) {
    if (!@MOD@_SessionReady()) return {status:"unavailable"};
    var _hub=@MOD@_Hub(), _index=@MOD@_EffectIndex(_hub.effects,_client,_name,_target);
    if (_index<0 || !@MOD@_EffectActive(_hub.effects[_index],_hub) || !@MOD@_Worn(_hub.effects[_index].worn,_hub))
        return {status:"idle",stacks:0,remaining:0};
    var _s=_hub.effects[_index];
    return {status:_s.stacks==0 ? "cooldown" : "stacking",stacks:_s.stacks,remaining:_s.left/60};
}

function @MOD@_ClearEffect(_name,_target,_client) {
    var _hub=@MOD@_Hub(), _index=@MOD@_EffectIndex(_hub.effects,_client,_name,_target);
    if (_index<0) return false;
    array_delete(_hub.effects,_index,1);
    return true;
}

// A single hit with a cooldown is also a timer. Commit the cooldown before invoking any client code.
function @MOD@_AdvanceEffect(_name,_target,_hits,_window,_cooldown,_worn,_client) {
    if (!@MOD@_SessionReady() || variable_global_get("__PAUSE_ENTITIES") || MY_PLAYER.in_cutscene) return {status:"unavailable"};
    if (!is_string(_name) || _name=="" || !is_real(_hits) || _hits<1 || _hits!=floor(_hits)
        || !is_real(_window) || _window<0 || (_hits>1 && _window<=0) || !is_real(_cooldown) || _cooldown<0
        || (!is_undefined(_target) && !instance_exists(_target))) return {status:"invalid"};
    var _hub=@MOD@_Hub();
    if (!is_undefined(_worn)) {
        var _item=@MOD@_Item(_worn);
        if (is_undefined(_item) || !@MOD@_Worn(_item.id,_hub)) return {status:"unavailable"};
        _worn=_item.id;
    }
    var _index=@MOD@_EffectIndex(_hub.effects,_client,_name,_target);
    if (_index>=0 && !@MOD@_EffectActive(_hub.effects[_index],_hub)) {
        array_delete(_hub.effects,_index,1);
        _index=-1;
    }
    if (_index<0) {
        _index=array_length(_hub.effects);
        array_push(_hub.effects,{client:_client,name:_name,target:_target,worn:_worn,player:MY_PLAYER,
            region:MY_PLAYER.netRegion,island:WORLD.name,stacks:0,left:0});
    }
    var _s=_hub.effects[_index];
    if (_s.worn!=_worn) return {status:"invalid"};
    if (_s.stacks==0 && _s.left>0) return {status:"cooldown",stacks:0,remaining:_s.left/60};
    _s.stacks++;
    if (_s.stacks<_hits) {
        _s.left=_window*60;
        return {status:"stacking",stacks:_s.stacks,remaining:_window};
    }
    _s.stacks=0;
    _s.left=_cooldown*60;
    if (_cooldown==0) array_delete(_hub.effects,_index,1);
    return {status:"triggered",stacks:0,remaining:_cooldown};
}
