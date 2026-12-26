// One reply per call. A mod owns its own namespace, including during re-registration.
function @MOD@_Provide(_name, _major, _handler, _client) {
    if (!is_string(_name) || _name=="" || string_pos(":",_name)>0 || !is_real(_major)
        || _major<1 || _major!=floor(_major) || (!is_undefined(_handler) && !is_callable(_handler))) return false;
    var _contracts = @MOD@_Hub().contracts, _key = _client.owner+":"+_name;
    if (is_undefined(_handler)) variable_struct_remove(_contracts,_key);
    else variable_struct_set(_contracts,_key,{client:_client,major:_major,handler:_handler});
    return true;
}

function @MOD@_Request(_name, _major, _data) {
    var _hub = @MOD@_Hub(), _entry = variable_struct_get(_hub.contracts,_name);
    if (is_undefined(_entry)) return {status:"missing"};
    if (!@MOD@_ClientActive(_entry.client,_hub)) return {status:"unavailable"};
    if (_entry.major!=_major) return {status:"incompatible", major:_entry.major};
    var _call = _entry.handler;
    return {status:"ok", value:_call(_data)};
}
