"""Bounded, model-free subject-guided vertical crop planning."""
from __future__ import annotations
import hashlib
import json
import math
import numpy as np
from PIL import Image, ImageDraw
from .engine import decode, run, input_args
from .video_understanding import source, source_revision
from .acoustics import png

FPS=2
MAX_SAMPLES=180
MAX_SIDE=160
SEARCH_RADIUS=16


def geometry(p):
    raw=run('ffprobe',['-v','error','-select_streams','v:0','-show_entries',
                        'stream=width,height,sample_aspect_ratio:stream_side_data=rotation',
                        '-of','json',*input_args(p)],16384)
    stream=json.loads(raw)['streams'][0]
    w,h=int(stream['width']),int(stream['height'])
    if (min(w,h)<16 or w*h>40_000_000 or stream.get('sample_aspect_ratio','1:1') not in ('1:1','N/A','0:1')
            or any(float(x.get('rotation',0))%360 for x in stream.get('side_data_list',[]))):
        raise ValueError('Tracking requires square-pixel, unrotated video; use vertical_fit otherwise.')
    k=MAX_SIDE/max(w,h)
    return w,h,max(2,round(w*k)),max(2,round(h*k))


def samples(p,start,end,w,h):
    expected=math.ceil((end-start)*FPS)
    raw=decode(p,start,end-start,['-map','0:v:0','-an','-vf',
               f'fps={FPS},scale={w}:{h},format=rgb24','-pix_fmt','rgb24','-f','rawvideo'],
               (expected+2)*w*h*3,autorotate=False)
    if len(raw)%(w*h*3):
        raise RuntimeError('Incomplete tracking frame.')
    frames=np.frombuffer(raw,dtype=np.uint8).reshape(-1,h,w,3)[:expected]
    if not len(frames):
        raise ValueError('No tracking samples.')
    return frames,expected


def box_pixels(box,w,h):
    if (not isinstance(box,list) or len(box)!=4
            or any(type(v) not in (float,int) or not math.isfinite(v) for v in box)):
        raise ValueError('Subject box must be normalized [left,top,right,bottom].')
    l,t,r,b=box
    if not 0<=l<r<=1 or not 0<=t<b<=1:
        raise ValueError('Subject box outside image.')
    x,y,x2,y2=round(l*w),round(t*h),round(r*w),round(b*h)
    if min(x2-x,y2-y)<6:
        raise ValueError('Choose a subject patch at least 6 sampled pixels wide and high.')
    return x,y,x2-x,y2-y


def crop_size(w,h):
    return min(w,h*9/16),min(h,w*16/9)


def crop_at(x,y,bw,bh,w,h,cw,ch):
    if bw>cw or bh>ch:
        return None
    left=max(0.,min(w-cw,x+bw/2-cw/2))
    top=max(0.,min(h-ch,y+bh/2-ch/2))
    return [left/(w-cw) if w>cw else 0.,top/(h-ch) if h>ch else 0.]


