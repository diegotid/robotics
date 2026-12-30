#!/usr/bin/env python3
"""Parametric drawing of Rev A space claims, not a kit hole pattern or CAD."""
from pathlib import Path
from math import sin, cos, radians
from xml.sax.saxutils import escape
out=Path(__file__).parent
p=[]
def add(s): p.append(s)
def txt(x,y,s,size=15,color='#20354a',weight='normal',anchor='start'):
    add(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}" text-anchor="{anchor}">{escape(s)}</text>')
def line(x,y,x2,y2,c='#6a7d8f',sw=1,dash=''):
    add(f'<line x1="{x}" y1="{y}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{sw}" {f"stroke-dasharray={chr(34)}{dash}{chr(34)}" if dash else ""}/>')
def rect(x,y,w,h,fill,stroke='#53677a',sw=1,rx=0,opacity=1):
    add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" opacity="{opacity}"/>')
def poly(points,fill,stroke='#53677a',sw=1,dash=''):
    add(f'<polygon points="{" ".join(f"{x},{y}" for x,y in points)}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" {f"stroke-dasharray={chr(34)}{dash}{chr(34)}" if dash else ""}/>')
def circle(x,y,r,fill,stroke='#53677a',sw=1): add(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
def dim(x1,y1,x2,y2,s,tx=None,ty=None):
    add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#62798e" stroke-width="1" marker-start="url(#arrow)" marker-end="url(#arrow)"/>')
    txt((x1+x2)/2 if tx is None else tx,(y1+y2)/2-5 if ty is None else ty,s,12,anchor='middle')
def badge(x,y,s):
    circle(x,y,10,'#20354a','white'); txt(x,y+4,s,11,'white','bold','middle')
def panel(x,y,w,h,t,sub):
    rect(x,y,w,h,'#fff','#c8d4df',1,10);txt(x+16,y+25,t,19,weight='bold');txt(x+16,y+46,sub,12)
def start(w,h,title,sub):
    global p;p=[]
    add(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="Arial, sans-serif" role="img" aria-labelledby="title desc"><title id="title">{escape(title)}</title><desc id="desc">Proposed Rev A design. Vendor references and calculated hypotheses are not robot measurements. No manufacturing or wiring release. {escape(sub)}</desc><defs><marker id="arrow" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="#62798e"/></marker><marker id="flow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0 L10 5 L0 10z" fill="#425c73"/></marker></defs>')
    rect(0,0,w,h,'#f1f5f8','none');txt(22,33,title,25,weight='bold');txt(22,55,sub,13)
def save(name):
    add('</svg>');(out/name).write_text('\n'.join(p)+'\n')
s=1.46
start(1210,950,'QUILLO / TURTLE DUO — Rev A mechanical layout','MM • H: design hypothesis; V: vendor reference, NOT robot verification • NO DRILL TEMPLATE / actual fit pending')
panel(20,75,570,435,'A  SIDE SECTION','+X is front →   |   z measured from floor   |   phone centre planes')
X,Z=282,467
sx=lambda x:X+s*x
sz=lambda z:Z-s*z
def sidebox(xmin,xmax,zmin,zmax,fill,opacity=1): rect(sx(xmin),sz(zmax),(xmax-xmin)*s,(zmax-zmin)*s,fill,opacity=opacity,rx=3)
line(65,Z,550,Z);txt(68,Z+17,'Floor',12)
# wheels, deck, caster
circle(sx(25),sz(32.5),32.5*s,'#bbc3c9','#36434d',2);circle(sx(25),sz(32.5),12*s,'#f1d05a','#53677a')
sidebox(-85,85,19,22,'#acb8c5');sidebox(-85,85,73,75,'#acb8c5');sidebox(85,114,19,22,'#c7d0d6')
circle(sx(-65),sz(10),10*s,'#768b9c');sidebox(-79,-51,18,23,'#aab5bf')
sidebox(-79,-17,22,44,'#e1b870');sidebox(-40.5,32.5,77,92,'#8dc6c7');sidebox(-72.5,-7.5,105,135,'#557a96');sidebox(-58.5,-41.5,141.5,174.5,'#9cc8aa',.9)
# rails/struts and diagonal
sidebox(-60,50,98,101,'#687d8b');sidebox(-56,-50,75,98,'#687d8b');sidebox(46,52,75,98,'#687d8b');sidebox(-53,-47,101,210,'#72899e');line(sx(-15),sz(101),sx(-50),sz(205),'#72899e',4)
for z,x in [(180,-1),(208,-9)]: line(sx(-48),sz(z),sx(x-4),sz(z),'#72899e',4)
# actual phone cross-section with thickness
for x,z,tilt,n in [(40,100,30,'1'),(4.5,164.5,15,'2')]:
    t=radians(tilt); dx=-67.1*sin(t);dz=67.1*cos(t); nx=3.55*cos(t);nz=3.55*sin(t)
    pts=[(x+nx,z+nz),(x+dx+nx,z+dz+nz),(x+dx-nx,z+dz-nz),(x-nx,z-nz)]
    poly([(sx(a),sz(b)) for a,b in pts],'#1b303e','#122331',1.8);line(sx(x+nx),sz(z+nz),sx(x+dx+nx),sz(z+dz+nz),'#57cfcb',2)
    badge(sx(x+dx/2+12),sz(z+dz/2),n);txt(sx(x+dx/2+25),sz(z+dz/2)-11,f'{tilt}° VERT',12)
sidebox(55,100,76,80,'#8c9dad');sidebox(62,92,81,91,'#36a95c');sidebox(63,91,46,76,'#ceedd5',.7)
sidebox(-103,-73,76,96,'#df805f');sidebox(97,112,33,53,'#c0d8f4');sidebox(-89,-74,35,55,'#c0d8f4')
sidebox(111,119,24,33,'#697d86');sidebox(-94,-86,25,35,'#697d86');sidebox(90,100,4,10,'#95a2ad');sidebox(-86,-76,4,10,'#95a2ad')
for x,z,n in [(-50,33,'3'),(-5,84,'4'),(-40,120,'5'),(-50,158,'6'),(77,97,'7'),(-88,101,'8'),(109,44,'9')]: badge(sx(x),sz(z),n)
# dimension arrows
# Diameter is dimensioned in plan, not across the phone in section.
dim(115,sz(0),115,sz(75),'75 deck [V]',tx=89,ty=sz(38))
dim(503,sz(0),503,sz(229.32),'229 H',tx=530,ty=sz(110));line(sx(-14),sz(229),503,sz(229),'#a6b5c1',1,'3 3')
# top view: coordinate +x right, +y up
panel(610,75,580,435,'B  PLAN — upper deck / rails','170 mm deck [V] • hidden wheel contacts dashed • no hole locations implied')
X2,Y2=890,300;tx=lambda x:X2+s*x;ty=lambda y:Y2-s*y
circle(X2,Y2,85*s,'#ecf0f3','#879bac',1.5)
def topbox(x1,x2,y1,y2,fill,op=1,rx=3): rect(tx(x1),ty(y2),(x2-x1)*s,(y2-y1)*s,fill,rx=rx,opacity=op)
for v in (-75,75): topbox(25-32.5,25+32.5,v-13,v+13,'#36434d',.9)
# lower front grille, bumper boundary
for y in [-35,35]:line(tx(80),ty(y),tx(114),ty(y),'#899baa',4)
rect(tx(85),ty(45),29*s,90*s,'#dfe5eb','#8c9dad',1,5)
poly([(tx(119),ty(0)),(tx(99),ty(54)),(tx(72),ty(80)),(tx(-69),ty(80)),(tx(-94),ty(47)),(tx(-94),ty(-47)),(tx(-69),ty(-80)),(tx(72),ty(-80)),(tx(99),ty(-54))],'none','#697d86',3,'6 4')
# support triangle first then boxes
poly([(tx(25),ty(75)),(tx(25),ty(-75)),(tx(-65),ty(0))],'none','#d18c39',1.4,'4 4')
topbox(-40.5,32.5,-74.2,74.2,'#8dc6c7',.75);topbox(-72.5,-7.5,-52,52,'#557a96',.9)
for y in [-56,56]: topbox(-60,50,y-4,y+4,'#687d8b');
for x in [-53,48]:
    for y in [-53,53]:circle(tx(x),ty(y),5,'white','#3e596b',1.5)
# phone projection two bands thin outlines; not actual rectangle for full 3d
for x1,x2,fill in [(6.45,40,'#214754'),(-12.87,4.5,'#192e3c')]:topbox(x1,x2,-69.15,69.15,fill,.67)
topbox(55,100,-32.5,32.5,'#929fad');topbox(62,92,-25,25,'#36a95c');topbox(-103,-73,5.5,40.5,'#df805f');topbox(-103,-73,-39,-9,'#bdc9d2')
for x,y,n in [(104,0,'9'),(72,51,'9'),(72,-51,'9'),(-79,0,'9')]:
    topbox(x-5,x+5,y-14,y+14,'#c0d8f4');badge(tx(x),ty(y),n)
for x,y,n in [(-48,-35,'5'),(10,-48,'4'),(27,0,'1'),(-6,35,'2'),(77,0,'7'),(-88,23,'8')]:badge(tx(x),ty(y),n)
# contacts/CG overlay
for x,y in [(25,75),(25,-75),(-65,0)]:circle(tx(x),ty(y),4,'#e2a04b','#935d1f')
circle(tx(-8.41),ty(0),5,'#ffe383','#6d4f16');txt(tx(-8.41)-14,ty(0)+18,'CG',11,weight='bold')
dim(tx(-85),445,tx(114),445,'199 kit length [V]',ty=439)
dim(tx(-85),467,tx(85),467,'170 deck Ø [V]',ty=461)
dim(1085,ty(-75),1085,ty(75),'150 track H',tx=1131,ty=Y2)
txt(627,489,'Front grille ≈+85 to +114 H; proposed nose +119 H; keep sensor apertures clear.',11)
# front view and lower plan
panel(20,525,570,405,'C  FRONT ELEVATION','138.3 mm screen-body width [V] • tread visible, inner gaps protected')
X3,Z3=270,895;sfront=1.30;fx=lambda y:X3+y*sfront;fz=lambda z:Z3-z*sfront
def frontbox(y1,y2,z1,z2,c,op=1):rect(fx(y1),fz(z2),(y2-y1)*sfront,(z2-z1)*sfront,c,opacity=op,rx=4)
for y in (-75,75):frontbox(y-13,y+13,0,65,'#36434d')
frontbox(-85,85,19,22,'#acb8c5');frontbox(-85,85,73,75,'#acb8c5');frontbox(-74.2,74.2,77,92,'#8dc6c7',.7)
for y in (-56,56):frontbox(y-4,y+4,75,211,'#72899e')
frontbox(-69.15,69.15,100,158.1,'#172e3b');frontbox(-69.15,69.15,164.5,229.32,'#172e3b')
for z in [100,158.1,164.5,229.32]:
    for y in [-43,43]:frontbox(y-9,y+9,z-2,z+2,'#758992')
frontbox(-25,25,81,91,'#36a95c');frontbox(-24,24,33,53,'#c0d8f4');frontbox(-80,80,24,33,'#697d86');
for y in [-10,10]:circle(fx(y),fz(43),8*sfront,'#638095')
for y in [-30,30]:frontbox(y-5,y+5,4,10,'#95a2ad')
line(62,Z3,550,Z3);dim(fx(-69.15),fz(238),fx(69.15),fz(238),'138.3 V',ty=fz(238)-5)
dim(fx(-75),910,fx(75),910,'150 H',ty=925);txt(425,fz(161),'3–5 mm gap H',12);line(fx(69.15),fz(161),420,fz(161));txt(62,895-95,'Ø65 wheels V',12)
# legend and lower plan detailed
panel(610,525,580,405,'D  PACKAGING / SERVICE','Lower compartment pocket allocations: motor / encoder keep-outs pending')
# small plan 1.05 scale on left
X4,Y4=765,703;s4=1.05; lx=lambda x:X4+x*s4;ly=lambda y:Y4-y*s4
circle(X4,Y4,85*s4,'#e6edf2','#879bac')
for y in [-75,75]:rect(lx(-7.5),ly(y+13),65*s4,26*s4,'#36434d')
for y in [-43,43]:rect(lx(1),ly(y+20),48*s4,40*s4,'#d2aa57','#7e6537',1,3,.75)
rect(lx(-79),ly(36),62*s4,72*s4,'#e1b870','#8c7449',1,3);badge(lx(-48),ly(0),'3')
txt(lx(15),ly(0),'KEEP CLEAR',9,weight='bold')
for y in [-45,45]:rect(lx(55),ly(y+12),22*s4,24*s4,'#b4ccd9','#657f8e',1,2)
circle(lx(-65),ly(0),7,'none','#d18c39',2)
rect(lx(85),ly(40),29*s4,80*s4,'#dfe5eb','#8c9dad',1,3);txt(644,815,'Motor envelopes H; actual clearances pending.',12)
for i,(n,desc) in enumerate([('1','6s lower, 30°'),('2','7 upper, 15°'),('3','4AA rear holder'),('4','P16ZM 148.4 × 73 × 15'),('5','Pi shelf: 104 × 65 × 30 H'),('6','ESP rear tray above Pi'),('7','Green button 50 × 30 V'),('8','Rear OFF / ARM separate'),('9','4 sonar modules, fixed')]):
    yy=588+i*25;badge(927,yy,n);txt(945,yy+5,desc,13)
txt(627,865,'Frame: two raised rails, bolted braced uprights, positive retention + secondary strap.',12)
txt(627,886,'Pads: 3–5 mm nominal floor gap; verify support polygon. No extra support wheel.',12)
txt(627,907,'Dimensions not for drilling. Actual kit, dummy fits, axle loads and support strength pending.',12,weight='bold')
save('layout.svg')

# Rev A functional electrical schematic with the conditional managed charging extension; not a released pin schematic.
start(1210,1170,'QUILLO / TURTLE DUO — Rev A functional electrical architecture','H: design hypothesis; V: vendor reference; P: pending • NOT released wiring • actual parts, protection and circuit require qualification')
def box(x,y,w,h,t,lines,fill='#fff',stroke='#aebdcc'):
    rect(x,y,w,h,fill,stroke,1.3,8);txt(x+10,y+23,t,16,weight='bold')
    for i,a in enumerate(lines):txt(x+10,y+43+i*17,a,12)
def flow(x1,y1,x2,y2,c='#425c73',dash=''):
    add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="2" marker-end="url(#flow)" {f"stroke-dasharray={chr(34)}{dash}{chr(34)}" if dash else ""}/>')
def route(points,c='#425c73',dash=''):
    add(f'<polyline points="{" ".join(f"{a},{b}" for a,b in points)}" fill="none" stroke="{c}" stroke-width="2" marker-end="url(#flow)" {f"stroke-dasharray={chr(34)}{dash}{chr(34)}" if dash else ""}/>')
panel(20,75,1170,198,'A  TRACTION POWER — independent of Pi / Wi-Fi','Orange = motor-energy branch, physically interrupted by S0; component ratings pending')
box(38,142,180,90,'4×AA NiMH',['4.8 V nom / ≤6 V H','closed matched holder'],'#fff3df')
box(248,142,138,90,'F1 fuse',['1–1.5 A H','qualify DC rating'],'#fff3df')
box(416,142,176,90,'S0 rear OFF',['latching DC cutoff','status pole / monitor'],'#ffe5dd')
box(632,142,234,90,'Dual H-bridge',['DRV8833 #2130 candidate','current limit + default OFF'],'#fff3df')
box(918,135,247,105,'Two TT motors',['L/R wheels Ø65 V','SEN0038 feedback separately','motor revision / shaft load P'],'#fff3df')
for a,b in [(218,248),(386,416),(592,632),(866,918)]:flow(a,186,b,186,'#ba6e24')
txt(605,175,'M+',11,weight='bold');line(64,242,855,242,'#63798b',2);line(64,232,64,242);line(855,232,855,242);txt(320,259,'M− / common reference only — no motor positive rail tied to logic',12)
# lower left power and AV
panel(20,292,380,510,'B  COMPUTE + AV','Green = independent low-voltage compute rail')
box(39,354,340,81,'Xiaomi P16ZM power bank',['dedicated 5 V / 3 A USB-C output','27.5 Wh nominal delivered [V]'],'#e2f4ee')
box(39,470,340,83,'Raspberry Pi 4 / 2 GB',['ROS 2 telemetry, bounded action gate','USB data + power → ESP; sensor 5 V branch'],'#e2f4ee')
flow(209,435,209,470,'#398b72');txt(222,455,'5V',11)
box(39,595,340,78,'Local Mac edge',['ROS 2 / Zenoh via Linux gateway','Native AV / inference; cloud only via edge'],'#e7edf5')
flow(160,595,160,554,'#425c73','5 4');txt(171,580,'ROS 2',11)
box(39,708,340,75,'iPhone 7 + 6s',['own batteries; existing Wi-Fi head protocol','conditional parked charging: see panel D'],'#e7edf5')
flow(170,673,170,708,'#425c73','5 4');txt(180,694,'AV',11)
# controller panel
panel(410,292,780,510,'C  LOCAL GATE / INPUTS','NC contacts and watchdog reset an independent manual ARM latch; no restart by power restoration')
box(430,354,280,119,'ESP32-S3 (owned)',['USB serial link from Pi','wheel PWM, encoder timestamps','sonar validity, local lease/fault','HEARTBEAT + MCU_OK outputs'],'#e2f4ee')
flow(379,512,414,512,'#398b72');route([(414,512),(424,512),(424,414),(430,414)],'#398b72');txt(426,528,'USB',11)
box(748,350,420,122,'Independent inhibit / latch (unreleased)',['3.3 V POR/brownout + retriggerable watchdog','STOP_OK, bumper NC, nFAULT, MCU_OK → clear','manual rear ARM edge; no release-to-resume','DRIVE_EN → default-low nSLEEP buffer'],'#ffe5dd')
flow(710,393,748,393,'#425c73');route([(504,232),(504,276),(940,276),(940,350)],'#ba6e24','5 4');txt(510,288,'S0 status (isolated)',11)
route([(1012,350),(1012,280),(837,280),(837,232)],'#425c73');txt(1018,278,'EN',11)
route([(710,369),(726,369),(726,284),(685,284),(685,232)],'#425c73');txt(601,281,'4× PWM',11)
route([(785,232),(785,314),(742,314),(742,427),(748,427)],'#425c73','4 3');txt(789,309,'nFAULT',11)
box(430,552,233,108,'4× HC-SR04',['sequential 5 V sensors','TRIG buffer; ECHO divider','validity & freshness locally'],'#e7edf5')
box(679,552,218,108,'2× SEN0038',['5 V + level protection','20 PPR nominal','actual ticks/rev & polarity P'],'#e7edf5')
box(913,552,255,108,'4× NC bumper',['individual continuity inputs','open wire = stop / latch clear','proof-test stuck-closed fault'],'#e7edf5')
route([(540,552),(540,473)]);route([(783,552),(783,500),(640,500),(640,473)]);route([(1041,552),(1041,472)],'#425c73');route([(1005,552),(1005,518),(669,518),(669,473)],'#425c73','4 3')
box(430,698,233,80,'Green NO input',['only interaction / stop request','never hardware ARM'],'#e2f4ee')
box(679,698,218,80,'5 V sensor rail',['fused branch, 3.3 V logic','shared signal reference'],'#e2f4ee')
box(913,698,255,80,'Rear ARM (separate)',['requires healthy and zero cmd','fresh authorized goal after arm'],'#ffe5dd')
route([(430,735),(418,735),(418,483),(484,483),(484,473)]);route([(788,698),(788,682),(555,682),(555,660)],'#398b72');route([(788,698),(788,660)],'#398b72');route([(1168,739),(1178,739),(1178,405),(1168,405)]);
# Parked AV charging is a separate power domain; the Pi supplies policy only.
panel(20,820,1170,330,'D  MANAGED AV CHARGING — conditional design, not released','Teal = separate stationary 5 V power; dashed = control only. Internal phone batteries remain in use.')
box(39,889,278,98,'Independent 5 V source',['regulated and protected; stationary','not the traction or Pi power rail','current/load and no-backfeed pending'],'#e2f4ee')
box(39,1006,278,78,'Pi charge supervisor',['phone health / freshness / state','policy + finite lease; no GPIO power'],'#e7edf5')
box(385,895,339,121,'Two independent charge channels',['normally OFF; one enabled at a time','hardware finite lease + current limiting','charge ID, status and backfeed protection','exact hardware and fault tests pending'],'#e2f4ee')
box(850,873,318,86,'Upper iPhone + internal cell',['permanently attached Lightning lead','parked charge only; healthy cell required'],'#e7edf5')
box(850,994,318,86,'Lower iPhone + internal cell',['permanently attached Lightning lead','parked charge only; healthy cell required'],'#e7edf5')
flow(317,940,385,940,'#398b72')
route([(317,1044),(350,1044),(350,1029),(554,1029),(554,1016)],'#425c73','6 4')
txt(368,1058,'Control only; feedback / validity required',11)
route([(724,925),(786,925),(786,916),(850,916)],'#398b72')
route([(724,986),(786,986),(786,1037),(850,1037)],'#398b72')
txt(735,914,'CH 1',11,weight='bold');txt(735,976,'CH 2',11,weight='bold')
txt(40,1104,'Candidate policy: 50–80% hysteresis; stale status >3 s, fault or unknown state → OFF. No charging in motion.',12,weight='bold')
txt(40,1126,'No OS fixed charge cap assumed. Separate release: source, switches, isolation/no backfeed, current, timeout, health and thermal tests.',12)
save('electrical.svg')
