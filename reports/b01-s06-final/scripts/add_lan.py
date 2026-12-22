"""Register the scripted model through the provider settings page, as a user does."""
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(); g=b.new_page(viewport={"width":1300,"height":1000}); g.goto(__import__("sys").argv[1])
    g.click('[data-nav="models"]'); g.click("#btn-add-model")
    g.fill("#m-name","LAN example"); g.select_option("#m-type","local"); g.fill("#m-url","http://192.168.0.10:8000/v1"); g.evaluate("document.querySelectorAll('details').forEach(d=>d.open=true)"); g.check("#m-private-auth"); g.select_option("#m-auth-mode","none"); g.fill("#m-model-id","lan-example")
    g.evaluate("document.querySelectorAll(\"details\").forEach(d=>d.open=true)"); g.locator("input[value=tool_calling]").first.check(); g.fill("#m-ctx","131072"); g.fill("#m-maxout","8192")
    g.click("#btn-save-model"); g.wait_for_timeout(1500)
    g.click('[data-nav="routing"]'); g.wait_for_timeout(800)
    s=g.locator('[data-route-fn="chat"]'); print(s.locator("option").all_inner_texts())
    if len(s.locator("option").all())>1: s.select_option(index=1)
    g.locator('[data-route-save="chat"]').click(); g.wait_for_timeout(1000); b.close()
