// Half-open bounds keep adjacent slots from sharing the same click.
function @HIT@ {
    return _x >= @LEFT@ && _x < @RIGHT@ && _y >= @TOP@ && _y < @BOTTOM@;
}

function @MOD@_ClearActions(_keys) {
    for (var _i = 0; _i < array_length(_keys); _i++) {
        if (variable_global_exists(_keys[_i])) variable_global_set(_keys[_i], false);
    }
}
