"""Measure the running Linux QA workers and the source trees they are serving."""
import hashlib
import re
import stat
from pathlib import Path
from urllib.parse import urlsplit


def _sha256_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def artifact_digest(root):
    root = root.resolve(strict=True)
    digest = hashlib.sha256()
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        if {"__pycache__", ".git"}.intersection(relative.parts):
            continue
        before = path.lstat()
        if stat.S_ISDIR(before.st_mode):
            continue
        if not stat.S_ISREG(before.st_mode):
            raise ValueError("QA source contains a non-regular entry")
        file_digest = _sha256_file(path)
        after = path.lstat()
        if (before.st_ino, before.st_size, before.st_mtime_ns) != (after.st_ino, after.st_size, after.st_mtime_ns):
            raise ValueError("QA source changed during measurement")
        digest.update(relative.as_posix().encode() + b"\0" + file_digest.encode() + b"\0")
    return digest.hexdigest()


def _listening_inodes(process, port):
    listeners = set()
    for table in ("tcp", "tcp6"):
        for line in (process / "net" / table).read_text().splitlines()[1:]:
            fields = line.split()
            if fields[3] == "0A" and int(fields[1].split(":")[-1], 16) == port:
                listeners.add(fields[9])
    return listeners


def _worker_identity(record, address, proc_root):
    pid = record["pid"]
    if type(pid) is not int or pid < 1:
        raise ValueError("Invalid QA worker PID")
    address = urlsplit(address)
    if address.scheme != "http" or address.hostname != "127.0.0.1" or address.port is None:
        raise ValueError("Expected a private loopback QA worker")
    process = proc_root / str(pid)

    def running_source():
        cwd = (process / "cwd").resolve(strict=True)
        args = (process / "cmdline").read_bytes().split(b"\0")
        if cwd != Path(record["source"]).resolve(strict=True) or not any(
            [b"-m", b"uvicorn", record["application"].encode()] == args[index:index+3]
            for index in range(len(args))
        ):
            raise ValueError("QA worker cwd or application changed")
        if b"--app-dir" in args:
            raise ValueError("QA worker contains an unverified application directory")
        return cwd

    def start_marker():
        # Linux /proc/PID/stat field 22, after the parenthesized comm field.
        return (process / "stat").read_text().rsplit(")", 1)[1].split()[19]

    def occupies_socket():
        listeners = _listening_inodes(process, address.port)
        for fd in (process / "fd").iterdir():
            try:
                target = re.fullmatch(r"socket:\[(\d+)\]", str(fd.readlink()))
            except FileNotFoundError:
                continue
            if target is not None and target.group(1) in listeners:
                return True
        return False

    def entry_digest(cwd):
        module = record["application"].partition(":")[0]
        if not all(part.isidentifier() for part in module.split(".")):
            raise ValueError("Invalid QA entry point module")
        entry = Path(*module.split(".")).with_suffix(".py")
        env = (process / "environ").read_bytes().split(b"\0")
        search = next((value[len(b"PYTHONPATH="):].decode() for value in env if value.startswith(b"PYTHONPATH=")), "")
        for root in (cwd, *(Path(item) for item in search.split(":") if item)):
            candidate = root / entry
            if candidate.is_file():
                return _sha256_file(candidate)
        raise ValueError("QA entry point source could not be measured")

    marker = start_marker()
    cwd = running_source()
    if not occupies_socket():
        raise ValueError("QA worker does not own the declared listening socket")
    python_digest = _sha256_file(process / "exe")
    entry_hash = entry_digest(cwd)
    code_digest = artifact_digest(cwd)
    if entry_hash != entry_digest(cwd) or marker != start_marker() or running_source() != cwd or not occupies_socket():
        raise ValueError("QA worker changed during measurement")
    return {"tree_sha256": code_digest, "executable_sha256": python_digest,
            "entry_sha256": entry_hash, "application": record["application"], "instance": f"{pid}:{marker}"}


def measure_execution(descriptor, proc_root=Path("/proc")):
    return {name: _worker_identity(descriptor["execution"][name], descriptor[f"{name}_url"], proc_root)
            for name in ("agcore", "agtools")}
