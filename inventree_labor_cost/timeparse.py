"""Read and write labor step times.

A time is stored in seconds. People may type it as:

- a plain number of seconds: "90", "2.5"
- a clock time: "1:30" (minutes and seconds) or "1:02:00" (hours, minutes
  and seconds); the last part may have decimals, as in "0:07.5"
- numbers with units: "90 s", "2 min", "1.5 h", "1 h 30 min"

Times under a minute are written as plain seconds; longer ones as a clock
time, so that what is shown can be typed back in.
"""

import re
from decimal import Decimal, InvalidOperation

_NUMBER = r'\d+(?:\.\d+)?|\.\d+'
_UNITS = {
    's': 1, 'sec': 1, 'secs': 1, 'second': 1, 'seconds': 1,
    'm': 60, 'min': 60, 'mins': 60, 'minute': 60, 'minutes': 60,
    'h': 3600, 'hr': 3600, 'hrs': 3600, 'hour': 3600, 'hours': 3600,
}
_UNIT_TERM = re.compile(rf'\s*({_NUMBER})\s*([a-z]+)\s*,?')

HELP = 'Seconds, a clock time such as 1:30 or 1:02:00, or units such as 2 min or 1 h 30 min'


def parse_seconds(text):
    """The number of seconds in text, as a Decimal. Raises ValueError."""
    s = str(text).strip().lower()
    if not s:
        raise ValueError('Enter a time.')
    if re.fullmatch(_NUMBER, s):
        return Decimal(s)
    if ':' in s:
        parts = s.split(':')
        if len(parts) > 3 or not all(parts):
            raise ValueError(f'"{text}" is not a clock time such as 1:30 or 1:02:00.')
        *whole, last = parts
        if not all(p.isdigit() for p in whole) or not re.fullmatch(_NUMBER, last):
            raise ValueError(f'"{text}" is not a clock time such as 1:30 or 1:02:00.')
        if any(int(p) >= 60 for p in whole[1:]) or Decimal(last) >= 60:
            raise ValueError(f'In "{text}", minutes and seconds must be under 60.')
        total = Decimal(0)
        for p in whole:
            total = total * 60 + int(p)
        return total * 60 + Decimal(last)
    total, pos = Decimal(0), 0
    while pos < len(s):
        m = _UNIT_TERM.match(s, pos)
        if not m or m.group(2) not in _UNITS:
            raise ValueError(f'"{text}" is not a time. Use {HELP}.')
        try:
            total += Decimal(m.group(1)) * _UNITS[m.group(2)]
        except InvalidOperation:
            raise ValueError(f'"{text}" is not a time. Use {HELP}.')
        pos = m.end()
    return total


def _plain(value):
    """A Decimal without trailing zeros: 3, 0.6, 7.25."""
    text = format(value.normalize(), 'f')
    return text


def format_seconds(value):
    """Seconds as text: plain seconds under a minute, otherwise m:ss or h:mm:ss."""
    if value is None or value == '':
        return ''
    value = Decimal(str(value))
    if value < 60:
        return _plain(value)
    hours, rest = divmod(value, 3600)
    minutes, secs = divmod(rest, 60)
    whole = int(secs)
    frac = _plain(secs - whole)
    secs_text = f'{whole:02d}' + (frac[1:] if frac not in ('0', '') else '')
    if hours:
        return f'{int(hours)}:{int(minutes):02d}:{secs_text}'
    return f'{int(minutes)}:{secs_text}'
