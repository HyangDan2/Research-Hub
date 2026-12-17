"""Run with the AGTools 50a0225 release on PYTHONPATH and HD2_DATA_DIR=<Beta copy>. Removes every document the Beta
service cannot access (tenant public_tenant) with AGTools' verified physical delete, then the Public search log rows."""
import os, sqlite3, sys
from app.config import settings
assert str(settings.DATA_DIR) == os.environ["HD2_DATA_DIR"] and "agtools-beta" in str(settings.DATA_DIR)
from app.services.parser_service import DocumentService
db = sqlite3.connect(settings.DATABASE_PATH)
ids = [r[0] for r in db.execute("select document_id from documents where tenant_id='public_tenant'")]
db.close()
res = {i: DocumentService.delete_document(i)[0] for i in ids}
print("deleted", res)
db = sqlite3.connect(settings.DATABASE_PATH)
n = db.execute("delete from search_engine_logs where tenant_id='public_tenant'").rowcount; db.commit()
print("public search log rows removed", n)
assert all(v == "deleted" for v in res.values()), res
t = db.execute("delete from documents where tenant_id='public_tenant' and status='deleted'").rowcount; db.commit()
print("public tombstones removed (verified deletes only)", t)
db.execute("vacuum")
print("remaining", db.execute("select tenant_id, status, count(*) from documents group by 1,2").fetchall())
print("public rows left", db.execute("select count(*) from documents where tenant_id='public_tenant' and status not in ('deleted')").fetchone()[0])
