"""Consistent copy of a tree: SQLite files via the online backup API, other files copied; -wal/-shm skipped. Prints a manifest."""
import hashlib, os, shutil, sqlite3, sys
src, dst = sys.argv[1], sys.argv[2]
skip = set(sys.argv[3].split(",")) if len(sys.argv) > 3 and sys.argv[3] else set()
for root, dirs, files in os.walk(src):
    rel = os.path.relpath(root, src)
    if any(rel == s or rel.startswith(s + os.sep) for s in skip):
        continue
    os.makedirs(os.path.join(dst, rel), exist_ok=True)
    for f in files:
        if f.endswith(("-wal", "-shm")):
            continue
        a, b = os.path.join(root, f), os.path.join(dst, rel, f)
        with open(a, "rb") as fh:
            head = fh.read(16)
        if head == b"SQLite format 3\x00":
            s = sqlite3.connect(f"file:{a}?mode=ro", uri=True); d = sqlite3.connect(b)
            s.backup(d); ok = d.execute("pragma integrity_check").fetchone()[0]; d.close(); s.close()
            print("sqlite", os.path.join(rel, f), ok)
        else:
            shutil.copy2(a, b)
        st = os.stat(a); os.chown(b, st.st_uid, st.st_gid)
