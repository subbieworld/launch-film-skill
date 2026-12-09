#!/usr/bin/env python3
"""Generate one clip with fal or Runway; preview by default, resume without repaying.

python3 tools/video.py clips/prompts.json shot-name
python3 tools/video.py clips/prompts.json shot-name --provider runway --yes
python3 tools/video.py clips/prompts.json shot-name --resume
"""
import argparse
import json
import sys
import time
import urllib.request
from pathlib import Path

from provider_common import safe_name, write_json
from video_providers import payload, plan_video, poll, submit, video_config


def finish(job, side, out, timeout):
    deadline = time.monotonic() + timeout
    url = job.get('output_url')
    while not url:
        status, url = poll(job)
        job['status'] = status
        if url:
            job['output_url'] = url
        write_json(side, job)
        if not url:
            if time.monotonic() >= deadline:
                raise RuntimeError(f"Still pending: {job['request_id']}. Use --resume; do not submit again.")
            time.sleep(8)
    if not url.startswith('https://'):
        raise ValueError('Expected an HTTPS output URL.')
    temp = out.with_suffix('.mp4.part')
    with urllib.request.urlopen(url, timeout=120) as response, temp.open('wb') as target:
        while chunk := response.read(1024 * 1024):
            target.write(chunk)
    if not temp.stat().st_size:
        raise RuntimeError('Empty video download; use --resume to retry the download.')
    temp.replace(out)
    job['status'] = 'DOWNLOADED'
    write_json(side, job)
    print(f'Saved {out}')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('spec', type=Path)
    parser.add_argument('name', type=safe_name)
    parser.add_argument('--provider', choices=('fal', 'runway'))
    parser.add_argument('--model', help='Provider model ID; no implicit fallback')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--yes', action='store_true', help='Submit this paid generation')
    mode.add_argument('--resume', action='store_true', help='Poll/download saved job, never submit')
    parser.add_argument('--timeout', type=float, default=900)
    args = parser.parse_args(argv)
    if args.timeout <= 0:
        raise ValueError('--timeout must be positive.')
    spec = json.loads(args.spec.read_text())
    clips = [c for c in spec['clips'] if c['name'] == args.name]
    if len(clips) != 1:
        raise ValueError('Expected exactly one matching clip name.')
    clip = clips[0]
    side = args.spec.parent / (args.name + '.json')
    out = args.spec.parent / (args.name + '.mp4')
    if side.resolve() == args.spec.resolve():
        raise ValueError('Clip name conflicts with the prompts filename.')
    if args.resume:
        job = json.loads(side.read_text())
        if args.provider and args.provider != job['provider']:
            raise ValueError('--resume provider must match the saved job.')
        if 'status_url' not in job:
            raise ValueError('No resumable job URL. Check the provider dashboard before starting a new take.')
        finish(job, side, out, args.timeout)
        return
    config = video_config(spec, args.provider, args.model)
    plan = plan_video(config, clip)
    print(f"{args.name}: {plan['provider']} / {plan['model']}, {plan['duration']} s; {plan['estimate']:.2f} {plan['unit']}")
    print(f"Resolution: {plan['resolution']}; audio: {plan['audio']}.")
    if not args.yes:
        print('Preview only: no network, uploads or generation. Add --yes after reviewing cost and settings.')
        return
    if side.exists() or out.exists():
        raise ValueError('Output/job already exists. Use --resume, or a new clip name for an intentional new take.')
    body = payload(plan, config, clip, args.spec.parent)
    job = {**plan, 'prompt': clip['prompt'], 'image': clip.get('image'), 'end': clip.get('end'),
           'refs': clip.get('refs', []), 'created_at': time.strftime('%Y-%m-%dT%H:%M:%S%z')}
    # A lost submission response must not invite an automatic second paid job.
    write_json(side, {**job, 'status': 'SUBMITTING'})
    job.update(submit(plan, body))
    job['status'] = 'QUEUED'
    write_json(side, job)
    print('Queued', job['request_id'])
    finish(job, side, out, args.timeout)


if __name__ == '__main__':
    try:
        main()
    except (ValueError, RuntimeError, KeyError, OSError) as error:
        sys.exit(str(error))
