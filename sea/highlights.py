"""Evidence-based short clip proposals, not a virality prediction model."""
from __future__ import annotations
import math
import re
from .engine import RATE
from .video_understanding import source, source_revision, audio_samples, local_dir
from .video_session import incomplete, audio_gaps

MAX_SENTENCES=512
MAX_WORDS=1200
MAX_TRANSCRIPT_SECONDS=90
TERMINAL=re.compile(r'[.!?…]+["”’»\)\]]*$')


def number(x):
    return type(x) in (int,float) and math.isfinite(x)


def sentence_rows(words, start, end):
    """Group timestamped ASR words at punctuation; edge fragments stay unverified."""
    result=[]
    group=[]
    known_start=start==0
    previous=start
    for word in words:
        a,b,text=word
        if not number(a) or not number(b) or not start<=a<b<=end or a<previous-.05 or not isinstance(text,str):
            raise ValueError('Invalid or unordered speech word timestamps.')
        previous=b
        group.append((a,b,text))
        if TERMINAL.search(text.strip()):
            result.append({'start_s':round(group[0][0],3),'end_s':round(b,3),
                           'text':''.join(w[2] for w in group).strip()[:1000],
                           'complete_start':known_start,'complete_end':True})
            group=[]
            known_start=True
    if group:
        result.append({'start_s':round(group[0][0],3),'end_s':round(group[-1][1],3),
                       'text':''.join(w[2] for w in group).strip()[:1000],
                       'complete_start':known_start,'complete_end':False})
    return result


def transcribe_words(samples,start):
    # Optional existing speech dependency; never download weights or invoke a vision model.
    from faster_whisper import WhisperModel
    model=WhisperModel(str(local_dir('SEA_SPEECH_MODEL_DIR')),device='cpu',
                       compute_type='int8',local_files_only=True)
    segments,info=model.transcribe(samples,beam_size=3,vad_filter=True,
                                   word_timestamps=True,condition_on_previous_text=False)
    words=[]
    for segment in segments:
        for w in segment.words or []:
            a,b=float(w.start),float(w.end)
            if math.isfinite(a) and math.isfinite(b) and 0<=a<b<=len(samples)/RATE+.001:
                words.append((start+a,min(start+len(samples)/RATE,start+b),str(w.word)))
            else:
                raise ValueError('Speech provider returned an invalid timestamp.')
            if len(words)>MAX_WORDS:
                raise ValueError('Too many words; request a shorter transcription window.')
    return words,info.language


def transcript(p,revision,start,end):
    if not number(start) or not number(end) or not 0<=start<end or end-start>MAX_TRANSCRIPT_SECONDS:
        raise ValueError('Choose a positive transcription range of at most 90 seconds.')
    rev,meta=source(p,revision)
    if end>meta['duration_s']:
        raise ValueError('Transcription extends beyond source duration.')
    if not meta['audio']:
        return {'source_revision':rev,'range_s':[start,end],'status':'no_audio_stream','sentences':[]}
    try:
        samples=audio_samples(p,start,end)
        actual_end=start+len(samples)/RATE
        words,language=transcribe_words(samples,start)
    except (ImportError,ValueError,RuntimeError,OSError) as exc:
        return {'source_revision':rev,'range_s':[start,end],'status':'unavailable_or_failed',
                'error':type(exc).__name__,'sentences':[],
                'note':'Configure optional local Faster-Whisper weights or supply host-verified timestamped sentences. No sentence safety is inferred.'}
    if source_revision(p)!=rev:
        raise RuntimeError('Source changed during speech analysis.')
    rows=sentence_rows(words,start,min(end,actual_end))
    # Keep the response bounded; callers can request shorter overlapping windows.
    if len(rows)>80 or sum(len(r['text']) for r in rows)>10000:
        raise ValueError('Transcript exceeds response limit; use a shorter window.')
    return {'source_revision':rev,'range_s':[start,end],'decoded_end_s':round(actual_end,3),
            'status':'transcribed_candidates','language':language,'sentences':rows,
            'note':'ASR word times and punctuation are approximate. Edge fragments are marked; punctuation is not proof of a complete thought. Verify actual speech before final editing.'}


def validate_sentences(sentences,lo,hi):
    if not isinstance(sentences,list) or not 1<=len(sentences)<=MAX_SENTENCES:
        raise ValueError('Supply 1–512 ordered timestamped sentence spans.')
    result=[]
    prev=lo
    for row in sentences:
        if not isinstance(row,dict):
            raise ValueError('Invalid sentence span.')
        a,b=row.get('start_s'),row.get('end_s')
        cs,ce=row.get('complete_start'),row.get('complete_end')
        text=row.get('text','')
        if (not number(a) or not number(b) or not lo<=a<b<=hi or a<prev
                or type(cs) is not bool or type(ce) is not bool or not isinstance(text,str)
                or len(text)>1000):
            raise ValueError('Invalid, overlapping or out-of-range sentence span.')
        result.append((a,b,cs,ce,text))
        prev=b
    return result


