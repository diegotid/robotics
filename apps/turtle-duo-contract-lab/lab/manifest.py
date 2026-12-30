"""Portable source manifest. A source hash is not a ROS runtime type hash."""
import hashlib
from pathlib import Path
import platform
import sys
import xml.etree.ElementTree as ET


def main():
    root=Path(__file__).resolve().parents[1]/"ros"/"quillo_interfaces_v1"
    files=sorted(p for p in root.rglob("*") if p.suffix in {".msg",".srv",".action"})
    cmake=(root/"CMakeLists.txt").read_text()
    overall=hashlib.sha256()
    for path in files:
        name=path.relative_to(root).as_posix()
        assert '"'+name+'"' in cmake
        overall.update(name.encode()+b"\0"+path.read_bytes()+b"\0")
    assert ET.parse(root/"package.xml").findtext("name")=="quillo_interfaces_v1"
    print("IDL source files:",len(files))
    print("IDL source SHA256:",overall.hexdigest())
    print("Host:",platform.system(),platform.machine(),"Python",platform.python_version())


if __name__=="__main__":
    main()
