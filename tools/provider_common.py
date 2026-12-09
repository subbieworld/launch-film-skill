"""Small shared helpers; credentials never enter job manifests."""
import hashlib
import json
import os
import re
import shutil
import urllib.error
import urllib.request
from pathlib import Path


def setting(name, default=None):
    if name in os.environ:
        return os.environ[name] or default
    env = Path(__file__).resolve().parent / '.env'
    if env.exists():
        for line in env.read_text().splitlines():
            key, sep, value = line.strip().partition('=')
            if sep and key == name:
                return value.strip().strip('\"').strip("'") or default
    return default


def credential(name):
    value = setting(name)
    if not value:
        raise ValueError(f'Missing {name}; set it in the environment or tools/.env.')
    return value


def require_binaries(*names):
    missing = [name for name in names if not shutil.which(name)]
    if missing:
        raise ValueError('Missing local tools: ' + ', '.join(missing) + '. Install ffmpeg (includes ffprobe) before generation.')


def request(url, body=None, headers=None, binary=False):
    req = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode(),
                                 headers={'Content-Type': 'application/json', **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=120) as response:
            data = response.read()
    except urllib.error.HTTPError as error:
        # Provider bodies may echo credentials or signed asset URLs.
        raise RuntimeError(f'Provider HTTP {error.code}; inspect the provider dashboard. No automatic resubmission.') from None
    except urllib.error.URLError:
        raise RuntimeError('Provider connection failed. Check the dashboard before resubmitting a generation.') from None
    return data if binary else json.loads(data)


def write_json(path, value, exclusive=False):
    path = Path(path)
    if exclusive:
        # Reserve a paid job name atomically across concurrent CLI invocations.
        with path.open('x') as target:
            target.write(json.dumps(value, indent=2) + '\n')
        return
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(json.dumps(value, indent=2) + '\n')
    temp.replace(path)


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def safe_name(value):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*', value):
        raise ValueError('Output names must contain only letters, digits, dots, underscores and hyphens.')
    return value
