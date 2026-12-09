"""Speech request adapters. Kokoro uses a local OpenAI-compatible server."""
import hashlib
import re
from urllib.parse import quote, urlparse

from provider_common import credential, request, setting

PROVIDERS = ('elevenlabs', 'kokoro', 'openai-compatible')


def speech_config(spec, provider=None):
    config = dict(spec.get('speech', {}))
    original = config.get('provider', 'elevenlabs')
    selected = provider or original
    if selected not in PROVIDERS:
        raise ValueError(f'Unknown speech provider: {selected}')
    # A switch must not send the old provider model, URL or key to the new one.
    if selected != original:
        config = {}
    config.update(spec.get('speech', {}).get('providers', {}).get(selected, {}))
    config['provider'] = selected
    config['_original_provider'] = original
    if selected == 'kokoro':
        config.setdefault('base_url', setting('KOKORO_BASE_URL', 'http://localhost:8880/v1'))
        config.setdefault('model', 'kokoro')
        config.setdefault('api_key_env', 'KOKORO_API_KEY')
    elif selected == 'openai-compatible':
        config.setdefault('base_url', setting('TTS_BASE_URL'))
        config.setdefault('api_key_env', 'TTS_API_KEY')
        if not config.get('base_url') or not config.get('model'):
            raise ValueError('openai-compatible requires speech.base_url and speech.model (or provider overrides).')
    else:
        config.setdefault('model', 'eleven_v4')
    if selected != 'elevenlabs':
        url = urlparse(config['base_url'])
        if url.username or url.password or url.query or url.fragment:
            raise ValueError('Speech base_url must not contain credentials, query parameters or fragments.')
        if url.scheme != 'https' and not (url.scheme == 'http' and url.hostname in ('localhost', '127.0.0.1', '::1')):
            raise ValueError('Use HTTPS for remote speech servers, or HTTP on localhost.')
    return config


def speech_plan(line, cast, config):
    provider = config['provider']
    voice = cast.get('voices', {}).get(provider)
    if not voice and provider == config.get('_original_provider', provider):
        voice = cast.get('voice')
    if not voice:
        raise ValueError(f'Missing cast voices.{provider}; voice IDs are not portable between providers.')
    legacy_model = cast.get('model') if provider == config.get('_original_provider', provider) else None
    model = cast.get('models', {}).get(provider) or legacy_model or config['model']
    if provider == 'elevenlabs':
        body = {'text': line['text'], 'model_id': model, 'voice_settings': {
            'stability': cast.get('stability', .45), 'similarity_boost': .85,
            'style': cast.get('style', .2), 'use_speaker_boost': True}}
        url = f'https://api.elevenlabs.io/v1/text-to-speech/{quote(voice, safe="")}?output_format=mp3_44100_128'
    else:
        text = line.get('spoken_text', line['text'])
        if 'spoken_text' not in line and config.get('strip_acting_tags', True):
            text = re.sub(r'\[[^\]]*\]', '', text).strip()
        if not text.strip():
            raise ValueError('Speech text is empty after removing acting tags.')
        body = {**config.get('options', {}), 'model': model, 'voice': voice, 'input': text,
                'response_format': 'mp3', 'speed': cast.get('speed', config.get('speed', 1.0))}
        url = config['base_url'].rstrip('/') + '/audio/speech'
    return {'provider': provider, 'url': url, 'body': body}


def preflight(plans):
    # Check all required credentials before any line is generated. Local/compatible
    # servers may run without authentication; no hosted-provider fallback is made.
    if any(plan['provider'] == 'elevenlabs' for plan in plans):
        credential('ELEVENLABS_API_KEY')


def synthesize(plan, config):
    if plan['provider'] == 'elevenlabs':
        headers = {'xi-api-key': credential('ELEVENLABS_API_KEY')}
    else:
        token = setting(config.get('api_key_env', 'TTS_API_KEY'))
        headers = {'Authorization': f'Bearer {token}'} if token else {}
    return request(plan['url'], plan['body'], headers, binary=True)


def sound_plan(line, spec, config, folder):
    if line.get('file'):
        source = (folder / line['file']).resolve()
        if not source.is_file():
            raise ValueError(f'Missing SFX file: {source}')
        return {'provider': 'file', 'file': str(source), 'sha256': hashlib.sha256(source.read_bytes()).hexdigest()}
    provider = spec.get('sound_effects', {}).get('provider')
    if provider is None:
        provider = 'elevenlabs' if config['provider'] == 'elevenlabs' else 'file'
    if provider != 'elevenlabs':
        raise ValueError('Kokoro/compatible speech cannot generate SFX. Set an SFX line file, or explicitly select sound_effects.provider=elevenlabs.')
    return {'provider': 'elevenlabs', 'url': 'https://api.elevenlabs.io/v1/sound-generation',
            'body': {'text': line['text'], 'duration_seconds': line.get('seconds', 1.5), 'prompt_influence': .6}}
