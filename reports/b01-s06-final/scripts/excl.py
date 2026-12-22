from lib import *
import uuid,os
from playwright.sync_api import sync_playwright
T="큰파일-"+uuid.uuid4().hex[:4]; d=F/"state"/"folders"/T; d.mkdir(); (d/"a.md").write_text("# a\n"); (d/"큰.bin").write_bytes(os.urandom(1024)*(51*1024))
w=ok(c.post(B+"/workspaces/open-folder",json={"path":str(d)})).json(); time.sleep(3)
with sync_playwright() as p:
    b=p.chromium.launch(); g=b.new_page(viewport={"width":1440,"height":900}); g.set_default_timeout(12000); g.goto(U); g.wait_for_load_state("networkidle"); g.wait_for_timeout(800)
    panel=g.locator(".ax-panel")
    if not panel.count(): g.get_by_label("탐색기 펼치기").click()
    panel.locator(".ax-switch-btn").click(); panel.get_by_role("menuitem",name=T).click(); print("PASS",panel.locator(".ax-note").inner_text()); g.screenshot(path=str(F.parent/"shots/excl.png")); b.close()
