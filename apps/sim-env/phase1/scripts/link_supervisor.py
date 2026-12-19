"""Run unchanged /opt/replay/link_replay.py twice; reset phase for event exposure."""
import json
from pathlib import Path
import signal
import subprocess
import time
import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class Supervisor(Node):
    def __init__(self):
        super().__init__('link_supervisor')
        self.profile=json.loads(Path('/results/experiment.json').read_text())
        self.processes=[]
        self.logs=[]
        self.counter=0
        self.ready=self.create_publisher(String,'/experiment/link_ready',10)
        self.sub=self.create_subscription(String,'/experiment/link_phase', self.reset,10)
        self.start('startup')

    def stop(self):
        for p in self.processes:
            p.send_signal(signal.SIGINT)
        for p in self.processes:
            try:
                p.wait(timeout=2)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()
        for log in self.logs:
            log.close()
        self.processes=[]
        self.logs=[]

    def reset(self,msg):
        self.stop()
        self.start(msg.data)

    def start(self,phase):
        self.counter+=1
        # Place the strongest recorded event inside active motion, rather than
        # inadvertently sampling only a clean prefix of a 3-7 minute trace.
        event_s = 3.0 if phase == 'obstacle' else 10.0
        args=[]
        if phase == 'fixture':
            args=['--delay-ms','50']
        elif 'trace' in self.profile:
            args=['--trace','/traces/'+self.profile['trace'], '--start-s', str(max(0,self.profile['peak_s']-event_s)), '--window-s','30','--no-loop']
        else:
            args=['--delay-ms', str(self.profile.get('delay_ms',0))]
        if 'outage_s' in self.profile and phase != 'fixture':
            args+=['--outage-period-s','1000','--outage-s',str(self.profile['outage_s']),
                   '--outage-first-s',str(event_s),'--outage-mode','hold']
        for direction in ('commands','sensors'):
            log=Path(f'/results/replay-{phase}-{direction}-{self.counter}.log').open('w')
            command=['python3','/opt/replay/link_replay.py','--name','replay_'+direction,
                '--in-topic','/link/'+direction+'_tx','--out-topic','/link/'+direction+'_rx',
                '--type','std_msgs/msg/String','--depth','1000']+args
            self.processes.append(subprocess.Popen(command, stdout=log,stderr=subprocess.STDOUT))
            self.logs.append(log)
        self.ready.publish(String(data=json.dumps({'phase':phase,'wall_s':time.monotonic(),'args':args,
            'pids':[p.pid for p in self.processes]})))


rclpy.init()
node=Supervisor()
try:
    rclpy.spin(node)
except KeyboardInterrupt:
    pass
finally:
    node.stop()
    node.destroy_node()
    rclpy.try_shutdown()
