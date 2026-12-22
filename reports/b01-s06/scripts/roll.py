from lib_a import *
import sqlite3,sys
db=sqlite3.connect(f"file:{S}/{sys.argv[1]}/agcore-state/workspace.db?mode=ro",uri=True)
rows=db.execute("select f.workspace_id,f.file_id,f.name,f.content_hash,w.name,w.status from workspace_file f join workspace w using(workspace_id) where f.kind='file' and f.deleted_at is null and w.status!='deleted'").fetchall()
j=ok(c.get(B+"/workspaces")).json(); print("list shape",list(j) if isinstance(j,dict) else len(j), "active files in db",len(rows))
good=0
for w,f,n,h,wn,st in rows:
    q=c.get(f"{B}/workspaces/{w}/files/{f}/content")
    if q.status_code==200 and sha(q.content)=="sha256:"+h.removeprefix("sha256:"): good+=1
    else: print(wn,st,n,q.status_code,q.text[:120])
print("read with matching hash",good)
