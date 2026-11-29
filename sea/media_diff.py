"""Aligned, bounded audiovisual comparisons for agent-led regression review."""
from __future__ import annotations
import math
import numpy as np
from PIL import Image, ImageDraw
from .engine import probe, RATE
from .video_understanding import source_revision, sample_frames, audio_samples
from .images import compare_pixels
from .screen_debug import difference
from .acoustics import png
from .highlights import number

PAGE_SECONDS=12
MAX_DURATION=86400
AUDIO_BIN=RATE//2


def metadata(p,expected):
    rev=source_revision(p)
    if expected is not None and expected!=rev:
        raise ValueError('Source revision changed; restart comparison.')
    meta=probe(p)
    if rev!=source_revision(p):
        raise RuntimeError('Source changed during metadata read.')
    if not number(meta['duration_s']) or not 0<meta['duration_s']<=MAX_DURATION or not (meta['video'] or meta['audio']):
        raise ValueError('Expected known media duration up to 24 hours.')
    return rev,meta


def runs(indices):
    result=[]
    for i in indices:
        if result and result[-1][1]==i:
            result[-1][1]=i+1
        else:
            result.append([i,i+1])
    return result


def visual_compare(a,b,expected,threshold):
    n=min(len(a),len(b),expected)
    events=[]
    peak=None
    for i in range(n):
        fraction,box=difference(a[i],b[i])
        if peak is None or fraction>peak['changed_fraction']:
            peak={'tick':i,'changed_fraction':fraction,'box':box}
        if fraction>=threshold:
            events.append(i)
    if peak is not None:
        peak['changed_fraction']=round(peak['changed_fraction'],6)
    return {'status':'sampled' if n==expected else 'partial',
            'samples_a':len(a),'samples_b':len(b),'paired_samples':n,'expected_samples':expected,
            'changed_sample_count':len(events),'changed_tick_ranges':runs(events),
            'unknown_tick_ranges':[[n,expected]] if n<expected else [],
            'peak':peak}


def rms(a):
    x=a.astype(np.float64)
    return float(np.sqrt(np.mean(x*x)))


def audio_compare(a,b,seconds,threshold):
    expected=math.ceil(seconds*RATE)
    available=min(len(a),len(b),expected)
    count=math.ceil(expected/AUDIO_BIN)
    changes=[]
    unknown=[]
    peak=None
    paired=0
    for i in range(count):
        lo=i*AUDIO_BIN
        hi=min(expected,lo+AUDIO_BIN)
        if hi>available:
            unknown.append(i)
            continue
        paired+=1
        x,y=a[lo:hi],b[lo:hi]
        level_a,level_b=rms(x),rms(y)
        delta=abs(level_a-level_b)
        waveform=rms(x.astype(np.float64)-y)
        if delta>=threshold:
            changes.append(i)
        if peak is None or delta>peak['level_delta']:
            peak={'bin':i,'rms_a':level_a,'rms_b':level_b,'level_delta':delta,'waveform_difference_rms':waveform}
    if peak is not None:
        peak={k:round(v,6) if k!='bin' else v for k,v in peak.items()}
    return {'status':'measured' if not unknown else 'partial',
            'expected_bins':count,'paired_bins':paired,
            'decoded_seconds_a':round(min(len(a),expected)/RATE,4),
            'decoded_seconds_b':round(min(len(b),expected)/RATE,4),
            'changed_bin_count':len(changes),'changed_bin_ranges':runs(changes),
            'unknown_bin_ranges':runs(unknown),'peak_level_difference':peak}


def stream_status(a,b,key):
    return 'both_present' if a[key] and b[key] else 'not_present' if not a[key] and not b[key] else 'stream_mismatch'


