"""Bounded, in-process video investigation sessions; no raw media or disk writes."""
from __future__ import annotations
from dataclasses import dataclass, field
from copy import deepcopy
from secrets import token_hex
from threading import RLock
from time import monotonic
from .engine import resolve_media
from .video_understanding import source, source_revision, plan_page
from .compact_video import overview, encode

MAX_SESSIONS=4
MAX_ROWS=512
MAX_ROW_BYTES=512*1024
TTL_S=900
QUERIES=('cuts','review','audio','gaps','all')


@dataclass
class Session:
    id: str
    path: str
    revision: str
    duration: float
    total: int
    segment: int
    fps: int
    start: int
    touched: float
    rows: list=field(default_factory=list)
    row_bytes: int=0

    @property
    def end(self):
        return self.start+len(self.rows)


def audio_gaps(row,segment):
    if row['a']=='not_present':
        return []
    length=round((row['end_s']-row['i']*segment)*1000)
    gaps=[]
    at=0
    for a,b in row.get('observed_ms',[]):
        if a>at:
            gaps.append([at,a])
        at=max(at,b)
    if at<length:
        gaps.append([at,length])
    return gaps


def incomplete(row):
    return (row['v']!='sampled' or row['a'] not in ('measured','not_present')
            or row['boundary'] not in ('observed','start_of_video'))


def project(row,s,kind):
    a=row['i']*s.segment
    out={'i':row['i'],'start_s':a,'end_s':row['end_s']}
    def times(ticks):
        return [round(a+t/s.fps,3) for t in ticks]
    if kind=='cuts':
        if not row.get('cuts'):
            return None
        out['cut_times_s']=times(row['cuts'])
    elif kind=='review':
        if not row.get('review'):
            return None
        out['review_times_s']=times(row['review'])
        if 'peak' in row:
            out['peak_change']=[times([row['peak'][0]])[0],row['peak'][1]]
    elif kind=='audio':
        out.update(audio_status=row['a'],observed_ms=row.get('observed_ms',[]),
                   low_ms=row.get('low_ms',[]),freq_hz=row.get('freq_hz',[]))
    elif kind=='gaps':
        gaps=audio_gaps(row,s.segment)
        if not incomplete(row) and not gaps:
            return None
        out.update(visual_status=row['v'],audio_status=row['a'],boundary=row['boundary'],
                   unknown_audio_ms=gaps,samples=row['samples'],expected=row['expected'])
    elif kind=='all':
        out.update(row)
    return out


