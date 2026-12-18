import xml.etree.ElementTree as ET

urdf = ET.parse('/results/base.urdf').getroot()
mass = sum(float(m.attrib['value']) for m in urdf.findall('.//mass'))
assert abs(mass - 4.6) < 1e-8, mass
assert len(urdf.findall("joint[@type='continuous']")) == 2
for inertia in urdf.findall('.//inertia'):
    assert all(float(inertia.attrib[k]) > 0 for k in ('ixx', 'iyy', 'izz'))
sdf = ET.parse('/results/base.sdf').getroot()
assert len(sdf.findall('.//joint')) == 2
assert sdf.find(".//sensor[@type='gpu_lidar']") is not None
assert sdf.find(".//plugin[@name='gz::sim::systems::DiffDrive']") is not None
print(f'PASS URDF/SDF: {mass:.1f} kg; two wheel joints; positive diagonal inertias; lidar and differential drive retained')
