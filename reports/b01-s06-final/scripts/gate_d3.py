"""D07 workflow run, D08 persona and recall, other windows. Mock model."""
from lib import *
import uuid
from playwright.sync_api import sync_playwright
bad=0
def check(n,good,d=""):
    global bad; bad+=not good; print("PASS" if good else "FAIL",n,str(d)[:500],flush=True)
log=lambda:[json.loads(l) for l in open(F.parent/"stub.log")]
W=ok(c.get(B+"/workspaces")).json(); W=W.get("workspaces") or W.get("items"); w=next(x for x in W if x["name"].startswith("작업")); T=w["name"][2:]
with sync_playwright() as p:
    b=p.chromium.launch(); g=b.new_page(viewport={"width":1440,"height":900}); g.set_default_timeout(15000); errs=[]; g.on("pageerror",lambda e:errs.append(str(e)))
    runs=[]; g.on("request",lambda q:runs.append(q.post_data) if q.url.endswith("/agent/runs") else None)
    g.goto(U); g.wait_for_load_state("networkidle"); g.wait_for_timeout(800); panel=g.locator(".ax-panel")
    if not panel.count(): g.get_by_label("탐색기 펼치기").click()
    g.get_by_role("button",name="설정",exact=True).click(); g.wait_for_timeout(500); m=g.locator(".settings-modal"); print("settings background",m.evaluate("e=>getComputedStyle(e).backgroundColor") if m.count() else "none"); g.screenshot(path=str(F.parent/"shots/d3_settings.png"))
    ta=m.locator("textarea").first; ta.fill("항상 존댓말로 짧게 답한다 PERSONA-7"); m.get_by_role("button",name="저장").last.click(); g.wait_for_timeout(500)
    def send(t):
        n=g.locator(".message-assistant").count(); g.locator("textarea").first.fill(t); g.keyboard.press("Enter"); g.wait_for_function("n=>document.querySelectorAll('.message-assistant').length>n",arg=n); g.wait_for_timeout(2500)
    before=log()[-1]["sys"]; send("안녕"); check("persona is sent with the request","PERSONA-7" in runs[-1]); check("one model answer, no forced tool",log()[-1]["call"] is None)
    panel.locator(".ax-switch-btn").click(); panel.get_by_role("menuitem",name=w["name"]).click(); g.wait_for_timeout(900)
    g.locator("textarea").first.fill("/workflows"); g.keyboard.press("Enter"); g.locator(".composer-plus-submenu").get_by_text(f"점검{T}").first.click(); g.wait_for_timeout(500)
    g.screenshot(path=str(F.parent/"shots/d3_wf_form.png")); inp=g.locator(".workflow-input-popover input, .wf-input input, [class*=workflow-input] input").first
    if inp.count(): inp.fill("1+2")
    g.locator("textarea").first.fill("실행해 줘"); g.keyboard.press("Enter"); g.wait_for_timeout(4500); g.screenshot(path=str(F.parent/"shots/d3_wf_run.png")); check("workflow run is started with the workflow reference",f"flow-{T}" in runs[-1],runs[-1][:300]); print(g.locator(".message-assistant").last.inner_text()[:400])
    check("no page error",not errs,errs); b.close()
print("failed",bad)
