"""C07: sidebar conversation groups in the real UI. Mock model."""
from lib import *
import uuid
from playwright.sync_api import sync_playwright
T=uuid.uuid4().hex[:4]; W=[ok(c.post(B+"/workspaces/new",json={"name":f"{n}-{T}","root_id":"test"})).json() for n in ("가나","다라")]
bad=0
def check(n,okk,d=""):
    global bad; bad+=not okk; print("PASS" if okk else "FAIL",n,d)
with sync_playwright() as p:
    b=p.chromium.launch(); g=b.new_page(viewport={"width":1440,"height":900}); g.set_default_timeout(12000); errs=[]; g.on("pageerror",lambda e:errs.append(str(e)))
    g.goto(U); g.wait_for_load_state("networkidle"); g.wait_for_timeout(800)
    panel=g.locator(".ax-panel"); 
    if not panel.count(): g.get_by_label("탐색기 펼치기").click()
    def switch(w): panel.locator(".ax-switch-btn").click(); panel.get_by_role("menuitem",name=w["name"]).click(); g.wait_for_function("n=>document.querySelector('.ax-switch-btn .ax-name')?.textContent===n",arg=w["name"])
    def send(t): 
        n=g.locator(".message-assistant").count(); g.locator("textarea").first.fill(t); g.keyboard.press("Enter"); g.wait_for_function("n=>document.querySelectorAll('.message-assistant').length>n",arg=n); g.wait_for_timeout(1200)
    grp=lambda n:g.locator(".session-group").filter(has_text=n)
    send("일반 대화 하나")
    for w,t in zip(W,("사과 요약","바나나 요약")): switch(w); send(t)
    print([x.replace("\n"," | ")[:90] for x in g.locator(".session-group").all_inner_texts()])
    check("three groups, each conversation in its own", "사과" in grp(W[0]["name"]).inner_text() and "바나나" in grp(W[1]["name"]).inner_text() and "사과" not in grp(W[1]["name"]).inner_text())
    head=grp(W[0]["name"]).locator("button[aria-expanded]").first; g.screenshot(path=str(F.parent/"shots/c07_open.png"))
    head.click(); check("collapse",head.get_attribute("aria-expanded")=="false" and "사과" not in grp(W[0]["name"]).inner_text())
    s=g.get_by_placeholder("검색").first; s.fill("사과"); g.wait_for_timeout(300); check("search shows a hit inside a collapsed group","사과" in g.locator(".session-group").first.inner_text() and g.locator("text=바나나 요약").locator("visible=true").count()<=1); g.screenshot(path=str(F.parent/"shots/c07_search.png")); s.fill(""); g.wait_for_timeout(200)
    head.click(); g.locator(".session-group").get_by_text("사과 요약").first.click(); g.wait_for_function("n=>document.querySelector('.ax-switch-btn .ax-name')?.textContent===n",arg=W[0]["name"]); check("choosing a conversation switches the explorer",True)
    g.set_viewport_size({"width":390,"height":844}); g.wait_for_timeout(500); g.screenshot(path=str(F.parent/"shots/c07_narrow.png")); check("no sideways scroll at 390 px",g.evaluate("document.documentElement.scrollWidth<=innerWidth"))
    check("no page errors",not errs,errs[:2]); b.close()
print("failed",bad)
