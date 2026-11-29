"""Clip-relative SRT captions from timestamped speech evidence; no invented timings."""
from __future__ import annotations
import math
import re
import textwrap
import unicodedata
from .clip_edit import validate_range, export_root
from .highlights import validate_sentences
from .video_understanding import source, source_revision

MAX_CUES=80
MAX_BYTES=24*1024


def timestamp(ms):
    seconds, millis=divmod(ms,1000)
    minutes, seconds=divmod(seconds,60)
    hours, minutes=divmod(minutes,60)
    return f'{hours:02d}:{minutes:02d}:{seconds:02d},{millis:03d}'


def build_srt(spans,start,end):
    """Use whole supplied spans only; never cut or interpolate speech text."""
    cues=[]
    for a,b,cs,ce,text in spans:
        if b<=start or a>=end:
            continue
        if a<start or b>end or not cs or not ce:
            raise ValueError('A caption crosses a clip boundary or is an incomplete speech span; review the transcript.')
        if '-->' in text:
            raise ValueError('Caption contains an SRT timing separator.')
        # Keep plain text; strip formatting/control characters, never accept raw SRT markup.
        plain=' '.join(''.join(' ' if unicodedata.category(c).startswith('C') or c in '<>{}' else c
                               for c in text).split())
        if not plain:
            raise ValueError('Caption text is empty.')
        if '-->' in plain:
            raise ValueError('Caption contains an SRT timing separator.')
        lo=max(0,round((a-start)*1000))
        hi=min(math.floor((end-start)*1000+1e-8),round((b-start)*1000))
        if hi<=lo:
            raise ValueError('Caption too short at millisecond precision.')
        lines=textwrap.wrap(plain,width=42,break_long_words=False,break_on_hyphens=False)
        cues.append({'start_ms':lo,'end_ms':hi,'text':'\n'.join(lines),
                     'review':len(lines)>2 or any(len(line)>42 for line in lines) or len(plain)/((hi-lo)/1000)>20})
        if len(cues)>MAX_CUES:
            raise ValueError('Too many captions; select a shorter clip.')
    if not cues:
        raise ValueError('No complete speech spans within the clip.')
    srt='\n\n'.join(f"{i}\n{timestamp(c['start_ms'])} --> {timestamp(c['end_ms'])}\n{c['text']}"
                     for i,c in enumerate(cues,1))+'\n'
    if len(srt.encode('utf-8'))>MAX_BYTES:
        raise ValueError('Caption output exceeds 24 KiB.')
    return cues,srt


def captions(p,start,end,sentences,expected_revision=None,filename=None,
             confirm=False,speech_reviewed=False):
    rev,meta=source(p,expected_revision)
    validate_range(start,end,meta['duration_s'])
    if not meta['audio']:
        raise ValueError('No audio stream; speech captions are not available.')
    spans=validate_sentences(sentences,0,meta['duration_s'])
    cues,srt=build_srt(spans,start,end)
    if source_revision(p)!=rev:
        raise RuntimeError('Video changed during caption review.')
    result={'source_revision':rev,'clip_range_s':[start,end],'cue_count':len(cues),
            'review_cue_indices':[i for i,c in enumerate(cues,1) if c['review']],
            'timing_basis':'Clip-relative milliseconds from supplied source-relative speech spans.',
            'note':'Review speech accuracy, missing speech and reading speed. Long cues are flagged, not split using invented word times.'}
    if filename is None:
        return {**result,'status':'preview','srt':srt}
    if confirm is not True or speech_reviewed is not True or expected_revision!=rev:
        raise ValueError('Caption export requires reviewed speech, source revision and explicit user approval.')
    if not isinstance(filename,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,79}\.srt',filename):
        raise ValueError('Choose a simple new SRT filename, not a path.')
    dest=export_root()/filename
    if dest.exists() or dest.is_symlink():
        raise FileExistsError('Caption destination already exists.')
    created=False
    try:
        with dest.open('xb') as out:
            created=True
            out.write(srt.encode('utf-8'))
        if source_revision(p)!=rev:
            raise RuntimeError('Video changed before caption export completed.')
    except BaseException:
        if created:
            dest.unlink(missing_ok=True)
        raise
    return {**result,'status':'exported','output_path':str(dest),'file_bytes':len(srt.encode('utf-8'))}