class Sessions:
    def __init__(self,clock=monotonic):
        self.clock=clock
        self.lock=RLock()
        self.sessions={}

    def _expire(self):
        now=self.clock()
        for key in list(self.sessions):
            if now-self.sessions[key].touched>=TTL_S:
                del self.sessions[key]

    @staticmethod
    def _status(s):
        capped=len(s.rows)>=MAX_ROWS or s.row_bytes>=MAX_ROW_BYTES
        # A scan can also hit the byte cap before exactly filling it.
        capped=capped or getattr(s,'byte_limited',False)
        next_scan=s.end if s.end<s.total and not capped else None
        bad=sum(incomplete(r) for r in s.rows)
        gaps=sum(bool(audio_gaps(r,s.segment)) for r in s.rows)
        return {'session_id':s.id,'source_revision':s.revision,'duration_s':s.duration,
                'segment_seconds':s.segment,'fps':s.fps,'total_segments':s.total,
                'scanned_segment_range':[s.start,s.end],
                'scanned_time_s':[min(s.duration,s.start*s.segment),min(s.duration,s.end*s.segment)],
                'next_scan_cursor':next_scan,
                'resume_cursor':s.end if capped and s.end<s.total else None,
                'incomplete_segments':bad,'audio_gap_segments':gaps,
                'candidate_cuts':sum(len(r.get('cuts',[])) for r in s.rows),
                'all_segment_rows_scanned':s.start==0 and s.end==s.total,
                'all_sampled_measurements_complete':s.start==0 and s.end==s.total and bad==0 and gaps==0,
                'note':'Sampled measurements, not semantic or native-frame coverage. Query stored rows; use analyze_target or frames for details.'}

    def snapshot(self,session_id):
        with self.lock:
            self.run('status',session_id)
            return deepcopy(self.sessions[session_id])

    def run(self,action='status',session_id=None,path=None,cursor=None,
            segment_seconds=12,sample_fps=4,max_segments=6,query='cuts',
            limit=12,output_budget_bytes=4000):
        if action not in ('open','scan','status','query','close'):
            raise ValueError('Choose open, scan, status, query or close.')
        with self.lock:
            self._expire()
            if action=='open':
                if session_id is not None or not isinstance(path,str):
                    raise ValueError('Open requires an authorized path and no session ID.')
                start=0 if cursor is None else cursor
                if (type(start) is not int or start<0 or type(segment_seconds) is not int
                        or segment_seconds not in (4,8,12) or type(sample_fps) is not int
                        or sample_fps not in (1,2,4)):
                    raise ValueError('Invalid session sampling settings.')
                if len(self.sessions)>=MAX_SESSIONS:
                    raise ValueError('Session limit reached; close an existing session.')
                p=resolve_media(path)
                rev,meta=source(p)
                duration=meta['duration_s']
                total=plan_page(duration,segment_seconds,0,1)['total_segments']
                if start>=total:
                    raise ValueError('Session cursor is outside the video.')
                s=Session(token_hex(16),str(p),rev,duration,total,segment_seconds,
                          sample_fps,start,self.clock())
                self.sessions[s.id]=s
                return self._status(s)
            if not isinstance(session_id,str) or session_id not in self.sessions:
                raise ValueError('Unknown or expired video session; open a new one.')
            s=self.sessions[session_id]
            if action=='close':
                del self.sessions[session_id]
                return {'session_id':session_id,'closed':True}
            if path is not None:
                raise ValueError('Only open accepts a path.')
            # Verify authorization and source revision before even serving cached metadata.
            p=resolve_media(s.path)
            if source_revision(p)!=s.revision:
                del self.sessions[session_id]
                raise ValueError('Video changed; open a new session.')
            if action=='scan':
                if type(max_segments) is not int or not 1<=max_segments<=6:
                    raise ValueError('Scan at most six segments per call.')
                if self._status(s)['next_scan_cursor'] is not None:
                    count=min(max_segments,MAX_ROWS-len(s.rows),s.total-s.end)
                    page=overview(s.path,cursor=s.end,segment_seconds=s.segment,
                                  max_segments=count,sample_fps=s.fps,
                                  output_budget_bytes=16000,expected_revision=s.revision)
                    rows=page['rows']
                    if not rows or any(r['i']!=s.end+i for i,r in enumerate(rows)):
                        raise RuntimeError('Unexpected compact scan result.')
                    for row in rows:
                        size=len(encode(row))
                        if s.row_bytes+size>MAX_ROW_BYTES:
                            s.byte_limited=True
                            break
                        s.rows.append(row)
                        s.row_bytes+=size
                result=self._status(s)
            elif action=='status':
                result=self._status(s)
            else:
                if query not in QUERIES or type(limit) is not int or not 1<=limit<=20:
                    raise ValueError('Invalid query or row limit.')
                if type(output_budget_bytes) is not int or not 2048<=output_budget_bytes<=16000:
                    raise ValueError('Choose an output budget of 2048–16000 JSON bytes.')
                at=s.start if cursor is None else cursor
                if type(at) is not int or not s.start<=at<=s.end:
                    raise ValueError('Query cursor is outside the scanned range.')
                result={'session_id':s.id,'source_revision':s.revision,'query':query,
                        'scanned_segment_range':[s.start,s.end],'next_cursor':None,'rows':[],
                        'note':'Only scanned segments queried. Audio ranges are relative ms; low level is not proof of silence. Cuts are candidates.'}
                for row in s.rows[at-s.start:]:
                    item=project(row,s,query)
                    if item is None:
                        continue
                    candidate={**result,'rows':result['rows']+[item],
                               'next_cursor':row['i']+1 if row['i']+1<s.end else None}
                    if len(result['rows'])>=limit or len(encode(candidate))>output_budget_bytes:
                        if not result['rows']:
                            raise ValueError('Increase the output budget for this row.')
                        result['next_cursor']=row['i']
                        break
                    result=candidate
                else:
                    result['next_cursor']=None
                if len(encode(result))>output_budget_bytes:
                    raise RuntimeError('Query exceeded output budget.')
            if source_revision(p)!=s.revision:
                del self.sessions[session_id]
                raise ValueError('Video changed; open a new session.')
            s.touched=self.clock()
            return result


SESSIONS=Sessions()
