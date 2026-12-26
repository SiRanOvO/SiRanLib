"""One calling convention for the runtime and the thin client generated for each mod."""
from widgets import ROOT, read

# Function, GML parameters, extra argument supplied by the link, result while unavailable.
SERVICES = (
    ('Row', '_table, _key', '', 'undefined'),
    ('Item', '_key', '', 'undefined'),
    ('SessionReady', '', '', 'false'),
    ('BagCount', '_key', '', 'undefined'),
    ('BagChange', '_key, _delta', '"@MOD@"', '{status:"unavailable", moved:0}'),
    ('ReadRecord', '_scope, _key, _backup = false', '"@MOD@"', '{status:"unavailable"}'),
    ('WriteRecord', '_scope, _key, _version, _data', '"@MOD@"', '"unavailable"'),
    ('RestoreRecord', '_scope, _key', '"@MOD@"', '"unavailable"'),
    ('MigrateRecord', '_scope, _key, _target, _convert', '"@MOD@"', '"unavailable"'),
    ('Listen', '_event, _id, _callback', 'variable_global_get("__@MOD@_SiRanLink")', 'undefined'),
    ('Emit', '_event, _data', '', '0'),
    ('Provide', '_name, _major, _handler', 'variable_global_get("__@MOD@_SiRanLink")', 'false'),
    ('Request', '_name, _major, _data', '', '{status:"unavailable"}'),
    ('AdvanceEffect', '_name, _target, _hits, _window, _cooldown, _worn = undefined',
     'variable_global_get("__@MOD@_SiRanLink")', '{status:"unavailable"}'),
    ('EffectState', '_name, _target = undefined', 'variable_global_get("__@MOD@_SiRanLink")', '{status:"unavailable"}'),
    ('ClearEffect', '_name, _target = undefined', 'variable_global_get("__@MOD@_SiRanLink")', 'false'),
)


def field(name):
    # Uppercase Item is an engine class, reserved even after a dot.
    return name[0].lower() + name[1:]


def runtime_source():
    data = ('records', 'items')
    services = ('dispatch', 'runtime', 'effects', 'contracts', 'native_events')
    code = '\n\n'.join('\n'.join(read(ROOT/'src'/f'{name}.gml') for name in group)
                       for group in (data, services))
    exports = ',\n        '.join(f'{field(name)}:@MOD@_{name}' for name, *_ in SERVICES)
    return code.replace('@EXPORTS@', exports).replace('@MOD@', 'SiRanLib')


def client_source(prefix):
    calls = []
    for name, params, extra, unavailable in SERVICES:
        args = [p.partition(' = ')[0] for p in params.split(', ') if p]
        if extra:
            args.append(extra)
        # Optional calls remain safe on development builds that predate the feature.
        optional = ('Row','Provide','Request','AdvanceEffect','EffectState','ClearEffect')
        missing = f' || !variable_struct_exists(_api,"{field(name)}")' if name in optional else ''
        calls.append(f'''function @MOD@_{name}({params}) {{
    var _api = @MOD@_Library();
    if (is_undefined(_api){missing}) return {unavailable};
    var _call = _api.{field(name)};
    return _call({", ".join(args)});
}}''')
    return read(ROOT/'src/dependency.gml').replace('@CALLS@', '\n'.join(calls)).replace('@MOD@',prefix)
