"""Generated Jazzy hash/CDR checks; source hashes are deliberately separate."""
import base64
import json
from pathlib import Path
import sys


def semantic(value):
    if hasattr(value,'get_fields_and_field_types'):
        return {name:semantic(getattr(value,name)) for name in value.get_fields_and_field_types()}
    if isinstance(value,(bool,int,float,str)):
        return value
    if getattr(value,'ndim',None)==0:
        return value.item()
    return [semantic(item) for item in value]


def compare_manifests():
    from rclpy.serialization import deserialize_message
    from rosidl_runtime_py.utilities import get_message,get_service,get_action
    a=json.loads(Path('/tmp/pi-types.json').read_text())
    b=json.loads(Path('/tmp/edge-types.json').read_text())
    assert a['package_version']==b['package_version']
    assert a['generated_hashes']==b['generated_hashes']
    assert a['semantic_values']==b['semantic_values']
    for name in a['cdr']:
        package,kind,type_name=name.split('/')
        if kind=='msg':
            cls=get_message(name)
        elif kind=='srv':
            base,suffix=type_name.rsplit('_',1)
            cls=getattr(get_service(package+'/'+kind+'/'+base),suffix)
        else:
            base,suffix=type_name.rsplit('_',1)
            cls=getattr(get_action(package+'/'+kind+'/'+base),suffix)
        for manifest in (a,b):
            assert semantic(deserialize_message(base64.b64decode(manifest['cdr'][name]),cls))==a['semantic_values'][name]
    print(json.dumps({'test':'independent_type_compatibility','pass':True,'cdr_types':len(a['cdr']),
          'raw_cdr_differences':sum(a['cdr'][name]!=b['cdr'][name] for name in a['cdr']),
          'generated_hashes':len(a['generated_hashes'])}),flush=True)


def main(side):
    from ament_index_python.packages import get_package_share_directory
    from rclpy.serialization import serialize_message, deserialize_message
    from rosidl_runtime_py.utilities import get_message, get_service, get_action
    from lab.contracts import Primitive as ValuePrimitive
    from ros_roundtrip import guard, put_primitive, convert_primitive, convert_context, convert_permit
    guard()
    if side=='compare':
        compare_manifests()
        return
    root=Path(get_package_share_directory('quillo_interfaces_v1'))
    hashes={}
    for path in root.rglob('*.json'):
        data=json.loads(path.read_text())
        for entry in data.get('type_hashes',[]):
            name,value=entry['type_name'],entry['hash_string']
            assert value.startswith('RIHS01_') and len(value)==71,(path,value)
            if name in hashes:
                assert hashes[name]==value
            hashes[name]=value
    sources=Path('/lab/ros/quillo_interfaces_v1')
    interfaces=sorted(p for p in sources.rglob('*') if p.suffix in ('.msg','.srv','.action'))
    payloads={}
    values={}
    for source in interfaces:
        name='quillo_interfaces_v1/'+source.parent.name+'/'+source.stem
        assert name in hashes,('missing generated type hash',name)
        if source.suffix=='.msg':
            types=[('',get_message(name))]
        elif source.suffix=='.srv':
            service=get_service(name)
            types=[('_Request',service.Request),('_Response',service.Response)]
        else:
            action=get_action(name)
            types=[('_Goal',action.Goal),('_Result',action.Result),('_Feedback',action.Feedback)]
        for suffix,cls in types:
            value=cls()
            if name.endswith('/Primitive'):
                put_primitive(value,ValuePrimitive())
            wire=serialize_message(value)
            assert semantic(deserialize_message(wire,cls))==semantic(value)
            values[name+suffix]=semantic(value)
            payloads[name+suffix]=base64.b64encode(wire).decode('ascii')
    from quillo_interfaces_v1.msg import MotionContext, Primitive, MotionPermit
    invalid=0
    generated_bounds={}
    for label,create in (("fixed_array",lambda:MotionContext(robot_boot=[1]*17)),
                         ("bounded_string",lambda:Primitive(footprint_revision='x'*49)),
                         ("uint64",lambda:MotionPermit(envelope=__import__('quillo_interfaces_v1.msg',fromlist=['TimedEnvelope']).TimedEnvelope(seq=2**64)))):
        try:
            value=create()
        except (AssertionError,ValueError,TypeError):
            generated_bounds[label]="rejected_by_generated_setter"
        else:
            try:
                if label=="bounded_string":
                    convert_primitive(value)
                elif label=="fixed_array":
                    convert_context(value)
                else:
                    convert_permit(value)
            except ValueError:
                generated_bounds[label]="setter_accepts_application_rejects"
            else:
                raise AssertionError('application accepted invalid '+label)
        invalid+=1
    nan=Primitive(distance_m=float('nan'))
    try:
        convert_primitive(deserialize_message(serialize_message(nan),Primitive))
    except ValueError:
        invalid+=1
    else:
        raise AssertionError('application accepted NaN')
    for bad in (b'',b'\0',serialize_message(Primitive())[:8]):
        try:
            deserialize_message(bad,Primitive)
        except Exception:
            invalid+=1
        else:
            raise AssertionError('truncated CDR accepted')
    manifest={'package_version':(root/'package.xml').read_text().split('<version>')[1].split('</version>')[0],
              'generated_hashes':dict(sorted(hashes.items())), 'cdr':payloads,'semantic_values':values}
    path=Path('/tmp')/(side+'-types.json')
    path.write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')
    print(json.dumps({'test':'generated_types','side':side,'interfaces':len(interfaces),
                      'cdr_types':len(payloads),'negative_checks':invalid,'generated_bound_behavior':generated_bounds,
                      'package_version':manifest['package_version'],
                      'generated_hashes':manifest['generated_hashes']},sort_keys=True),flush=True)


if __name__=='__main__':
    main(sys.argv[1])
