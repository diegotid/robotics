"""Reproduce the two short historical replay windows without any ROS graph."""
from pathlib import Path
import sys
from .rig import Rig

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"ros2-link"/"replay"))
from link_model import LinkModel, Trace


def run(name,start):
    traces=Path(__file__).resolve().parents[2]/"ros2-link"/"replay"/"traces"
    rig=Rig(); rig.moving()
    model=LinkModel(Trace.load(str(traces/name),start_s=start,window_s=6,loop=False))
    waiting=[]; cutoff=None; arrivals=[]; rejected=0; drops=0
    for t in range(5500):
        if t%50==0:
            p=rig.edge.permit(rig.et,rig.map_id)
            delivery=model.schedule(t/1000)
            if delivery is None: drops+=1
            else: waiting.append((delivery,p))
        for delivery,p in waiting[:]:
            if delivery<=t/1000:
                if rig.pi.permit(p,rig.pt,rig.mt): arrivals.append(t)
                else: rejected+=1
                waiting.remove((delivery,p))
        if t%50==0: rig.send()
        rig.advance(1)
        if cutoff is None and rig.hw.epoch is None: cutoff=t+1
        if cutoff is not None: assert rig.mcu.output==0
    gaps=[b-a for a,b in zip([0]+arrivals,arrivals)]
    return dict(trace=name,window_start_s=start,valid_permits=len(arrivals),
                rejected=rejected,dropped=drops,queued_at_end=len(waiting),
                maximum_valid_gap_ms=max(gaps,default=0),first_virtual_cutoff_ms=cutoff,
                no_restart=cutoff is not None and rig.mcu.output==0)


if __name__=="__main__":
    for name,start in (("wifi-ch112-baseline.csv",0),("wifi-ch112-2s-stall.csv",68)):
        print(run(name,start))
