"""Provider-specific video payloads, billing units and task lifecycle."""
import base64
import re
import subprocess
from urllib.parse import urlparse

from provider_common import credential, request, require_binaries

RUNWAY = 'https://api.dev.runwayml.com/v1'
FAL = 'https://queue.fal.run'
RATIOS = {'16:9': '1280:720', '9:16': '720:1280', '1:1': '960:960',
          '4:3': '1104:832', '3:4': '832:1104', '21:9': '1584:672'}


def video_config(spec, provider=None, model=None):
    original = spec.get('provider', 'fal')
    selected = provider or original
    if selected not in ('fal', 'runway'):
        raise ValueError('Video provider must be fal or runway.')
    config = dict(spec)
    if selected != original:
        for field in ('model', 'resolution', 'ratio', 'price_per_second', 'price_unit'):
            config.pop(field, None)
    config.update(spec.get('providers', {}).get(selected, {}))
    config['provider'] = selected
    config['model'] = model or config.get('model') or ('gen4_turbo' if selected == 'runway' else None)
    if not config['model']:
        raise ValueError('Set a fal model endpoint in prompts.json or --model.')
    return config


def image_uri(path):
    if str(path).startswith('https://'):
        return str(path)
    jpg = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-i', str(path), '-vf', "scale='min(1920,iw)':-2",
                          '-q:v', '2', '-f', 'image2', '-c:v', 'mjpeg', '-'],
                         capture_output=True, check=True, timeout=120).stdout
    uri = 'data:image/jpeg;base64,' + base64.b64encode(jpg).decode()
    if len(uri) > 5 * 1024 * 1024:
        raise ValueError('Reference exceeds 5MB data URI limit; supply a smaller image or hosted HTTPS URL.')
    return uri


def plan_video(config, clip):
    provider, model = config['provider'], config['model']
    raw_seconds = clip.get('duration', config.get('duration', 5))
    seconds = int(raw_seconds)
    if seconds <= 0 or float(raw_seconds) != seconds:
        raise ValueError('Duration must be a positive whole number of seconds.')
    if not clip.get('prompt', '').strip():
        raise ValueError('A non-empty prompt is required.')
    aspect = config.get('aspect_ratio', '16:9')
    if provider == 'runway':
        if model not in ('gen4_turbo', 'gen4.5'):
            raise ValueError('Runway REST adapter supports gen4_turbo and gen4.5; use connected tools for other models.')
        if not clip.get('image'):
            raise ValueError('Runway adapter requires an approved image starting frame.')
        if clip.get('refs') or clip.get('end'):
            raise ValueError('These Runway models do not support refs/end in this adapter; use a suitable connected tool.')
        if config.get('generate_audio', False):
            raise ValueError('These Runway models produce silent clips.')
        if config.get('resolution', '720p') != '720p':
            raise ValueError('These Runway models output 720p; a 1080p export is not native 1080p.')
        if (model == 'gen4_turbo' and seconds not in (5, 10)) or not 2 <= seconds <= 10:
            raise ValueError('gen4_turbo supports 5/10 seconds; gen4.5 supports 2–10 seconds.')
        if len(clip['prompt'].encode('utf-16-le')) // 2 > 1000:
            raise ValueError('Runway prompt exceeds 1000 UTF-16 code units.')
        ratio = config.get('ratio') or RATIOS.get(aspect)
        if ratio not in RATIOS.values():
            raise ValueError('Unsupported Runway ratio; use a documented pixel ratio or aspect_ratio.')
        return {'provider': provider, 'model': model, 'duration': seconds, 'ratio': ratio,
                'resolution': '720p', 'audio': 'silent',
                'estimate': seconds * (5 if model == 'gen4_turbo' else 12),
                'unit': 'Runway API credits (separate from app/MCP credits)'}
    if not re.fullmatch(r'[A-Za-z0-9_-]+(?:/[A-Za-z0-9_.-]+)+', model) or '..' in model:
        raise ValueError('Invalid fal model endpoint.')
    if model.startswith('kling/v4/'):
        if model not in ('kling/v4/text-to-video', 'kling/v4/image-to-video', 'kling/v4/reference-to-video'):
            raise ValueError('Unsupported Kling 4 endpoint; editing is not a generation route.')
        if 'generate_audio' in config:
            raise ValueError('Kling 4 has no generate_audio control. Remove that field and discard native audio in the edit if needed.')
        if clip.get('image') and clip.get('refs'):
            raise ValueError('Choose a starting image or reference images for Kling 4, not both.')
        mode = 'reference-to-video' if clip.get('refs') else 'image-to-video' if clip.get('image') else 'text-to-video'
        model = 'kling/v4/' + mode
        if clip.get('end') and mode != 'image-to-video':
            raise ValueError('end requires an image starting frame.')
        resolution = config.get('resolution', '1080p')
        if len(clip.get('refs', [])) > 10:
            raise ValueError('Kling 4 supports at most 10 image references.')
        if aspect not in ('auto', *RATIOS):
            raise ValueError('Unsupported Kling 4 aspect_ratio.')
        if resolution not in ('720p', '1080p') or not 3 <= seconds <= 30:
            raise ValueError('Kling 4 supports 720p/1080p and 3–30 seconds.')
        rate = .157 if resolution == '720p' else .235
    elif model == 'fal-ai/kling-video/v2.5-turbo/pro/image-to-video':
        if not clip.get('image') or clip.get('refs') or seconds not in (5, 10):
            raise ValueError('Kling 2.5 Turbo requires an image, no refs, and 5 or 10 seconds.')
        if config.get('generate_audio', False):
            raise ValueError('Kling 2.5 Turbo does not generate audio.')
        if len(clip['prompt']) > 2500 or len(config.get('negative', '')) > 2500:
            raise ValueError('Kling 2.5 prompts must not exceed 2500 characters.')
        rate = .07
    else:
        raise ValueError('Unsupported fal endpoint. Use Kling 4 or Kling 2.5 Turbo, or the connected fal tool.')
    return {'provider': provider, 'model': model, 'duration': seconds, 'aspect_ratio': aspect,
            'resolution': config.get('resolution', '1080p') if model.startswith('kling/v4/') else 'provider-default',
            'audio': 'provider-native' if model.startswith('kling/v4/') else 'silent',
            'negative_prompt': config.get('negative', '') if not model.startswith('kling/v4/') else None,
            'estimate': seconds * rate, 'unit': 'USD estimate; verify current fal pricing'}


