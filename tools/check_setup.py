#!/usr/bin/env python3
"""Check local prerequisites without downloading, contacting providers or generating media."""
import argparse
import sys
from urllib.parse import urlparse

from provider_common import require_binaries, setting


def check(speech=None, video=None, transport='connected'):
    problems = []
    if sys.version_info < (3, 10):
        problems.append('Python 3.10+ is required by the bundled tools.')
    try:
        require_binaries('ffmpeg', 'ffprobe')
    except ValueError as error:
        problems.append(str(error))
    required = []
    if speech == 'elevenlabs':
        required.append('ELEVENLABS_API_KEY')
    elif speech == 'kokoro':
        url = urlparse(setting('KOKORO_BASE_URL', 'http://localhost:8880/v1'))
        print(f'Kokoro target: {url.hostname or "invalid host"}:{url.port or (443 if url.scheme == "https" else 80)}; server availability not checked.')
    elif speech == 'openai-compatible':
        print('Set the speech base_url/model and cast voice in lines.json; use voice.py preview to validate them.')
    if video and transport == 'api':
        required.append('FAL_KEY' if video == 'fal' else 'RUNWAYML_API_SECRET')
    elif video:
        print(f'{video} connected-tool route: no script API key required. Ask your agent to verify tool/account access.')
    for name in required:
        if not setting(name):
            problems.append(f'Missing {name}; set it in the environment or tools/.env.')
        else:
            print(f'{name}: configured (value hidden; account access not checked).')
    if video == 'runway' and transport == 'api':
        print('Runway API uses a separate developer balance, not subscription/MCP credits.')
    for problem in problems:
        print('Missing setup: ' + problem)
    if not problems:
        print('Local prerequisite checks passed. No remote account, model, or local TTS server was contacted.')
    return not problems


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--speech', choices=('elevenlabs', 'kokoro', 'openai-compatible'))
    parser.add_argument('--video', choices=('fal', 'runway'))
    parser.add_argument('--transport', choices=('connected', 'api'), default='connected', help='Video billing route')
    args = parser.parse_args()
    return 0 if check(args.speech, args.video, args.transport) else 1


if __name__ == '__main__':
    sys.exit(main())
