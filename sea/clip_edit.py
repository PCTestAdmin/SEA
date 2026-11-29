"""Bounded clip boundary review and explicitly authorized MP4 export."""
from __future__ import annotations
import math
import os
import re
import shutil
import tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from .engine import RATE, run, input_args, probe
from .video_understanding import source, source_revision, audio_samples, sample_frames
from .highlights import number, validate_sentences
from .acoustics import png

MAX_SECONDS=90
MAX_EXPORT_BYTES=100*1024**2
PAD_S=.25
BIN_S=.02
BIN=int(RATE*BIN_S)


def validate_range(start,end,duration):
    if not number(start) or not number(end) or not 0<=start<end<=duration or not .5<=end-start<=MAX_SECONDS:
        raise ValueError('Choose a clip of 0.5–90 seconds within the video.')


def quiet_bins(samples, origin):
    """Conservative digital low-level criterion, never a speech classifier."""
    result=[]
    for i in range(0,len(samples)-BIN+1,BIN):
        x=samples[i:i+BIN].astype(np.float64)
        if np.sqrt(np.mean(x*x))<.01 and np.max(np.abs(x))<.04:
            result.append((origin+i/RATE,origin+(i+BIN)/RATE))
    return result


def contiguous_padding(samples,origin,anchor,direction):
    """Use only observed, contiguous quiet bins adjacent to the supplied boundary."""
    actual_end=origin+len(samples)/RATE
    if direction=='before':
        # Only align to the actual decoded end; short decoding cannot fake quiet coverage.
        remainder=len(samples)%BIN
        samples=samples[remainder:]
        origin+=remainder/RATE
    quiet=quiet_bins(samples,origin)
    if not origin<=anchor<=actual_end:
        return 0.
    # A partial bin at the anchor is not measured as quiet; fail conservatively.
    if direction=='before':
        at=anchor
        for a,b in reversed(quiet):
            if a>=anchor or b>anchor+1e-8:
                continue
            # Do not bridge even one unobserved or active full bin.
            if at-b>1e-8:
                break
            at=a
        return min(PAD_S,max(0.,anchor-at))
    at=anchor
    for a,b in quiet:
        if b<=anchor or a<anchor-1e-8:
            continue
        if a-at>1e-8:
            break
        at=b
    return min(PAD_S,max(0.,at-anchor))


def refine(p,rev,meta,start,end,sentences=None):
    validate_range(start,end,meta['duration_s'])
    report={'requested_range_s':[start,end],'start_s':start,'end_s':end,
            'boundary_status':'no_audio_stream' if not meta['audio'] else 'speech_unverified',
            'padding_before_s':0.,'padding_after_s':0.}
    if sentences is not None:
        spans=validate_sentences(sentences,0,meta['duration_s'])
        first=next((i for i,s in enumerate(spans) if abs(s[0]-start)<=.00051),None)
        last=next((i for i,s in enumerate(spans) if abs(s[1]-end)<=.00051),None)
        if first is None or last is None or first>last or not spans[first][2] or not spans[last][3]:
            raise ValueError('Requested clip must start/end at supplied complete sentence candidates.')
        if any(spans[i][0]-spans[i-1][1]>3 for i in range(first+1,last+1)):
            raise ValueError('Transcript contains an undocumented gap greater than three seconds.')
        # Use original supplied timestamps; never move a cut inside a selected span.
        a,b=spans[first][0],spans[last][1]
        validate_range(a,b,meta['duration_s'])
        report.update(start_s=a,end_s=b,boundary_status='transcript_candidate',
                      opening_text=spans[first][4][:160],closing_text=spans[last][4][-160:])
        if meta['audio']:
            left=max(0.,a-PAD_S,spans[first-1][1] if first else 0.)
            right=min(meta['duration_s'],b+PAD_S,spans[last+1][0] if last+1<len(spans) else meta['duration_s'])
            before=after=0.
            # Failure is explicitly marked; never invent quiet audio or shift into a word.
            for direction,x,y,anchor in [('before',left,a,a),('after',b,right,b)]:
                if y-x<BIN_S:
                    continue
                try:
                    samples=audio_samples(p,x,y)
                    pad=contiguous_padding(samples,x,anchor,direction)
                    if direction=='before':
                        before=min(a-left,pad)
                    else:
                        after=min(right-b,pad)
                except (OSError,RuntimeError,ValueError) as exc:
                    report[direction+'_audio_check_error']=type(exc).__name__
            # Do not round a start forward or an end backward into the supplied sentence.
            room=MAX_SECONDS-(b-a)
            before=min(before,max(0.,room))
            after=min(after,max(0.,room-before))
            # Round padding down, rather than stepping beyond a verified neighbor.
            before=math.floor(before*1000+1e-8)/1000
            after=math.floor(after*1000+1e-8)/1000
            report.update(start_s=max(left,a-before),end_s=min(right,b+after),
                          padding_before_s=before,padding_after_s=after)
    if source_revision(p)!=rev:
        raise RuntimeError('Video changed during boundary review.')
    report['duration_s']=round(report['end_s']-report['start_s'],6)
    report['note']='Transcript flags and low-level bins are evidence, not proof of complete speech. Listen to both boundaries; source-relative times are not guaranteed native PTS.'
    return report


