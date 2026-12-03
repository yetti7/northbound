"""Bounded single-use PNG rendering; callers supply already-authorized data/assets.

No public route or delivery policy is added here. A failed render returns metadata
for the approved eventual formatted-text fallback; no message is sent.
"""
import json,os,signal,subprocess,tempfile,threading
from dataclasses import dataclass
from pathlib import Path

RUNTIME=Path('/opt/northbound/reader-rumble')
_GATE=threading.BoundedSemaphore(1)

@dataclass(frozen=True)
class RenderResult:
    png:bytes|None
    metadata:dict


def failure(reason):return RenderResult(None,{'error':reason,'fallback':'formatted_text_message'})


def render_reader_rumble(payload,*,asset_directory,timeout=10,runtime=RUNTIME):
    if not isinstance(timeout,(int,float)) or isinstance(timeout,bool) or not 0<timeout<=10:return failure('invalid_timeout')
    try:raw=json.dumps(payload,allow_nan=False).encode()
    except (ValueError,TypeError):return failure('invalid_data')
    if len(raw)>262144:return failure('input_limit')
    if not _GATE.acquire(blocking=False):return failure('renderer_busy')
    try:
        runtime=Path(runtime)
        env={'PATH':'/usr/bin:/bin','NODE_PATH':str(runtime/'node_modules'),
            'NORTHBOUND_RUMBLE_RUNTIME':str(runtime),'NORTHBOUND_RUMBLE_ASSETS':str(Path(asset_directory).resolve())}
        with tempfile.TemporaryFile() as output,tempfile.TemporaryFile() as diagnostic:
            child=subprocess.Popen([str(runtime/'node'),'--max-old-space-size=96',str(Path(__file__).with_name('reader_rumble_renderer.cjs'))],
                stdin=subprocess.PIPE,stdout=output,stderr=diagnostic,env=env,start_new_session=True)
            try:child.communicate(raw,timeout=timeout)
            except subprocess.TimeoutExpired:
                try:os.killpg(child.pid,signal.SIGKILL)
                except ProcessLookupError:pass
                child.communicate();return failure('render_timeout')
            output.seek(0,2)
            if output.tell()>8388608:return failure('output_limit')
            diagnostic.seek(0,2);size=diagnostic.tell();diagnostic.seek(max(0,size-16384))
            try:metadata=json.loads(diagnostic.read().decode().splitlines()[-1])
            except (ValueError,IndexError,UnicodeDecodeError):return failure('render_failed')
            if child.returncode:return failure(metadata.get('error','render_failed') if metadata.get('error') in
                {'input_limit','invalid_data','empty_roster','output_limit','fonts_unavailable'} else 'render_failed')
            output.seek(0);png=output.read()
            if png[:8]!=bytes.fromhex('89504e470d0a1a0a') or len(png)<24 or int.from_bytes(png[16:20],'big')!=1080 or int.from_bytes(png[20:24],'big')!=1350:
                return failure('invalid_png')
            return RenderResult(png,metadata)
    except (OSError,ValueError):return failure('render_failed')
    finally:_GATE.release()