def compare(p,q,cursor=0,start_a=0.,start_b=0.,sample_fps=2,
            visual_threshold=.005,audio_threshold=.015,expected_a=None,expected_b=None,
            sample_index=None):
    if (type(cursor) is not int or cursor<0 or not number(start_a) or not number(start_b)
            or min(start_a,start_b)<0 or type(sample_fps) is not int or sample_fps not in (1,2,4)
            or not number(visual_threshold) or not .001<=visual_threshold<=1
            or not number(audio_threshold) or not .001<=audio_threshold<=1
            or (sample_index is not None and (type(sample_index) is not int or sample_index<0))):
        raise ValueError('Invalid diff settings; offsets >=0, fps 1/2/4, thresholds 0.001–1.')
    ra,ma=metadata(p,expected_a)
    rb,mb=metadata(q,expected_b)
    tail_a=ma['duration_s']-start_a
    tail_b=mb['duration_s']-start_b
    overlap=min(tail_a,tail_b)
    if overlap<=0 or cursor>=math.ceil(overlap/PAGE_SECONDS):
        raise ValueError('No comparable time range at this cursor.')
    at=cursor*PAGE_SECONDS
    stop=min(overlap,at+PAGE_SECONDS)
    length=stop-at
    a,b=start_a+at,start_b+at
    result={'source_revision_a':ra,'source_revision_b':rb,
            'duration_a_s':ma['duration_s'],'duration_b_s':mb['duration_s'],
            'offsets_s':[start_a,start_b],'comparison_range_s':[at,stop],
            'source_range_a_s':[a,start_a+stop],'source_range_b_s':[b,start_b+stop],
            'unpaired_tail_a_s':round(max(0,tail_a-overlap),6),
            'unpaired_tail_b_s':round(max(0,tail_b-overlap),6),
            'cursor':cursor,'next_cursor':cursor+1 if stop<overlap else None,
            'fps':sample_fps,'visual_threshold':visual_threshold,'audio_threshold':audio_threshold,
            'visual':{'status':stream_status(ma,mb,'video')},
            'audio':{'status':stream_status(ma,mb,'audio')}}
    sheet=None
    if ma['video'] and mb['video']:
        expected=math.ceil(length*sample_fps)
        frames={}
        errors={}
        for key,path,t in [('a',p,a),('b',q,b)]:
            try:
                frames[key]=sample_frames(path,t,t+length,sample_fps)
            except (ValueError,RuntimeError,OSError) as exc:
                errors[key]=type(exc).__name__
        if errors:
            result['visual']={'status':'unavailable_or_failed','errors':errors,
                              'expected_samples':expected,'paired_samples':0,'unknown_tick_ranges':[[0,expected]]}
        else:
            x,y=frames['a'],frames['b']
            result['visual']=visual_compare(x,y,expected,visual_threshold)
            if sample_index is not None:
                if sample_index>=min(len(x),len(y),expected):
                    raise ValueError('Requested sample pair is unavailable.')
                i=sample_index
                report,overlay=compare_pixels(x[i],y[i],24)
                result['review']={'sample_index':i,'time_a_s':round(a+i/sample_fps,3),
                                  'time_b_s':round(b+i/sample_fps,3),
                                  'changed_fraction':report['changed_pixel_fraction'],
                                  'box':report['change_box']}
                w,h=448,252
                im=Image.new('RGB',(w*3,h+26),'#102331')
                draw=ImageDraw.Draw(im)
                for k,(frame,label) in enumerate([(x[i],f'A {a+i/sample_fps:.3f}s'),
                                                    (y[i],f'B {b+i/sample_fps:.3f}s'),
                                                    (overlay,'Changed pixels')]):
                    im.paste(Image.fromarray(frame),(k*w,26))
                    draw.text((k*w+8,7),label,fill='white')
                sheet=png(np.asarray(im))
    if sample_index is not None and sheet is None:
        raise ValueError('Review needs an available pair of video samples.')
    if ma['audio'] and mb['audio']:
        samples={}
        errors={}
        for key,path,t in [('a',p,a),('b',q,b)]:
            try:
                samples[key]=audio_samples(path,t,t+length)
            except (ValueError,RuntimeError,OSError) as exc:
                errors[key]=type(exc).__name__
        if errors:
            result['audio']={'status':'unavailable_or_failed','errors':errors,
                             'expected_bins':math.ceil(length*2),'paired_bins':0}
        else:
            result['audio']=audio_compare(samples['a'],samples['b'],length,audio_threshold)
    if source_revision(p)!=ra or source_revision(q)!=rb:
        raise RuntimeError('Source changed during comparison.')
    result['note']='Explicit time offsets only; no automatic alignment. Visual ranges are half-open sample ticks relative to this page, /fps; boxes include letterboxing. Audio ranges are half-open 0.5s bin indices; RMS level differences are not semantic or spectral equivalence. Waveform difference is timing/phase sensitive. Missing streams, unpaired tails and unknown samples are not equality. Inspect actual evidence before claiming a regression.'
    return result,sheet