def hook_sheet(p,rev,start,end):
    """Review the opening three seconds; never pretend to score engagement."""
    stop=min(end,start+3.)
    frames=sample_frames(p,start,stop,4)
    n=len(frames)
    # First sample, largest consecutive change, and last; avoid duplicate indices.
    peak=max(range(1,n),key=lambda i:float(np.abs(frames[i].astype(np.int16)-frames[i-1]).mean()),default=0)
    chosen=sorted({0,peak,n-1})
    tile_w,tile_h=224,150
    sheet=Image.new('RGB',(tile_w*len(chosen),tile_h),'#102331')
    draw=ImageDraw.Draw(sheet)
    for j,i in enumerate(chosen):
        x=j*tile_w
        im=Image.fromarray(frames[i])
        im.thumbnail((tile_w,tile_h-24),Image.Resampling.LANCZOS)
        sheet.paste(im,(x+(tile_w-im.width)//2,24))
        draw.text((x+5,5),f'{start+i/4:.3f}s',fill='white')
    if source_revision(p)!=rev:
        raise RuntimeError('Video changed during hook review.')
    return {'range_s':[start,stop],'sampled_frames':n,'expected_samples':math.ceil((stop-start)*4),
            'selected_times_s':[round(start+i/4,3) for i in chosen],
            'sheet_pixels':sheet.width*sheet.height,
            'note':'First, maximum-change and last opening samples; approximate sample times, not semantic interest scores.'},png(np.asarray(sheet))


def preview(p,start,end,sentences=None,expected_revision=None):
    rev,meta=source(p,expected_revision)
    report=refine(p,rev,meta,start,end,sentences)
    hook,data=hook_sheet(p,rev,report['start_s'],report['end_s'])
    return {**report,'source_revision':rev,'hook':hook},data


def export_root():
    raw=os.environ.get('SEA_EXPORT_DIR','').strip()
    if not raw:
        raise ValueError('Export disabled; configure SEA_EXPORT_DIR.')
    root=Path(raw).expanduser()
    if not root.is_absolute():
        raise ValueError('SEA_EXPORT_DIR must be absolute.')
    root=root.resolve(strict=True)
    if not root.is_dir() or root==Path.home().resolve() or root==Path(root.anchor):
        raise ValueError('Use a dedicated existing export directory.')
    return root


def export(p,start,end,filename,expected_revision,confirm=False,speech_reviewed=False,layout='source',subject_box=None,reframe_plan_id=None):
    if confirm is not True:
        raise ValueError('Clip export requires explicit user approval and confirm=true.')
    if not isinstance(expected_revision,str) or not expected_revision:
        raise ValueError('Export requires the reviewed source_revision.')
    if not isinstance(filename,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,79}\.mp4',filename):
        raise ValueError('Choose a simple new MP4 filename, not a path.')
    if layout not in ('source','vertical_fit','vertical_track'):
        raise ValueError('Choose source, vertical_fit or vertical_track layout.')
    rev,meta=source(p,expected_revision)
    validate_range(start,end,meta['duration_s'])
    if meta['audio'] and speech_reviewed is not True:
        raise ValueError('Review actual audio at both cut boundaries before exporting.')
    root=export_root()
    dest=root/filename
    if dest.exists() or dest.is_symlink():
        raise FileExistsError('Export destination already exists.')
    vf=("scale=w='min(1280,iw)':h='min(1280,ih)':force_original_aspect_ratio=decrease:force_divisible_by=2,setsar=1"
        if layout=='source' else
        'scale=720:1280:force_original_aspect_ratio=decrease:force_divisible_by=2,pad=720:1280:(ow-iw)/2:(oh-ih)/2,setsar=1')
    if layout=='vertical_track':
        from .reframe import make_plan,filter_for
        if subject_box is None or not isinstance(reframe_plan_id,str):
            raise ValueError('Review a subject reframe preview and supply its plan_id before export.')
        plan,_,_=make_plan(p,start,end,subject_box,rev)
        if plan['plan_id']!=reframe_plan_id:
            raise ValueError('Reframe plan changed; review the new preview.')
        vf=filter_for(plan)
    elif subject_box is not None or reframe_plan_id is not None:
        raise ValueError('Subject and reframe plan are only for vertical_track.')
    with tempfile.TemporaryDirectory(prefix='.sea-clip-',dir=root) as tmp:
        output=Path(tmp)/'clip.mp4'
        # Re-encode rather than stream copy to avoid cutting only at keyframes.
        run('ffmpeg',['-hide_banner','-loglevel','error','-nostdin','-n','-max_alloc','134217728',
             '-threads','2','-ss',str(start),*input_args(p)[:-1],*(['-noautorotate'] if layout=='vertical_track' else []),'-i',str(p),
             '-t',str(end-start),'-map','0:v:0','-map','0:a:0?','-map_metadata','-1','-map_chapters','-1',
             '-filter_threads','1','-vf',vf,'-c:v','libx264','-preset','veryfast','-crf','23',
             '-maxrate','5M','-bufsize','10M','-pix_fmt','yuv420p','-threads','2',
             '-c:a','aac','-b:a','128k','-movflags','+faststart','-fs',str(MAX_EXPORT_BYTES),
             '-f','mp4',str(output)],1024,timeout=180)
        size=output.stat().st_size
        if not 0<size<MAX_EXPORT_BYTES:
            raise RuntimeError('Export reached its size limit.')
        measured=probe(output)
        actual=measured['duration_s']
        if not measured['video'] or (meta['audio'] and not measured['audio']) or actual is None or abs(actual-(end-start))>.5:
            raise RuntimeError('Export did not pass stream/duration verification.')
        if source_revision(p)!=rev:
            raise RuntimeError('Video changed during export.')
        # Exclusive create: never replace an existing file, including a racing writer.
        created=False
        try:
            with dest.open('xb') as out:
                created=True
                with output.open('rb') as inp:
                    shutil.copyfileobj(inp,out)
            if source_revision(p)!=rev:
                raise RuntimeError('Video changed before export completed.')
        except BaseException:
            if created:
                dest.unlink(missing_ok=True)
            raise
    return {'source_revision':rev,'output_path':str(dest),'requested_range_s':[start,end],
            'requested_duration_s':round(end-start,6),'actual_duration_s':actual,
            'duration_error_s':round(actual-(end-start),6),'file_bytes':size,'layout':layout,
            'reframe_plan_id':reframe_plan_id,'streams':measured['streams'],'speech_reviewed_by_host':speech_reviewed if meta['audio'] else None,
            'note':'Re-encoded MP4 with verified stream presence and duration; frame/audio timestamp quantization may remain. Host review is not automatic proof of sentence completeness. Vertical fit pads; vertical track uses sampled template tracking and may miss intervening motion.'}
