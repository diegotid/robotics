"""Explicit requested/offered compatibility; never trust middleware matching alone.

Only known, explicit policies pass. Deadline/liveliness events and publisher
lifespan are not authorization clocks; the original application leases remain.
"""


def compatible(offered, requested):
    reliability={'BEST_EFFORT':0,'RELIABLE':1}
    durability={'VOLATILE':0,'TRANSIENT_LOCAL':1}
    liveliness={'AUTOMATIC':0,'MANUAL_BY_NODE':1,'MANUAL_BY_TOPIC':2}
    try:
        for field,ranks in (('reliability',reliability),('durability',durability),('liveliness',liveliness)):
            if ranks[offered[field]]<ranks[requested[field]]:
                return False
        for field in ('deadline_ns','lease_ns'):
            offer,request=offered[field],requested[field]
            if type(offer) is not int or type(request) is not int or min(offer,request)<0:
                return False
            # Zero is the ROS default/infinite duration, not a zero-time lease.
            if request and (not offer or offer>request):
                return False
        return True
    except (KeyError,TypeError):
        return False
