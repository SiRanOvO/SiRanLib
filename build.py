"""Package the optional SiRanLib runtime. Do not write into Steam by default."""
import argparse
import json
from pathlib import Path

from bundle import write_bundle, parts, registration_id
from shared import SERVICES, field, runtime_source
from widgets import ROOT

VERSION = '1.1.0'
SDK_VERSION = '1.2.0'


def build(destination):
    source = runtime_source().replace('@VERSION@', VERSION).replace('@PARTS@', json.dumps(parts(VERSION)))
    return write_bundle(destination/'SiRanLib.zip', 'siranlib', VERSION,
                        registration_id('script','siranlib@main'), source,
                        manifest={'api': [field(name) for name, *_ in SERVICES]})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out-dir', type=Path, default=ROOT)
    print(build(parser.parse_args().out_dir))
