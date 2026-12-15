"""VCMI's lenient JSON: comments and trailing commas allowed, objects merged the VCMI way."""
import json, re

_COMMENT = re.compile(r'"(?:\\.|[^"\\])*"|//[^\n]*|/\*.*?\*/', re.S)
_COMMA = re.compile(r'"(?:\\.|[^"\\])*"|,(?=\s*[}\]])', re.S)


def parse(text):
    """Parse VCMI JSON text; returns None when it cannot be read."""
    keep = lambda m: m.group(0) if m.group(0)[0] == '"' else ''
    clean = _COMMA.sub(keep, _COMMENT.sub(keep, text.lstrip('\ufeff')))
    try:
        return json.loads(clean, strict=False)
    except ValueError:
        try:
            return json.loads(re.sub(r'([}\]"\d]|true|false|null)(\s*\n\s*)(")', r'\1,\2\3', clean), strict=False)
        except ValueError:
            return None


def loads(data):
    """Parse bytes in UTF-8 with a Latin-1 fallback."""
    try:
        return parse(data.decode('utf-8-sig'))
    except UnicodeDecodeError:
        return parse(data.decode('latin1'))


def merge(a, b):
    """JsonUtils::merge: objects merge recursively, anything else replaces; key#override replaces outright.

    An object merged onto a list edits it: append, appendItems, insert@N, modify@N.
    """
    if a is None:
        return b
    if isinstance(a, list) and isinstance(b, dict):
        r = list(a)
        for k, v in sorted(b.items()):
            op, _, at = k.partition('@')
            i = int(at) if at.isdigit() else None
            if op == 'append':
                r.append(v)
            elif op == 'appendItems' and isinstance(v, list):
                r.extend(v)
            elif op == 'insert' and i is not None and i <= len(r):
                r.insert(i, v)
            elif op == 'modify' and i is not None and i < len(r):
                r[i] = merge(r[i], v)
        return r
    if not (isinstance(a, dict) and isinstance(b, dict)):
        return b
    r = dict(a)
    for k, v in b.items():
        if k.endswith('#override'):
            r[k[:-9]] = v
        else:
            r[k] = merge(a[k], v) if k in a else v
    return r


def diff(a, b, path=''):
    """Leaf-level changes from a to b as (path, old, new)."""
    if isinstance(a, dict) and isinstance(b, dict):
        out = []
        for k in sorted(set(a) | set(b), key=str):
            if k in a and k in b:
                out += diff(a[k], b[k], f'{path}.{k}' if path else k)
            elif k in b:
                out.append((f'{path}.{k}' if path else k, None, b[k]))
            else:
                out.append((f'{path}.{k}' if path else k, a[k], None))
        return out
    return [] if a == b else [(path, a, b)]