def payload(plan, config, clip, directory):
    def image(value):
        return image_uri(value if value.startswith('https://') else directory / value)
    if plan['provider'] == 'runway':
        return {'model': plan['model'], 'promptText': clip['prompt'], 'promptImage': image(clip['image']),
                'duration': plan['duration'], 'ratio': plan['ratio']}
    body = {'prompt': clip['prompt'], 'duration': plan['duration']}
    if plan['model'].startswith('kling/v4/'):
        body.update(resolution=config.get('resolution', '1080p'))
        if clip.get('image'):
            body['start_image_url'] = image(clip['image'])
        else:
            body['aspect_ratio'] = plan['aspect_ratio']
        if clip.get('refs'):
            body['image_urls'] = [image(p) for p in clip['refs']]
        if clip.get('end'):
            body['end_image_url'] = image(clip['end'])
    else:
        body.update(image_url=image(clip['image']), duration=str(plan['duration']),
                    negative_prompt=config.get('negative', ''), cfg_scale=.5)
        if clip.get('end'):
            body['tail_image_url'] = image(clip['end'])
    return body


def preflight(plan, clip):
    credential('RUNWAYML_API_SECRET' if plan['provider'] == 'runway' else 'FAL_KEY')
    images = [clip.get('image'), clip.get('end'), *clip.get('refs', [])]
    if any(value and not value.startswith('https://') for value in images):
        require_binaries('ffmpeg')


def api(provider, url, body=None):
    expected = 'api.dev.runwayml.com' if provider == 'runway' else 'queue.fal.run'
    parsed = urlparse(url)
    if parsed.scheme != 'https' or parsed.netloc != expected:
        raise ValueError('Refusing to send provider credentials to an unexpected API host.')
    if provider == 'runway':
        headers = {'Authorization': 'Bearer ' + credential('RUNWAYML_API_SECRET'), 'X-Runway-Version': '2024-11-06'}
    else:
        headers = {'Authorization': 'Key ' + credential('FAL_KEY')}
    return request(url, body, headers)


def submit(plan, body):
    if plan['provider'] == 'runway':
        result = api('runway', RUNWAY + '/image_to_video', body)
        return {'request_id': result['id'], 'status_url': RUNWAY + '/tasks/' + result['id']}
    result = api('fal', FAL + '/' + plan['model'], body)
    return {k: result[k] for k in ('request_id', 'status_url', 'response_url')}


def poll(job):
    result = api(job['provider'], job['status_url'])
    status = result.get('status', 'UNKNOWN')
    if status in ('FAILED', 'CANCELLED', 'CANCELED', 'ERROR'):
        raise RuntimeError(f"Video task {job['request_id']} ended with {status}; no resubmission was made.")
    if job['provider'] == 'runway' and status == 'SUCCEEDED':
        return status, result['output'][0]
    if job['provider'] == 'fal' and status == 'COMPLETED':
        result = api('fal', job['response_url'])
        return status, result['video']['url']
    return status, None
