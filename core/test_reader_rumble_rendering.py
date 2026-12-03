"""Focused single-use runtime packaging and failure safeguards; no real network."""
import hashlib,json,struct,subprocess
from pathlib import Path
from unittest.mock import patch
from django.test import SimpleTestCase
from . import reader_rumble_rendering as service

PNG=bytes.fromhex('89504e470d0a1a0a')+b'\x00'*8+struct.pack('>II',1080,1350)
class Child:
    returncode=0;pid=12345
    def __init__(self,args,**kw):
        self.args=args;self.kw=kw;kw['stdout'].write(PNG);kw['stderr'].write(b'{"width":1080,"height":1350}\n')
    def communicate(self,raw=None,timeout=None):return None,None

class ReaderRumbleRenderingTests(SimpleTestCase):
    payload={'top':5,'rows':[{'rank':1,'display_name':'Synthetic','value':10}]}
    def render(self,**kwargs):return service.render_reader_rumble(self.payload,asset_directory='/tmp/synthetic',**kwargs)
    def test_success_runs_one_child_without_shell_or_application_secrets(self):
        with patch.object(service.subprocess,'Popen',side_effect=Child) as spawn:
            result=self.render()
        self.assertEqual(result.png,PNG);self.assertEqual(spawn.call_count,1)
        self.assertTrue(spawn.call_args.kwargs['start_new_session']);self.assertNotIn('shell',spawn.call_args.kwargs)
        self.assertEqual(set(spawn.call_args.kwargs['env']),{'PATH','NODE_PATH','NORTHBOUND_RUMBLE_RUNTIME','NORTHBOUND_RUMBLE_ASSETS'})
        self.assertIn('--max-old-space-size=96',spawn.call_args.args[0])
    def test_oversize_invalid_number_and_invalid_timeout_do_not_spawn(self):
        with patch.object(service.subprocess,'Popen') as spawn:
            for value in (0,-1,11,True):self.assertEqual(self.render(timeout=value).metadata['error'],'invalid_timeout')
            result=service.render_reader_rumble({'large':'x'*262145},asset_directory='/tmp');self.assertEqual(result.metadata['error'],'input_limit')
            result=service.render_reader_rumble({'value':float('nan')},asset_directory='/tmp');self.assertEqual(result.metadata['error'],'invalid_data')
            spawn.assert_not_called()
    def test_busy_does_not_start_extra_children(self):
        service._GATE.acquire()
        try:
            with patch.object(service.subprocess,'Popen') as spawn:
                self.assertEqual(self.render().metadata['error'],'renderer_busy');spawn.assert_not_called()
        finally:service._GATE.release()
    def test_missing_binary_fails_gracefully_and_releases_gate(self):
        with patch.object(service.subprocess,'Popen',side_effect=FileNotFoundError):self.assertIsNone(self.render().png)
        with patch.object(service.subprocess,'Popen',side_effect=Child):self.assertIsNotNone(self.render().png)
    def test_timeout_kills_process_group_and_cleans_up(self):
        child=type('TimeoutChild',(),{'pid':12345,'communicate':__import__('unittest.mock',fromlist=['Mock']).Mock(side_effect=[subprocess.TimeoutExpired('node',.01),(None,None)])})()
        with patch.object(service.subprocess,'Popen',return_value=child),patch.object(service.os,'killpg') as kill:
            result=self.render(timeout=.01)
        self.assertEqual(result.metadata['error'],'render_timeout');kill.assert_called_once_with(12345,service.signal.SIGKILL)
    def test_invalid_png_never_returns_image(self):
        def invalid(args,**kwargs):
            child=Child(args,**kwargs);kwargs['stdout'].seek(0);kwargs['stdout'].truncate();kwargs['stdout'].write(b'not png');return child
        with patch.object(service.subprocess,'Popen',side_effect=invalid):self.assertEqual(self.render().metadata['error'],'invalid_png')
    def test_native_failure_is_sanitized_for_text_fallback(self):
        def failed(args,**kwargs):
            child=Child(args,**kwargs);child.returncode=2;kwargs['stderr'].seek(0);kwargs['stderr'].truncate();kwargs['stderr'].write(b'{"error":"sensitive raw diagnostic"}');return child
        with patch.object(service.subprocess,'Popen',side_effect=failed):result=self.render()
        self.assertEqual(result.metadata,{'error':'render_failed','fallback':'formatted_text_message'})
    def test_pinned_manifest_and_font_licenses_match(self):
        directory=Path(__file__).resolve().parent.parent/'deploy/reader_rumble'
        manifest=json.loads((directory/'manifest.json').read_text())
        self.assertEqual(set(manifest['nodes']),{'x64','arm64'});self.assertEqual(manifest['canvas_version'],'1.2.1')
        self.assertEqual(set(manifest['fonts']),{'LiberationSans','Gelasio','NotoSansCJK','NotoColorEmoji'})
        for entry in manifest['fonts'].values():
            notice=(directory/'licenses'/entry['license_filename']).read_bytes()
            self.assertEqual(hashlib.sha256(notice).hexdigest(),entry['license_sha256']);self.assertIn(b'Open Font License',notice)
        self.assertNotIn('Arial.ttf',json.dumps(manifest));self.assertNotIn('Georgia.ttf',json.dumps(manifest))
