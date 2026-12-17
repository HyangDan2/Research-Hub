import json, os, sqlite3, sys
out = {}
for root, _, files in os.walk(sys.argv[1]):
    for f in files:
        p = os.path.join(root, f)
        try:
            with open(p, "rb") as fh:
                if fh.read(16) != b"SQLite format 3\x00":
                    continue
            c = sqlite3.connect(f"file:{p}?mode=ro", uri=True)
            out[os.path.relpath(p, sys.argv[1])] = {"user_version": c.execute("pragma user_version").fetchone()[0],
                "schema": sorted(r[0] for r in c.execute("select sql from sqlite_master where sql is not null")),
                "rows": {t: c.execute(f'select count(*) from "{t}"').fetchone()[0] for (t,) in c.execute("select name from sqlite_master where type='table' and name not like '%fts%'")}}
        except Exception as e:
            out[os.path.relpath(p, sys.argv[1])] = {"error": type(e).__name__}
json.dump(out, sys.stdout, indent=1, sort_keys=True)