def rank(rows,segment,fps,duration,sentences=None,min_seconds=12,max_seconds=45,limit=5):
    """Rank signal-rich windows, with candidate boundaries from supplied speech spans."""
    if (not number(min_seconds) or not number(max_seconds)
            or not 2<=min_seconds<=max_seconds<=90 or type(limit) is not int or not 1<=limit<=8):
        raise ValueError('Choose 2–90 second clip bounds and 1–8 candidates.')
    if not rows:
        raise ValueError('Scan video segments before ranking highlights.')
    lo=rows[0]['i']*segment
    hi=rows[-1]['end_s']
    if any(row['i']!=rows[0]['i']+i for i,row in enumerate(rows)):
        raise ValueError('Expected contiguous scanned segment rows.')
    no_audio=all(r['a']=='not_present' for r in rows)
    spans=validate_sentences(sentences,lo,hi) if sentences is not None else None
    windows=[]
    if spans is not None:
        # Never use partial edge fragments as clip boundaries; keep intervening
        # supplied spans and avoid jumping over large undocumented transcript gaps.
        for i,(a,_,cs,_,_) in enumerate(spans):
            if not cs:
                continue
            for j in range(i,len(spans)):
                _,b,_,ce,_=spans[j]
                if j>i and spans[j][0]-spans[j-1][1]>3:
                    break
                if b-a>max_seconds:
                    break
                if ce and b-a>=min_seconds:
                    windows.append((a,b,'transcript_candidate',i,j))
    else:
        if hi-lo>=min_seconds:
            length=min(max_seconds,max(min_seconds,25),hi-lo)
            anchors={lo,hi-length}
            for row in rows:
                a=row['i']*segment
                ticks=row.get('cuts',[])
                if 'peak' in row:
                    ticks=ticks+[row['peak'][0]]
                for t in [a,*[a+k/fps for k in ticks]]:
                    anchors.add(max(lo,min(hi-length,t-length*.35)))
            windows=[(a,a+length,'no_audio_stream' if no_audio else 'speech_unverified',None,None)
                     for a in sorted(anchors)]
    # Precompute compact per-segment evidence; only measured overlap is scored.
    events=[]
    for r in rows:
        a=r['i']*segment
        cuts=[a+t/fps for t in r.get('cuts',[])]
        peak=r.get('peak')
        events.append((r,a,r['end_s'],cuts, None if peak is None else (a+peak[0]/fps,peak[1])))
    ranked=[]
    for a,b,boundary,i,j in windows:
        cut_times=[]
        peak_changes=[]
        active=observed=0.
        visual_unknown=0.
        bad=0
        for r,x,y,cuts,peak in events:
            if y<=a:
                continue
            if x>=b:
                break
            overlap=min(b,y)-max(a,x)
            if r['v']!='sampled':
                visual_unknown+=overlap
            if incomplete(r) or audio_gaps(r,segment):
                bad+=1
            cut_times.extend(t for t in cuts if a<=t<b)
            if peak and a<=peak[0]<b:
                peak_changes.append(peak)
            def seconds(ranges):
                return sum(max(0,min(b,x+v/1000)-max(a,x+u/1000)) for u,v in ranges)
            obs=seconds(r.get('observed_ms',[]))
            observed+=obs
            active+=max(0,obs-seconds(r.get('low_ms',[])))
        if visual_unknown>=b-a-.001:
            continue
        peak=max(peak_changes,key=lambda q:(q[1],-q[0]),default=(a,0.))
        # Transparent activity proxy, deliberately not a probability or semantic judgment.
        cut_density=min(1.,len(cut_times)*5/(b-a))
        audio_activity=active/(b-a)
        score=.45*peak[1]+.35*cut_density+.20*audio_activity-.5*visual_unknown/(b-a)
        review=sorted({round(a,3),round(min(b-.001,peak[0]),3),*[round(t,3) for t in cut_times[:3]]})
        item={'start_s':round(a,3),'end_s':round(b,3),'duration_s':round(b-a,3),
              'boundary_status':boundary,'activity_score':round(score,5),
              'visual_cut_count':len(cut_times),'peak_changed_fraction':peak[1],
              'review_times_s':review,'observed_audio_s':round(observed,3),
              'active_audio_s':round(active,3),'unknown_visual_s':round(visual_unknown,3),
              'segments_with_measurement_issues':bad}
        if spans is not None:
            item['sentence_index_range']=[i,j+1]
            item['opening_text']=spans[i][4][:160]
            item['closing_text']=spans[j][4][-160:]
        ranked.append(item)
    ranked.sort(key=lambda r:(-r['activity_score'],r['segments_with_measurement_issues'],r['start_s'],r['end_s']))
    selected=[]
    for item in ranked:
        a,b=item['start_s'],item['end_s']
        if any(max(0,min(b,r['end_s'])-max(a,r['start_s']))/
               min(b-a,r['end_s']-r['start_s'])>.65 for r in selected):
            continue
        selected.append(item)
        if len(selected)==limit:
            break
    return {'scanned_range_s':[lo,hi],'whole_video_scanned':lo==0 and hi==duration,
            'candidate_count':len(ranked),'candidates':selected,
            'note':'Activity ranking only, not viral probability. Host must judge hook, meaning, payoff and visuals. Transcript candidates require listening verification; speech_unverified windows are not final cuts. No result guarantees frame-exact edit or complete sentences.'}
