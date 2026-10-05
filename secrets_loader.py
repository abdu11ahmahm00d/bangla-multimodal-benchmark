"""
secrets.py — read API keys from the private keys inventory.

Keys live in ~/.config/opencode/keys.md, which is outside every repository and
is never committed. Scripts import from here rather than embedding a literal,
because a literal in a tracked file is a credential leak the moment the repo is
pushed.

Usage:
    from secrets_loader import key
    client = genai.Client(api_key=key('Google AI Studio General'))
"""
import os
import re

KEYS_FILE = os.path.expanduser(r'~\.config\opencode\keys.md')


def keys_path():
    p = os.environ.get('KEYS_FILE', KEYS_FILE)
    if not os.path.exists(p):
        raise FileNotFoundError(
            f'keys inventory not found at {p}. Set KEYS_FILE to its location.')
    return p


def key(label):
    """Return the secret stored against `label` in the keys inventory."""
    txt = open(keys_path(), encoding='utf-8', errors='ignore').read()
    m = re.search(re.escape(label) + r':\s*`?([^\s`]+)', txt)
    if not m:
        raise KeyError(f'no entry labelled {label!r} in {keys_path()}')
    return m.group(1)


def has(label):
    try:
        key(label)
        return True
    except (KeyError, FileNotFoundError):
        return False


if __name__ == '__main__':
    import sys
    txt = open(keys_path(), encoding='utf-8', errors='ignore').read()
    labels = re.findall(r'^\*+\s*([^:*]+?):', txt, re.M)
    if len(sys.argv) > 1:
        for a in sys.argv[1:]:
            print(f'{a}: {"present" if has(a) else "ABSENT"}')
    else:
        print(f'{keys_path()} — {len(labels)} entries')
        print('pass label names to test presence, e.g. '
              'python secrets_loader.py "OpenRouter API Key"')