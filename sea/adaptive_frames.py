"""Select representative sampled video frames locally, without model inference."""
from __future__ import annotations
import math
import numpy as np
from PIL import Image, ImageDraw
from .acoustics import png
from .video_understanding import source, source_revision, plan_page, sample_frames
from .video_perception import visual_changes

MAX_FRAMES=8
TILE_W=224
TILE_H=150
MOTION_THRESHOLD=.05


def select_frames(frames, fps, max_frames=6):
    """Prefer endpoints, paired cut evidence, then significant non-cut changes.

    A static sampled segment need not fill its budget. Selection cannot establish
    semantic salience or exclude brief events. No comparison across segments.
    """
    if type(fps) is not int or fps not in (1,2,4):
        raise ValueError('Choose 1, 2 or 4 sampled fps.')
    if type(max_frames) is not int or not 2<=max_frames<=MAX_FRAMES:
        raise ValueError('Choose 2–8 representative frames.')
    n=len(frames)
    if not 1<=n<=48:
        raise ValueError('Expected 1–48 sampled frames.')
    changes=visual_changes(frames,0,fps)
    cuts={round(c['time_s']*fps):c['changed_pixel_fraction']
          for c in changes if c['scene_change_candidate']}
    motion={round(c['time_s']*fps):c['changed_pixel_fraction']
            for c in changes if not c['scene_change_candidate']
            and c['changed_pixel_fraction']>=MOTION_THRESHOLD}
    selected={0,n-1}
    reasons={0:{'start_sample'},n-1:{'end_sample'}}
    if n==1:
        reasons[0].add('start_sample')
    def add(i,reason):
        selected.add(i)
        reasons.setdefault(i,set()).add(reason)
    def distance(i):
        return min(abs(i-j) for j in selected)
    pending=set(cuts)
    while pending:
        # Prefer strong cuts; distribute equal-strength candidates across time.
        i=max(pending,key=lambda k:(cuts[k],distance(k),-k))
        pending.remove(i)
        if len(selected|{i-1,i})<=max_frames:
            add(i-1,'before_cut')
            add(i,'after_cut')
    # Use spare slots for cut evidence that could not be paired, then motion peaks.
    while len(selected)<max_frames:
        remaining=[(i,score,'cut_side') for k,score in cuts.items()
                   for i in (k-1,k) if i not in selected]
        if not remaining:
            remaining=[(i,score,'motion_peak') for i,score in motion.items()
                       if i not in selected]
        if not remaining:
            break
        i,_,reason=max(remaining,key=lambda item:(item[1],distance(item[0]),-item[0]))
        add(i,reason)
    indices=sorted(selected)
    represented=[i for i in sorted(cuts) if {i-1,i}<=selected]
    omitted=[i for i in sorted(cuts) if i not in represented]
    return {'indices':indices,'reasons':[sorted(reasons[i]) for i in indices],
            'cut_ticks':sorted(cuts),'paired_cut_ticks':represented,
            'unpaired_cut_ticks':omitted,
            'significant_non_cut_ticks':len(motion),
            'selected_non_cut_ticks':sum(i in selected for i in motion),
            'max_selected_gap_s':max((b-a for a,b in zip(indices,indices[1:])),default=0)/fps}


def adaptive_sheet(p,segment_index=0,segment_seconds=12,sample_fps=4,max_frames=6,
                   expected_revision=None):
    if (type(segment_index) is not int or segment_index<0
            or type(segment_seconds) is not int or segment_seconds not in (4,8,12)
            or type(sample_fps) is not int or sample_fps not in (1,2,4)
            or type(max_frames) is not int or not 2<=max_frames<=MAX_FRAMES):
        raise ValueError('Invalid representative frame settings.')
    rev,meta=source(p,expected_revision)
    plan=plan_page(meta['duration_s'],segment_seconds,segment_index,1)
    if not plan['segments']:
        raise ValueError('Segment index outside video.')
    row=plan['segments'][0]
    a,b=row['start_s'],row['end_s']
    frames=sample_frames(p,a,b,sample_fps)
    selection=select_frames(frames,sample_fps,max_frames)
    indices=selection['indices']
    cols=min(2,len(indices))
    sheet=Image.new('RGB',(cols*TILE_W,math.ceil(len(indices)/cols)*TILE_H),'#102331')
    draw=ImageDraw.Draw(sheet)
    for slot,i in enumerate(indices):
        x=(slot%cols)*TILE_W
        y=(slot//cols)*TILE_H
        im=Image.fromarray(frames[i])
        im.thumbnail((TILE_W,TILE_H-24),Image.Resampling.LANCZOS)
        sheet.paste(im,(x+(TILE_W-im.width)//2,y+24))
        draw.text((x+5,y+5),f'{a+i/sample_fps:.3f}s | sample {i}',fill='white')
    if source_revision(p)!=rev:
        raise RuntimeError('Video changed during representative frame extraction.')
    expected=math.ceil((b-a)*sample_fps)
    # Compare against the existing full contact-sheet geometry at the same fps.
    full_pixels=1280*(math.ceil(len(frames)/4)*200+28)
    report={'source_revision':rev,'segment_index':segment_index,'range_s':[a,b],
            'fps':sample_fps,'sampled_frames':len(frames),'expected_samples':expected,
            'visual_status':'sampled' if len(frames)==expected else 'partial',
            'selected_frames':len(indices),'selected_times_s':[round(a+i/sample_fps,3) for i in indices],
            'selection':selection,'sheet_size_px':list(sheet.size),
            'sheet_pixels':sheet.width*sheet.height,'full_sheet_pixels_same_samples':full_pixels,
            'tail_after_last_sample_s':round(max(0,b-(a+(len(frames)-1)/sample_fps)),3),
            'note':'Approximate sampled times. Unselected frames not transmitted; cuts only within segment. No semantic salience, native-frame coverage or proof of absence. Pixel count is not model-token count.'}
    return report,png(np.asarray(sheet))