def track(frames,box,display_size=None):
    """Fixed template matching, local search, conservative ambiguity rejection."""
    n,h,w,_=frames.shape
    x,y,bw,bh=box_pixels(box,w,h)
    # Use display aspect, not the slightly rounded sample dimensions.
    dw,dh=display_size or (w,h)
    dcw,dch=crop_size(dw,dh)
    cw,ch=dcw*w/dw,dch*h/dh
    ys=np.unique(np.linspace(0,bh-1,min(20,bh),dtype=int))
    xs=np.unique(np.linspace(0,bw-1,min(20,bw),dtype=int))
    template=frames[0,y+ys[:,None],x+xs[None,:]].astype(np.float32)/255
    texture=float(np.std(template,axis=(0,1)).mean())
    positions=[]
    failure=None
    if texture<.035:
        failure='low_texture'
    for i,frame in enumerate(frames):
        if failure:
            break
        if i:
            yy,xx=np.meshgrid(np.arange(max(0,y-SEARCH_RADIUS),min(h-bh,y+SEARCH_RADIUS)+1),
                              np.arange(max(0,x-SEARCH_RADIUS),min(w-bw,x+SEARCH_RADIUS)+1),indexing='ij')
            # At most 1089 candidates × 400 RGB samples, bounded independently of source size.
            candidates=frame[yy.ravel()[:,None,None]+ys[None,:,None],
                             xx.ravel()[:,None,None]+xs[None,None,:]].astype(np.float32)/255
            scores=np.abs(candidates-template).mean(axis=(1,2,3))
            best=int(np.argmin(scores))
            nx,ny=int(xx.ravel()[best]),int(yy.ravel()[best])
            distant=(np.abs(xx.ravel()-nx)>=max(4,bw//2))|(np.abs(yy.ravel()-ny)>=max(4,bh//2))
            second=float(scores[distant].min()) if distant.any() else 1.
            error=float(scores[best])
            if error>.12:
                failure='template_lost'
                break
            if second-error<.015:
                failure='ambiguous_match'
                break
            if abs(nx-x)>=SEARCH_RADIUS or abs(ny-y)>=SEARCH_RADIUS:
                failure='search_edge'
                break
            x,y=nx,ny
        else:
            error=0.
        pos=crop_at(x,y,bw,bh,w,h,cw,ch)
        if pos is None:
            failure='subject_wider_than_crop'
            break
        positions.append({'tick':i,'pan':[round(v,6) for v in pos],
                          'box_px':[x,y,x+bw,y+bh],'match_error':round(error,4)})
    return positions,failure,(cw,ch)


def digest(plan):
    return hashlib.sha256(json.dumps(plan,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def make_plan(p,start,end,box=None,expected_revision=None):
    from .clip_edit import validate_range
    rev,meta=source(p,expected_revision)
    validate_range(start,end,meta['duration_s'])
    dw,dh,w,h=geometry(p)
    frames,expected=samples(p,start,end,w,h)
    if expected>MAX_SAMPLES:
        raise ValueError('Tracking sample limit exceeded.')
    if box is None:
        positions,failure,crop=[], 'choose_subject',crop_size(w,h)
    else:
        positions,failure,crop=track(frames,box,(dw,dh))
        if failure is None and len(frames)!=expected:
            failure='partial_samples'
    status='tracked_samples' if failure is None else 'review_required'
    plan={'source_revision':rev,'range_s':[start,end],'fps':FPS,'subject_box':box,
          'sample_size_px':[w,h],'source_size_px':[dw,dh],'expected_samples':expected,
          'sampled_frames':len(frames),'tracked_samples':len(positions),'status':status,
          'failure':failure,'trajectory':[r['pan'] for r in positions]}
    if source_revision(p)!=rev:
        raise RuntimeError('Video changed during reframe planning.')
    # Digest binds the preview's numerical plan; not a signature or proof of review.
    plan['plan_id']=digest(plan)
    picks=sorted({0,len(frames)//2,len(frames)-1}) if box is not None else [0]
    cw,ch=crop
    tw,th=240,180
    sheet=Image.new('RGB',(tw*len(picks),th),'#102331')
    draw=ImageDraw.Draw(sheet)
    for j,i in enumerate(picks):
        im=Image.fromarray(frames[i])
        im.thumbnail((tw,th-24))
        x=j*tw+(tw-im.width)//2
        y=24+(th-24-im.height)//2
        sheet.paste(im,(x,y))
        draw.text((j*tw+4,5),f'{start+i/FPS:.3f}s',fill='white')
        if i<len(positions):
            pos=positions[i]
            bx,by=pos['pan']
            l=bx*(w-cw)
            t=by*(h-ch)
            def scaled(coords):
                return tuple(round((x if k%2==0 else y)+v*(im.width/w if k%2==0 else im.height/h))
                             for k,v in enumerate(coords))
            draw.rectangle(scaled((l,t,l+cw-1,t+ch-1)),outline='#00ff80',width=2)
            draw.rectangle(scaled(pos['box_px']),outline='#ffbc42',width=1)
        elif box is not None:
            draw.text((j*tw+4,th-12),'untracked',fill='#ffbc42')
    report={k:v for k,v in plan.items() if k!='trajectory'}
    report['review_times_s']=[round(start+i/FPS,3) for i in picks]
    report['note']='Green: proposed crop; amber: matched patch. Use a normalized box on the first source image. Sampled template matches are not identity or semantic tracking. Review between samples; use vertical_fit if tracking fails.'
    return plan,report,png(np.asarray(sheet))


def pan_expression(points,axis):
    # Build exclusively from validated computed numbers, never caller filter text.
    values=[p[axis] for p in points]
    terms=[f'{values[0]:.6f}']
    for i,(a,b) in enumerate(zip(values,values[1:])):
        if abs(b-a)>1e-6:
            terms.append(f'({b-a:.6f})*clip(t*{FPS}-{i},0,1)')
    return '+'.join(terms)


def filter_for(plan):
    points=plan['trajectory']
    if plan['status']!='tracked_samples' or not points or len(points)!=plan['expected_samples']:
        raise ValueError('Tracking incomplete; choose vertical_fit or review a new subject.')
    x,y=pan_expression(points,0),pan_expression(points,1)
    return ("setpts=PTS-STARTPTS,crop=w='trunc(min(iw,ih*9/16)/2)*2':"
            "h='trunc(min(ih,iw*16/9)/2)*2':"
            f"x='(iw-ow)*({x})':y='(ih-oh)*({y})',scale=720:1280,setsar=1")
