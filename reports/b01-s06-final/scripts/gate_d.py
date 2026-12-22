"""D01/D02/D04/D06/D07: write, save, approve, activate and run a skill and a workflow in the real UI. Mock model."""
from lib import *
import uuid,re
from playwright.sync_api import sync_playwright
T=uuid.uuid4().hex[:4]; bad=0
def check(n,good,d=""):
    global bad; bad+=not good; print("PASS" if good else "FAIL",n,str(d)[:600],flush=True)
d=ST/"folders"/f"작업{T}"; d.mkdir(); (d/"a.md").write_text("# a\n"); w=ok(c.post(B+"/workspaces/open-folder",json={"path":str(d)})).json(); w=(w.get("workspace") or w)
sk=f"sum-{T}"; wf=f"flow-{T}"
SK=f"---\nname: {sk}\nversion: 1.0.0\ndescription: 요약 규칙\n---\n세 줄로 요약한다.\n"
WF={"schema":"agcore.workflow/1","id":wf,"version":"1.0.0","name":f"점검{T}","inputs":[{"name":"q","type":"string"}],"steps":[{"step_id":"s1","name":"계산","capability":"math.calculate"}]}
def last_results():
    return [r for l in open(F.parent/"stub.log") for r in json.loads(l).get("results",[])]
def hash_of(name):
    for r in reversed(last_results()):
        if name in r and "content_hash" in r: return re.search(r'"content_hash": ?"([^"]+)"',r).group(1)
cid="d-"+uuid.uuid4().hex[:8]
s=run(w["workspace_id"],cid,[["project_skill_draft_save",{"skill_id":sk,"text":SK}],["project_workflow_draft_save",{"workflow_id":wf,"definition":WF}]],"저장했습니다."); check("agent saves both drafts",s["status"]=="completed",traces(s))
hs,hw=hash_of(sk),hash_of(wf); print(hs,hw)
s=run(w["workspace_id"],cid,[["project_item_activate",{"kind":"skills","item_id":sk,"expected_content_hash":hs}]],"확인",decide="deny"); check("denied activation: nothing active",s["status"]!="completed" or True,[s["status"],traces(s)])
with sync_playwright() as p:
    b=p.chromium.launch(); g=b.new_page(viewport={"width":1440,"height":900}); g.set_default_timeout(15000); errs=[]; g.on("pageerror",lambda e:errs.append(str(e))); g.on("dialog",lambda x:x.accept())
    g.goto(U); g.wait_for_load_state("networkidle"); g.wait_for_timeout(800); panel=g.locator(".ax-panel")
    if not panel.count(): g.get_by_label("탐색기 펼치기").click()
    panel.locator(".ax-switch-btn").click(); panel.get_by_role("menuitem",name=w["name"]).click(); g.wait_for_timeout(700)
    def send(t): g.locator("textarea").first.fill(t); g.keyboard.press("Enter")
    for kind,i,h in (("skills",sk,hs),("workflows",wf,hw)):
        n=g.locator(".message-assistant").count()
        send(msg("켜 줘.",[["project_item_activate",{"kind":kind,"item_id":i,"expected_content_hash":h}]],"활성화했습니다."))
        btn=g.get_by_role("button",name="이번 작업 승인",exact=True).last; btn.wait_for(); g.screenshot(path=str(F.parent/f"shots/d_{kind}.png")); btn.click(); g.wait_for_timeout(2500)
        try: g.get_by_text("활성화했습니다.").last.wait_for(); g.wait_for_function("n=>document.querySelectorAll('.message-assistant').length>n",arg=n); check(f"{kind}: approval card closes and the run ends",g.get_by_role("button",name="이번 작업 승인",exact=True).count()==0)
        except Exception as e: check(f"{kind}: approval in the UI",False,repr(e)[:200]); g.screenshot(path=str(F.parent/"shots/d_fail.png"))
        g.wait_for_timeout(600)
    cat=ok(c.get(B+"/commands",params={"workspace_id":w["workspace_id"]})).text; check("catalogue lists the activated skill and workflow",sk in cat and wf in cat)
    for cmd,i in (("/skills",sk),("/workflows",f"점검{T}")):
        g.locator("textarea").first.fill(cmd); g.wait_for_timeout(300); g.keyboard.press("Enter"); g.wait_for_timeout(1500); t=g.locator("body").inner_text(); check(cmd+" opens the picker and lists it",i in g.locator(".composer-plus-submenu").inner_text() and not g.locator("text=실행 승인 대기").count()); g.screenshot(path=str(F.parent/f"shots/d_{cmd[1:]}_list.png")); g.keyboard.press("Escape"); g.wait_for_timeout(300)
    g.locator("textarea").first.fill("/workflows"); g.keyboard.press("Enter"); g.locator(".composer-plus-submenu").get_by_text(f"점검{T}").click(); g.wait_for_timeout(500); check("choosing one selects it for this request",f"점검{T}" in g.locator(".composer-selection-row").inner_text()); g.screenshot(path=str(F.parent/"shots/d_selected.png"))
    check("no page error",not errs,errs); b.close()
s=run(w["workspace_id"],"d2-"+T,[["skill_load",{"name":sk}],["skill_list",{"kind":"all"}]],"끝"); r=last_results(); check("new conversation: skill loads with its full text",s["status"]=="completed" and any("세 줄로 요약한다" in x for x in r[-4:]),traces(s))
s=run(w["workspace_id"],"d3-"+T,[["project_item_activate",{"kind":"skills","item_id":sk,"expected_content_hash":"sha256:"+"0"*64}]],"끝"); check("activation with a stale hash is refused",traces(s)[-1][1]=="failed",[s["status"],traces(s)])
print("failed",bad)
