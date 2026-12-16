"""KUnifiedPush's config files, read when the distributor is not running:
the push provider, its URL and the registered apps. The files are
written by Qt's QSettings in its INI format; this reads the part of that
format the distributor uses. Never writes: a server changed in the file
would leave the apps' endpoints on the old server
(docs/settings.md#push). No GTK."""

import os

FILE = "KDE/kunifiedpush-distributor.conf"
# The package's default, below the user's own file.
SYSTEM = f"/etc/xdg/{FILE}"


def user_path():
    home = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return os.path.join(home, FILE)


_ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "\\": "\\", '"': '"', "'": "'"}


def parse_value(raw):
    """A QSettings INI value: a string, or a list of strings when it has
    a comma outside quotes ("a, b"). Quotes are removed and backslash
    escapes resolved."""
    items, current, quoted, i = [], [], False, 0
    raw = raw.strip()
    while i < len(raw):
        c = raw[i]
        if c == '"':
            quoted = not quoted
        elif c == "\\" and i + 1 < len(raw):
            i += 1
            current.append(_ESCAPES.get(raw[i], raw[i]))
        elif c == "," and not quoted:
            items.append("".join(current).strip())
            current = []
        else:
            current.append(c)
        i += 1
    last = "".join(current)
    if not items:
        return last if quoted or raw.startswith('"') else last.strip()
    items.append(last.strip())
    return items


def parse(text):
    """{section: {key: value}} of an INI text; keys outside a section are
    in "General", as QSettings has them."""
    sections, section = {}, "General"
    for line in (text or "").splitlines():
        line = line.strip()
        if not line or line.startswith((";", "#")):
            continue
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1].strip()
            continue
        if "=" in line:
            key, raw = line.split("=", 1)
            sections.setdefault(section, {})[key.strip()] = parse_value(raw)
    return sections


def merge(user, system):
    """The user's file over the system's, key by key, as QSettings reads
    them."""
    merged = {name: dict(values) for name, values in system.items()}
    for name, values in user.items():
        merged.setdefault(name, {}).update(values)
    return merged


def _text(value):
    return ", ".join(value) if isinstance(value, list) else (value or "")


def provider(config):
    """(provider id, URL) as the distributor would use them."""
    kind = _text(config.get("PushProvider", {}).get("Type"))
    return kind, _text(config.get(kind, {}).get("Url")) if kind else ""


def clients(config):
    """[(service name, description)] of the registered apps, in the
    order of the token list; tokens themselves are not returned."""
    tokens = config.get("Clients", {}).get("Tokens", [])
    if isinstance(tokens, str):
        tokens = [tokens] if tokens else []
    result = []
    for token in tokens:
        section = config.get(token, {})
        name = _text(section.get("ServiceName"))
        if name:
            result.append((name, _text(section.get("Description"))))
    return result


def load(host):
    """The merged config of both files; empty when neither can be read."""
    return merge(parse(host.read(user_path())), parse(host.read(SYSTEM)))
