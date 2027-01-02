"""Opt-in raw evidence recorder and explicitly selected pillar-sector filter.

NaN denotes unavailable visibility; never substitute a synthetic free-space
range. Unmodified scans are flushed to disk before publishing filtered scans.
No nominal bridge, Nav2 setting, range threshold or safety polygon is edited.
"""
import json
import math
import os
from pathlib import Path
import sys


def main():
    if sys.argv[1]=='prepare':
        import yaml
        path=Path('/results/bridge.yaml')
        bridge=yaml.safe_load(path.read_text())
        for entry in bridge:
            if entry['ros_topic_name']=='/scan':
                entry.update(gz_topic_name='/mount/raw_scan',ros_topic_name='/mount/raw_scan')
        path.write_text(yaml.safe_dump(bridge,sort_keys=False))
        return
    import rclpy
    from rclpy.qos import qos_profile_sensor_data
    from sensor_msgs.msg import LaserScan
    rclpy.init()
    node=rclpy.create_node('mount_scan_evidence')
    config=json.loads(Path('/results/mount-config.json').read_text())
    enabled=os.environ.get('PHASE1_MOUNT_MASK','off')=='measured'
    if enabled:
        assert config['optical_height_m']==.190 and config['minimum_range_m']==.030
        assert config['open_band_m']==[.185,.195] and config['head_pivot_m']==[0,0,.224]
        assert abs(config['head_tilt_deg'])<=20
        expected=[[-.09,-.07],[-.09,.07]]
        for group in ('pillars','cables'):
            assert len(config[group])==2
            assert [item['xy_m'] for item in config[group]]==expected
            assert all(0<item['width_m']<=.010 for item in config[group])
        assert config['measured_mask_sectors_deg']==[[-160.8,-156.7],[156.7,160.8]]
    sectors=config['measured_mask_sectors_deg'] if enabled else []
    Path('/results/mount-mask.json').write_text(json.dumps({'enabled':enabled,'sectors_deg':sectors,
        'lost_visibility_remains':True,'raw_evidence':'mount-raw-scans.jsonl'},indent=2)+'\n')
    publisher=node.create_publisher(LaserScan,'/scan',qos_profile_sensor_data)
    with Path('/results/mount-raw-scans.jsonl').open('x') as raw:
        def receive(msg):
            values=list(msg.ranges)
            indices=[i for i in range(len(values)) if any(a<=math.degrees(msg.angle_min+i*msg.angle_increment)<=b for a,b in sectors)]
            raw.write(json.dumps({'stamp_s':msg.header.stamp.sec+msg.header.stamp.nanosec/1e9,
                'frame_id':msg.header.frame_id,'angle_min':msg.angle_min,'angle_increment':msg.angle_increment,
                'range_min':msg.range_min,'range_max':msg.range_max,'mask_indices':indices,
                'ranges':[v if math.isfinite(v) else str(v) for v in values]},allow_nan=False)+'\n')
            raw.flush()
            for i in indices:
                values[i]=float('nan')
            msg.ranges=values
            publisher.publish(msg)
        subscription=node.create_subscription(LaserScan,'/mount/raw_scan',receive,qos_profile_sensor_data)
        try:
            rclpy.spin(node)
        except KeyboardInterrupt:
            pass
        finally:
            node.destroy_node()
            rclpy.try_shutdown()


if __name__=='__main__':
    main()
