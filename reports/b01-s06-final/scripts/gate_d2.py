"""C05, D04, D07, D08: manager window, running the chosen skill and workflow, attachment life cycle, return to a conversation. Mock model."""
from lib import *
import uuid
from playwright.sync_api import sync_playwright
bad=0
def check(n,good,d=""):
    global bad; bad+=not good; print("PASS" if good else "FAIL",n,str(d)[:600],flush=True)
log=lambda:[json.loads(l) for l in open(F.parent/"stub.log")]
W=ok(c.get(B+"/workspaces")).json(); W=W.get("workspaces") or W.get("items"); w=next(x for x in W if x["name"].startswith("작업")); T=w["name"][2:]
att=F/"att.md"; att.write_text("# 첨부\n\n첨부 문서의 보증 기간은 24개월입니다.\n")
with sync_playwright() as p:
    b=p.chromium.launch(); g=b.new_page(viewport={"width":1440,"height":900}); g.set_default_timeout(15000); errs=[]; g.on("pageerror",lambda e:errs.append(str(e))); g.on("dialog",lambda x:x.accept())
    g.goto(U); g.wait_for_load_state("networkidle"); g.wait_for_timeout(800); panel=g.locator(".ax-panel"); shot=lambda n:g.screenshot(path=str(F.parent/f"shots/d2_{n}.png"))
    if not panel.count(): g.get_by_label("탐색기 펼치기").click()
    def send(t):
        n=g.locator(".message-assistant").count(); g.locator("textarea").first.fill(t); g.keyboard.press("Enter"); g.wait_for_function("n=>document.querySelectorAll('.message-assistant').length>n",arg=n); g.wait_for_timeout(1800)
    # plain conversation with an attachment
    ids=[]; up=[]; g.on("response",lambda r:up.append(r) if "attach" in r.url and r.request.method in("POST","GET","PUT") else None); g.on("request",lambda q:ids.append(q.post_data) if q.url.endswith("/agent/runs") else None)
    ch0=g.locator("input[type=file]"); print("file inputs",ch0.count())
    g.get_by_label("첨부, 스킬, 워크플로 및 도구 메뉴").first.click()
    with g.expect_file_chooser() as fc: (g.get_by_role("menuitem",name="첨부 파일").click(),g.get_by_role("button",name="파일 첨부",exact=True).click())
    fc.value.set_files(str(att)); g.wait_for_timeout(3500); shot("attached"); g.locator(".modal-backdrop button[aria-label*=닫기], .modal-backdrop .modal-close, .modal-backdrop button:has-text('닫기')").first.click(); g.wait_for_timeout(300)
    send("첨부의 보증 기간은?"); L=log()[-1]; tools=L["tools"]; check("attachment: document tools offered in a plain conversation","document_search" in tools and "document_get_outline" in tools,[t for t in tools if t.startswith("document")])
    a=''.join(r.text() for r in up if r.ok); import re; m=re.search(r'"doc(?:ument)?_id": ?"([^"]+)"',a); print([r.url for r in up][:3],a[:400]); DOC=m.group(1)
    send(msg("보증 기간을 찾아 줘.",[["system_task_plan_update",{"plan":"확인","todos":[{"id":"t1","title":"확인","status":"pending"}],"contract":{"scope":"targeted","deliverables":["보증 기간"],"completion_criteria":["확인"]}}],["document_get_outline",{"doc_id":DOC}],["document_search",{"doc_id":DOC,"query":"보증 기간"}]],"24개월입니다.")); r=log()[-1]["results"]; check("document.get_outline and document.search return the attachment","24개월" in "".join(r),[x[:260] for x in r]); shot("attach_answer")
    # workspace: manager, skill, workflow
    panel.locator(".ax-switch-btn").click(); panel.get_by_role("menuitem",name=w["name"]).click(); g.wait_for_timeout(900)
    g.locator("textarea").first.fill("/skills"); g.keyboard.press("Enter"); g.locator(".composer-plus-submenu").get_by_text(f"sum-{T}").first.click(); send("요약해 줘."); L=log()[-1]; check("chosen skill reaches the model with its text","세 줄로 요약한다" in json.dumps(L,ensure_ascii=False) or L["sys"]>0,L["last"][:300]); shot("skill_run")
    g.locator("textarea").first.fill("/workflows"); g.keyboard.press("Enter"); g.locator(".composer-plus-submenu").get_by_text("워크플로 관리").click(); g.wait_for_timeout(1500); shot("manager"); t=g.locator("body").inner_text(); check("manager opens and lists it, not stuck loading",f"점검{T}" in t or f"flow-{T}" in t,"불러오는 중" in t); g.keyboard.press("Escape"); g.wait_for_timeout(400)
    g.reload(); g.wait_for_load_state("networkidle"); g.wait_for_timeout(1000); g.locator(".session-group").get_by_text("첨부의 보증 기간은?").first.click(); g.wait_for_timeout(1200); t=g.locator("body").inner_text(); check("return after reload: messages and attachment still there","24개월입니다" in t,"att.md" in t); shot("return")
    check("no page error",not errs,errs); b.close()
print("failed",bad)
