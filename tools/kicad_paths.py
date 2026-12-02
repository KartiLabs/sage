"""Where KiCad's stock symbol library lives, on whatever machine this is running on.

The tools used to hard-code the macOS path. Everything passed on the laptop and every stock
symbol failed to resolve in the CI container, which runs kicad/kicad on Linux - so the gate
that is supposed to catch defects reported 111 of them and nobody could tell whether they
were real.
"""
import os

ENV_VARS = ('KICAD10_SYMBOL_DIR', 'KICAD9_SYMBOL_DIR', 'KICAD_SYMBOL_DIR')

CANDIDATES = (
    '/usr/share/kicad/symbols',                                        # Linux, incl. the CI image
    '/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols',    # macOS
    'C:/Program Files/KiCad/10.0/share/kicad/symbols',                 # Windows
)


def _find(kind, env_suffix):
    tried = []
    for var in (v.replace('SYMBOL', env_suffix) for v in ENV_VARS):
        p = os.environ.get(var)
        if p:
            tried.append(f'${var}={p}')
            if os.path.isdir(p):
                return p
    for p in CANDIDATES:
        p = p.replace('symbols', kind)
        tried.append(p)
        if os.path.isdir(p):
            return p
    raise SystemExit(
        f"cannot find KiCad's stock {kind} library. Set KICAD_{env_suffix}_DIR.\n  tried: "
        + '\n         '.join(tried))


def footprint_dir():
    """The stock footprint directory, found the same way."""
    return _find('footprints', 'FOOTPRINT')


def symbol_dir():
    """The stock symbol directory, found the same way."""
    return _find('symbols', 'SYMBOL')
