import sys, zipfile, re
from pathlib import Path
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name
win = {"sys_platform":"win32","platform_system":"Windows","os_name":"nt","platform_machine":"AMD64",
       "python_version":"3.12","python_full_version":"3.12.10","implementation_name":"cpython",
       "platform_python_implementation":"CPython","platform_release":"10","platform_version":"10.0.26100","extra":""}
mac = dict(win, sys_platform="darwin", platform_system="Darwin", os_name="posix", platform_machine="arm64")
have = {}
reqs = {}
for w in Path(sys.argv[1]).glob("*.whl"):
    z = zipfile.ZipFile(w)
    meta = [n for n in z.namelist() if n.endswith(".dist-info/METADATA")][0]
    txt = z.read(meta).decode()
    name = re.search(r"^Name: (.+)$", txt, re.M).group(1).strip()
    ver = re.search(r"^Version: (.+)$", txt, re.M).group(1).strip()
    have[canonicalize_name(name)] = ver
    reqs[name] = [Requirement(l[len("Requires-Dist: "):]) for l in txt.splitlines() if l.startswith("Requires-Dist: ")]
for extra_file in sys.argv[2:]:
    pass
missing = {}
for name, rs in reqs.items():
    for r in rs:
        if r.marker is None: 
            if canonicalize_name(r.name) not in have: missing.setdefault(("both",r.name),[]).append(name)
            continue
        w = r.marker.evaluate(win); m = r.marker.evaluate(mac)
        if w and canonicalize_name(r.name) not in have:
            missing.setdefault(("win" if not m else "both", r.name, str(r.specifier)),[]).append(name)
        elif w and not m:
            print("win-only, already pinned:", r.name, "<-", name)
for k,v in sorted(missing.items()): print("MISSING", k, "required by", v)
