import contextlib
import io
import json
import math
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import provider_common as common
import speech_providers as speech
import video
import video_providers as vp
import voice
import check_setup


class SpeechTests(unittest.TestCase):
    def test_provider_model_beats_legacy_cast_model(self):
        config = speech.speech_config({})
        plan = speech.speech_plan({'text': 'Hello'}, {'voice': 'abc', 'model': 'old', 'models': {'elevenlabs': 'chosen'}}, config)
        self.assertEqual(plan['body']['model_id'], 'chosen')

    def test_provider_switch_requires_explicit_voice_mapping(self):
        config = speech.speech_config({}, 'kokoro')
        with self.assertRaisesRegex(ValueError, 'not portable'):
            speech.speech_plan({'text': 'Hello'}, {'voice': 'eleven-id'}, config)
        config = speech.speech_config({'speech': {'provider': 'kokoro'}})
        self.assertEqual(speech.speech_plan({'text': 'Hello'}, {'voice': 'af_heart'}, config)['body']['voice'], 'af_heart')

    def test_legacy_elevenlabs_payload(self):
        config = speech.speech_config({})
        plan = speech.speech_plan({'text': '[excited] Hello'}, {'voice': 'abc', 'stability': .3}, config)
        self.assertEqual(plan['body']['text'], '[excited] Hello')
        self.assertEqual(plan['body']['voice_settings']['stability'], .3)
        with patch.object(speech, 'credential', return_value='test'), patch.object(speech, 'request', return_value=b'mp3') as call:
            self.assertEqual(speech.synthesize(plan, config), b'mp3')
        self.assertEqual(call.call_args.args[2], {'xi-api-key': 'test'})

    def test_switch_drops_elevenlabs_settings_and_selects_kokoro_voice(self):
        spec = {'speech': {'provider': 'elevenlabs', 'model': 'eleven_v4', 'base_url': 'https://old.example/v1'}}
        config = speech.speech_config(spec, 'kokoro')
        plan = speech.speech_plan({'text': '[calm] Hello'}, {'voice': 'eleven-id', 'voices': {'kokoro': 'af_heart'}}, config)
        self.assertEqual(plan['body']['voice'], 'af_heart')
        self.assertEqual(plan['body']['input'], 'Hello')
        self.assertEqual(plan['body']['model'], 'kokoro')
        self.assertEqual(plan['url'], 'http://localhost:8880/v1/audio/speech')
        with patch.object(speech, 'setting', return_value=None), patch.object(speech, 'request', return_value=b'mp3') as call:
            speech.synthesize(plan, config)
        self.assertEqual(call.call_args.args[2], {})

    def test_compatible_spoken_text_and_custom_fields(self):
        config = speech.speech_config({'speech': {'provider': 'openai-compatible', 'base_url': 'http://localhost:8000/v1',
            'model': 'custom', 'options': {'instructions': 'Warm read', 'input': 'wrong'}}})
        plan = speech.speech_plan({'text': '[quiet] raw', 'spoken_text': 'exact [words]'}, {'voice': 'local'}, config)
        self.assertEqual(plan['body']['input'], 'exact [words]')
        self.assertEqual(plan['body']['instructions'], 'Warm read')
        with self.assertRaises(ValueError):
            speech.speech_config({'speech': {'provider': 'openai-compatible'}})

    def test_local_speech_never_silently_calls_paid_sfx(self):
        config = speech.speech_config({}, 'kokoro')
        with self.assertRaisesRegex(ValueError, 'cannot generate SFX'):
            speech.sound_plan({'text': 'scratch'}, {}, config, Path('.'))
        plan = speech.sound_plan({'text': 'scratch'}, {'sound_effects': {'provider': 'elevenlabs'}}, config, Path('.'))
        self.assertEqual(plan['provider'], 'elevenlabs')

    def test_preview_never_calls_service_or_writes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'lines.json').write_text(json.dumps({'cast': {'N': {'voice': 'abc'}}, 'lines': [{'who': 'N', 'text': 'hello'}]}))
            with patch.object(sys, 'argv', ['voice.py', tmp]), patch.object(voice, 'synthesize') as call, contextlib.redirect_stdout(io.StringIO()):
                voice.main()
            call.assert_not_called()
            self.assertEqual([p.name for p in root.iterdir()], ['lines.json'])

    def test_preflight_sfx_before_any_speech(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'lines.json').write_text(json.dumps({'speech': {'provider': 'kokoro'}, 'cast': {'N': {'voice': 'af_heart'}},
                'lines': [{'who': 'N', 'text': 'hello'}, {'who': 'SFX', 'text': 'scratch'}]}))
            with patch.object(sys, 'argv', ['voice.py', tmp, '--yes']), patch.object(voice, 'synthesize') as call:
                with self.assertRaises(ValueError):
                    voice.main()
            call.assert_not_called()
            self.assertFalse((root / 'lines').exists())

    def test_missing_tools_or_later_sfx_key_prevents_all_paid_calls(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            spec = {'speech': {'provider': 'kokoro'}, 'sound_effects': {'provider': 'elevenlabs'},
                    'cast': {'N': {'voice': 'af_heart'}}, 'lines': [{'who': 'N', 'text': 'hello'}, {'who': 'SFX', 'text': 'scratch'}]}
            (root / 'lines.json').write_text(json.dumps(spec))
            with patch.object(sys, 'argv', ['voice.py', tmp, '--yes']), patch.object(voice, 'synthesize') as call, contextlib.redirect_stdout(io.StringIO()):
                with patch.object(common.shutil, 'which', return_value=None), self.assertRaisesRegex(ValueError, 'Missing local tools'):
                    voice.main()
                with patch.object(common.shutil, 'which', return_value='/test/tool'), patch.object(common, 'setting', return_value=None), self.assertRaisesRegex(ValueError, 'ELEVENLABS_API_KEY'):
                    voice.main()
            call.assert_not_called()
            self.assertFalse((root / 'lines').exists())


class VideoTests(unittest.TestCase):
    def setUp(self):
        self.clip = {'name': 'shot', 'image': 'frame.png', 'prompt': 'Walk naturally.'}
        self.spec = {'provider': 'fal', 'model': 'kling/v4/image-to-video', 'resolution': '1080p', 'aspect_ratio': '9:16', 'duration': 5, 'clips': [self.clip]}

    def test_switch_changes_payload_and_billing_units(self):
        config = vp.video_config(self.spec, 'runway')
        plan = vp.plan_video(config, self.clip)
        with patch.object(vp, 'image_uri', return_value='data:image/jpeg;base64,abc'):
            body = vp.payload(plan, config, self.clip, Path('/tmp'))
        self.assertEqual(body['model'], 'gen4_turbo')
        self.assertEqual(body['ratio'], '720:1280')
        self.assertEqual(plan['estimate'], 25)
        self.assertNotIn('resolution', body)
        self.assertNotIn('image_url', body)

    def test_unsupported_runway_inputs_fail_before_submit(self):
        config = vp.video_config(self.spec, 'runway')
        for extra in ({'end': 'end.png'}, {'refs': ['other.png']}, {'duration': 3}):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                vp.plan_video(config, {**self.clip, **extra})
        with self.assertRaises(ValueError):
            vp.plan_video({**config, 'resolution': '1080p'}, self.clip)

    def test_fal_input_modes_and_prices(self):
        for clip, mode in [(self.clip, 'image-to-video'), ({'prompt': 'walk'}, 'text-to-video'),
                           ({'prompt': 'walk', 'refs': ['frame.png']}, 'reference-to-video')]:
            config = vp.video_config(self.spec)
            plan = vp.plan_video(config, clip)
            self.assertEqual(plan['model'], 'kling/v4/' + mode)
            self.assertAlmostEqual(plan['estimate'], 1.175)
            with patch.object(vp, 'image_uri', return_value='data:example'):
                body = vp.payload(plan, config, clip, Path('/tmp'))
            self.assertNotIn('generate_audio', body)
        config = vp.video_config({'model': 'fal-ai/kling-video/v2.5-turbo/pro/image-to-video'})
        plan = vp.plan_video(config, self.clip)
        with patch.object(vp, 'image_uri', return_value='data:example'):
            body = vp.payload(plan, config, self.clip, Path('/tmp'))
        self.assertEqual(body['duration'], '5')
        self.assertEqual(body['image_url'], 'data:example')
        with patch.object(vp, 'image_uri', return_value='data:end'):
            body = vp.payload(plan, config, {**self.clip, 'end': 'end.png'}, Path('/tmp'))
        self.assertEqual(body['tail_image_url'], 'data:end')
        self.assertNotIn('end_image_url', body)
        with self.assertRaisesRegex(ValueError, 'no generate_audio'):
            vp.plan_video({**vp.video_config(self.spec), 'generate_audio': False}, self.clip)

    def test_submit_and_failure_contracts(self):
        with patch.object(vp, 'api', return_value={'id': 'task-123'}) as call:
            job = vp.submit({'provider': 'runway'}, {'model': 'gen4_turbo'})
        self.assertEqual(job['status_url'], vp.RUNWAY + '/tasks/task-123')
        self.assertEqual(call.call_args.args[1], vp.RUNWAY + '/image_to_video')
        with patch.object(vp, 'api', return_value={'status': 'FAILED'}):
            with self.assertRaisesRegex(RuntimeError, 'no resubmission'):
                vp.poll({'provider': 'runway', **job})
        with self.assertRaises(ValueError):
            vp.api('fal', 'https://unrelated.example/status')

    def test_preview_requires_no_images_keys_network_or_writes(self):
        with tempfile.TemporaryDirectory() as tmp:
            spec = Path(tmp) / 'prompts.json'
            spec.write_text(json.dumps(self.spec))
            with patch.object(video, 'submit') as submit, patch.object(video, 'payload') as payload, contextlib.redirect_stdout(io.StringIO()):
                video.main([str(spec), 'shot', '--provider', 'runway'])
            submit.assert_not_called()
            payload.assert_not_called()
            self.assertEqual(len(list(Path(tmp).iterdir())), 1)

    def test_timeout_persists_job_and_resume_does_not_resubmit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            spec = root / 'prompts.json'
            spec.write_text(json.dumps(self.spec))
            with patch.object(video, 'preflight'), patch.object(video, 'payload', return_value={}), patch.object(video, 'submit', return_value={
                'request_id': 'id123', 'status_url': 'https://queue.fal.run/status', 'response_url': 'https://queue.fal.run/result'}) as submit, \
                patch.object(video, 'poll', return_value=('IN_PROGRESS', None)), patch.object(video.time, 'monotonic', side_effect=[0, 10]), contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaisesRegex(RuntimeError, 'resume'):
                    video.main([str(spec), 'shot', '--yes', '--timeout', '1'])
            self.assertEqual(submit.call_count, 1)
            self.assertEqual(json.loads((root / 'shot.json').read_text())['request_id'], 'id123')
            with patch.object(video, 'submit') as submit, patch.object(video, 'poll', return_value=('COMPLETED', 'https://assets.example/clip.mp4')), \
                 patch.object(video.urllib.request, 'urlopen', return_value=io.BytesIO(b'video bytes')), contextlib.redirect_stdout(io.StringIO()):
                video.main([str(spec), 'shot', '--resume'])
            submit.assert_not_called()
            self.assertEqual((root / 'shot.mp4').read_bytes(), b'video bytes')
            self.assertEqual(json.loads((root / 'shot.json').read_text())['status'], 'DOWNLOADED')
            with contextlib.redirect_stdout(io.StringIO()), self.assertRaisesRegex(ValueError, 'already exists'):
                video.main([str(spec), 'shot', '--yes'])

    def test_ambiguous_submit_keeps_intent(self):
        with tempfile.TemporaryDirectory() as tmp:
            spec = Path(tmp) / 'prompts.json'
            spec.write_text(json.dumps(self.spec))
            with patch.object(video, 'preflight'), patch.object(video, 'payload', return_value={}), patch.object(video, 'submit', side_effect=RuntimeError('lost response')), contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaises(RuntimeError):
                    video.main([str(spec), 'shot', '--yes'])
            self.assertEqual(json.loads((Path(tmp) / 'shot.json').read_text())['status'], 'SUBMITTING')

    def test_missing_key_does_not_leave_submission_intent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            spec = root / 'prompts.json'
            spec.write_text(json.dumps(self.spec))
            with patch.object(common, 'setting', return_value=None), patch.object(video, 'submit') as submit, contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaisesRegex(ValueError, 'FAL_KEY'):
                    video.main([str(spec), 'shot', '--yes'])
            submit.assert_not_called()
            self.assertFalse((root / 'shot.json').exists())

    def test_concurrent_job_reservation_prevents_second_submission(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            spec = root / 'prompts.json'
            spec.write_text(json.dumps(self.spec))
            def another_process_reserves(*args):
                (root / 'shot.json').write_text('{"status":"SUBMITTING"}')
                return {}
            with patch.object(video, 'preflight'), patch.object(video, 'payload', side_effect=another_process_reserves), \
                 patch.object(video, 'submit') as submit, contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaises(FileExistsError):
                    video.main([str(spec), 'shot', '--yes'])
            submit.assert_not_called()

    def test_resume_refreshes_expired_url_without_original_spec(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'shot.json').write_text(json.dumps({'provider': 'runway', 'status_url': vp.RUNWAY + '/tasks/id',
                'request_id': 'id', 'output_url': 'https://expired.example/video.mp4'}))
            with patch.object(video, 'submit') as submit, patch.object(video, 'poll', return_value=('SUCCEEDED', 'https://fresh.example/video.mp4')), \
                 patch.object(video.urllib.request, 'urlopen', return_value=io.BytesIO(b'video')) as download, contextlib.redirect_stdout(io.StringIO()):
                video.main([str(root / 'removed-prompts.json'), 'shot', '--resume'])
            submit.assert_not_called()
            self.assertEqual(download.call_args.args[0], 'https://fresh.example/video.mp4')

    def test_edit_endpoint_is_not_silently_rerouted(self):
        config = vp.video_config({**self.spec, 'model': 'kling/v4/video-to-video/edit'})
        with self.assertRaisesRegex(ValueError, 'editing'):
            vp.plan_video(config, self.clip)


@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'ffmpeg and ffprobe required')
class AudioPipelineTests(unittest.TestCase):
    def test_local_response_to_timing_and_provider_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sample = root / 'sample.wav'
            with wave.open(str(sample), 'wb') as wav:
                wav.setparams((1, 2, 24000, 0, 'NONE', 'not compressed'))
                wav.writeframes(b''.join(struct.pack('<h', int(5000 * math.sin(2 * math.pi * 440 * n / 24000))) for n in range(12000)))
            encoded = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(sample), '-f', 'mp3', '-'], timeout=15)
            spec = {'speech': {'provider': 'kokoro'}, 'cast': {'N': {'voices': {'kokoro': 'af_heart', 'elevenlabs': 'id'}}},
                    'lines': [{'who': 'N', 'text': 'Hello', 'gap': -.1}, {'who': 'SFX', 'file': 'sample.wav', 'text': 'tone'}]}
            (root / 'lines.json').write_text(json.dumps(spec))
            with patch.object(sys, 'argv', ['voice.py', tmp, '--yes']), patch.object(voice, 'synthesize', return_value=encoded) as call, contextlib.redirect_stdout(io.StringIO()):
                voice.main()
                voice.main()
            self.assertEqual(call.call_count, 1)
            before = {str(p.relative_to(root)): (p.read_bytes(), p.stat().st_mtime_ns) for p in root.rglob('*') if p.is_file()}
            with patch.object(sys, 'argv', ['voice.py', tmp]), patch.object(voice, 'synthesize') as call, contextlib.redirect_stdout(io.StringIO()):
                voice.main()
            call.assert_not_called()
            after = {str(p.relative_to(root)): (p.read_bytes(), p.stat().st_mtime_ns) for p in root.rglob('*') if p.is_file()}
            self.assertEqual(before, after, 'Preview of cached takes must not rebuild files')
            timing = json.loads((root / 'timing.json').read_text())
            self.assertEqual(len(timing['lines']), 2)
            self.assertGreater(voice.duration(root / 'rough.mp3'), 1)
            self.assertLess(timing['lines'][1]['start'], timing['lines'][0]['end'])
            with patch.object(sys, 'argv', ['voice.py', tmp, '--provider', 'elevenlabs', '--yes']), patch.object(voice, 'synthesize') as call:
                with self.assertRaisesRegex(ValueError, 'different text/provider'):
                    voice.main()
            call.assert_not_called()


class SetupTests(unittest.TestCase):
    def test_connected_route_does_not_require_api_key(self):
        with patch.object(check_setup, 'require_binaries'), patch.object(check_setup, 'setting', return_value=None) as setting, contextlib.redirect_stdout(io.StringIO()):
            self.assertTrue(check_setup.check(video='runway', transport='connected'))
        setting.assert_not_called()

    def test_api_route_requires_only_selected_provider_key(self):
        with patch.object(check_setup, 'require_binaries'), patch.object(check_setup, 'setting', return_value=None) as setting, contextlib.redirect_stdout(io.StringIO()):
            self.assertFalse(check_setup.check(video='fal', transport='api'))
        setting.assert_called_once_with('FAL_KEY')


if __name__ == '__main__':
    unittest.main()
