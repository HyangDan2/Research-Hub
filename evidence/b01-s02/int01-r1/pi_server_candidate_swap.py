"""WO-B01-S02-INT01-R1 WP-02: swap the isolated Pi server candidate (transient units) to the S02 components.

Runs ON the Pi as root (sudo python3). Touches only the three isolated candidate units created in B01 INT02/INT03:
  hd2lab-gw-int03-cand   Gateway  rel-eb65ebc     -> rel-70eb0c3    (UDS /run/hd2lab-gw-int03/api.sock)
  hd2lab-int05-agtools   AGTools  agtools-a3fa49a -> agtools-320cd1d (:18006)
  hd2lab-int05-agcore    AGCore   agcore-a362612  -> agcore-fcf831e  (:18200)
Production Beta/Public AGCore, the shared Gateway, AGTools and nginx are not touched. Each unit is recreated from its
own transient unit file with only the code path (and its env file) changed; the old files are kept for rollback
(``--rollback`` swaps back). Every venv is reused: no dependency file changed between the old and the new SHAs.
"""
import shlex, shutil, subprocess, sys, time
from pathlib import Path

B = "/var/lib/hd2lab-int05-beta"; G = "/var/lib/hd2lab-int03-cand"
SWAP = {
    "hd2lab-gw-int03-cand": ("B01 S02 INT01-R1 isolated Gateway (candidate 70eb0c3)",
                             {f"{G}/rel-eb65ebc": f"{G}/rel-70eb0c3"}),
    "hd2lab-int05-agtools": ("B01 S02 INT01-R1 Server Candidate AGTools 320cd1d",
                             {f"{B}/agtools-a3fa49a": f"{B}/agtools-320cd1d", f"{B}/agtools.env": f"{B}/agtools-320cd1d.env"}),
    "hd2lab-int05-agcore": ("B01 S02 INT01-R1 Server Candidate AGCore fcf831e",
                            {f"{B}/agcore-a362612.env": f"{B}/agcore-fcf831e.env", f"{B}/agcore-a362612": f"{B}/agcore-fcf831e"}),
}
ROLLBACK = "--rollback" in sys.argv
BACKUP = Path(B) / "unit-backup-int01-r1"


def run(*cmd):
    print("+", " ".join(cmd), flush=True)
    return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout


def props(unit_text, mapping):
    out, cmd = [], None
    section = None
    for line in unit_text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("["):
            section = line
            continue
        key, _, value = line.partition("=")
        if section != "[Service]" or value == "":
            continue  # empty value = reset line of a transient unit
        for old, new in mapping.items():
            value = value.replace(old, new)
        if key == "ExecStart":
            cmd = shlex.split(value)
        else:
            out.append(f"{key}={value}")
    return out, cmd


def env_copy(src, dst, old, new):
    if not Path(dst).exists():
        shutil.copy2(src, dst)
        text = Path(dst).read_text().replace(old, new)
        Path(dst).write_text(text)
        shutil.copystat(src, dst)
        st = Path(src).stat(); import os; os.chown(dst, st.st_uid, st.st_gid)


if not ROLLBACK:
    env_copy(f"{B}/agcore-a362612.env", f"{B}/agcore-fcf831e.env", f"{B}/agcore-a362612", f"{B}/agcore-fcf831e")
    env_copy(f"{B}/agtools.env", f"{B}/agtools-320cd1d.env", f"{B}/agtools-a3fa49a", f"{B}/agtools-320cd1d")
    BACKUP.mkdir(exist_ok=True)

plans = {}
for unit, (desc, mapping) in SWAP.items():
    if ROLLBACK:
        text = (BACKUP / f"{unit}.service").read_text()
        desc = next(l.split("=", 1)[1] for l in text.splitlines() if l.startswith("Description="))
        mapping = {}
    else:
        src = Path(f"/run/systemd/transient/{unit}.service")
        text = src.read_text()
        if not (BACKUP / f"{unit}.service").exists():
            shutil.copy2(src, BACKUP / f"{unit}.service")
    plans[unit] = (desc,) + props(text, mapping)

for unit in ("hd2lab-int05-agcore", "hd2lab-int05-agtools", "hd2lab-gw-int03-cand"):
    subprocess.run(["systemctl", "stop", unit], check=False)
time.sleep(1)
for unit in ("hd2lab-gw-int03-cand", "hd2lab-int05-agtools", "hd2lab-int05-agcore"):
    desc, plist, cmd = plans[unit]
    args = ["systemd-run", f"--unit={unit}", f"--description={desc}"]
    for p in plist:
        args += ["-p", p]
    run(*args, "--", *cmd)
    time.sleep(2)
for unit in plans:
    print(unit, run("systemctl", "is-active", unit).strip(), run("systemctl", "show", "-p", "WorkingDirectory", unit).strip())
