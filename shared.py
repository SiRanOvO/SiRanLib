"""One calling convention for the runtime and the thin client generated for each mod."""
from widgets import ROOT, language_source, read

# Function, GML parameters, extra argument supplied by the link, result while unavailable, module.
SERVICES = (
    ('Row', '_table, _key', '', 'undefined', 'items'),
    ('Item', '_key', '', 'undefined', 'items'),
    ('SessionReady', '', '', 'false', None),
    ('BagCount', '_key', '', 'undefined', 'items'),
    ('BagChange', '_key, _delta', '"@MOD@"', '{status:"unavailable", moved:0}', 'items'),
    ('ReadRecord', '_scope, _key, _backup = false', '"@MOD@"', '{status:"unavailable"}', 'records'),
    ('WriteRecord', '_scope, _key, _version, _data', '"@MOD@"', '"unavailable"', 'records'),
    ('RestoreRecord', '_scope, _key', '"@MOD@"', '"unavailable"', 'records'),
    ('MigrateRecord', '_scope, _key, _target, _convert', '"@MOD@"', '"unavailable"', 'records'),
    ('Listen', '_event, _id, _callback', 'variable_global_get("__@MOD@_SiRanLink")', 'undefined', 'events'),
    ('Emit', '_event, _data', '', '0', 'events'),
    ('Provide', '_name, _major, _handler', 'variable_global_get("__@MOD@_SiRanLink")', 'false', 'contracts'),
    ('Request', '_name, _major, _data', '', '{status:"unavailable"}', 'contracts'),
    ('AdvanceEffect', '_name, _target, _hits, _window, _cooldown, _worn = undefined',
     'variable_global_get("__@MOD@_SiRanLink")', '{status:"unavailable"}', 'effects'),
    ('EffectState', '_name, _target = undefined', 'variable_global_get("__@MOD@_SiRanLink")', '{status:"unavailable"}', 'effects'),
    ('ClearEffect', '_name, _target = undefined', 'variable_global_get("__@MOD@_SiRanLink")', 'false', 'effects'),
)


def field(name):
    # Uppercase Item is an engine class, reserved even after a dot.
    return name[0].lower() + name[1:]


def runtime_source():
    data = ('session', 'records', 'items')
    services = ('dispatch', 'runtime', 'effects', 'contracts', 'native_events', 'building_ids')
    code = '\n\n'.join('\n'.join(read(ROOT/'src'/f'{name}.gml') for name in group)
                       for group in (data, services))
    exports = ',\n        '.join(f'{field(name)}:@MOD@_{name}' for name, *_ in SERVICES)
    language = language_source('SiRanLib_Chinese')
    return language + code.replace('@EXPORTS@', exports).replace('@MOD@', 'SiRanLib')


def client_source(prefix, modules=None):
    calls = []
    for name, params, extra, unavailable, module in SERVICES:
        if modules is not None and module and module not in modules:
            continue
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
