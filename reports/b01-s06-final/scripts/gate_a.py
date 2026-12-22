"""Gate A on the real desktop stack through the browser. The model is scripted (Mock); everything else is the product."""
import sys, traceback
from lib_a import *
from playwright.sync_api import sync_playwright
T=time.strftime("%H%M%S"); MD="# 분기 보고\n\n- 합계 1,250\n\n![원격](https://example.invalid/p.png)\n"
A=ok(c.post(B+"/workspaces/new",json={"name":f"A-{T}","root_id":"test"})).json(); BW=ok(c.post(B+"/workspaces/new",json={"name":f"B-{T}","root_id":"test"})).json()
M=ok(c.post(B+"/workspaces",json={"name":f"M-{T}"})).json()
dirA=ST/"folders"/A["name"]; assert dirA.is_dir(), list((ST/"folders").iterdir())
def put(w,path,content): return ok(c.put(f"{B}/workspaces/{w['workspace_id']}/file",json={"path":path,"content":content,"create_parents":True,"overwrite":True})).json()["file"]
res=[]; reqs=[]
def case(name):
    def deco(f):
        try: f(); res.append((name,"PASS"))
        except Exception as e:
            res.append((name,"FAIL")); print("---",name); traceback.print_exc(limit=-3); g.screenshot(path=str(S/f"shots/fail_{len(res)}.png"))
        return f
    return deco
with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(viewport={"width":1440,"height":900},accept_downloads=True); g=ctx.new_page(); errs=[]
    g.set_default_timeout(12000); g.on("pageerror",lambda e:errs.append(str(e))); g.on("request",lambda q:reqs.append(q.url)); g.on("dialog",lambda d:d.accept())
    panel=g.locator(".ax-panel"); chips=g.locator(".message-assistant, .message").last.locator(".ax-chips .ax-chip")
    def shot(n): g.screenshot(path=str(S/f"shots/a_{n}.png"))
    def ensure():
        if not panel.count(): g.get_by_label("탐색기 펼치기").click()
    def switch(ws):
        ensure(); panel.locator(".ax-switch-btn").click(); panel.get_by_role("menuitem",name=ws["name"]).click(); g.wait_for_function("n=>document.querySelector('.ax-switch-btn .ax-name')?.textContent===n",arg=ws["name"])
    def send(*steps):
        n=g.locator(".ax-chips .ax-chip").count(); g.locator("textarea").first.fill(msg("보고서를 저장해 줘.",*steps)); g.keyboard.press("Enter")
        for _ in steps: g.get_by_role("button",name="이번 작업 승인",exact=True).last.click()
        g.wait_for_function("n=>document.querySelectorAll('.message-assistant .ax-chip, .ax-chips .ax-chip').length>n",arg=n)
        g.wait_for_timeout(500)
    def tab(n): panel.get_by_role("tab",name=n,exact=True).click()
    def download():
        with g.expect_download() as d: panel.locator(".ax-viewer").get_by_label("다운로드").click()
        return Path(d.value.path()).read_bytes(), d.value.suggested_filename
    def closetab(): panel.locator(".ax-tab-close").last.click()
    g.goto(U); g.wait_for_load_state("networkidle"); g.wait_for_timeout(800)

    @case("MD create -> real save -> chip -> exact version -> download SHA equal")
    def _():
        switch(A); send(("workspace_create_file",{"path":"보고서/분기 보고.md","content":MD}))
        disk=(dirA/"보고서/분기 보고.md").read_bytes(); assert disk==MD.encode()
        g.locator(".ax-chips .ax-chip").last.click(); panel.locator(".ax-body h1",has_text="분기 보고").wait_for(); shot("viewer")
        data,name=download(); assert sha(data)==sha(disk) and name=="분기 보고.md",name
        assert not [r for r in reqs if "example.invalid" in r]; assert panel.get_by_role("button",name="편집").count()==0
    @case("deliverables tab lists it; other Workspace shows none; session return keeps tab and version")
    def _():
        closetab(); tab("산출물"); assert panel.locator(".ax-row").count()==1; shot("deliverables")
        panel.locator(".ax-row").first.click(); panel.locator(".ax-body h1").wait_for()
        switch(BW); assert g.locator(".ax-chip").count()==0; tab("산출물"); panel.get_by_text("저장이 확인된 산출물이 없습니다").wait_for()
        switch(A); panel.locator(".ax-body h1",has_text="분기 보고").wait_for(); assert g.locator(".ax-chips .ax-chip").count()==1
        assert sha(download()[0])==sha(MD)
        g.reload(); g.wait_for_load_state("networkidle"); g.locator(".ax-chips .ax-chip").last.click(); panel.locator(".ax-body h1").wait_for(); assert sha(download()[0])==sha(MD)
    @case("changed on disk right before download: refused, then open refused (버전 불일치)")
    def _():
        (dirA/"보고서/분기 보고.md").write_text("# 외부 수정\n"); 
        got=[]; g.on("download",lambda d:got.append(d)); panel.locator(".ax-viewer").get_by_label("다운로드").click()
        panel.locator(".ax-note",has_text="버전 불일치").wait_for(); g.wait_for_timeout(400); assert not got
        closetab(); tab("산출물"); g.locator(".ax-chips .ax-chip").last.click(); panel.locator(".ax-error",has_text="버전 불일치").wait_for(); shot("mismatch"); closetab()
    @case("current file: opens the disk version, edit, save, evidence, download")
    def _():
        tab("파일"); panel.locator(".ax-row",has_text="보고서").click(); panel.locator(".ax-row",has_text="분기 보고.md").click()
        panel.locator(".ax-body h1",has_text="외부 수정").wait_for(); panel.get_by_role("button",name="편집").click()
        panel.locator(".ax-editor").fill("# 화면 편집\n"); tab("파일"); panel.locator(".ax-tab [role=tab]").last.click(); assert panel.locator(".ax-editor").input_value()=="# 화면 편집\n"
        panel.get_by_role("button",name="저장").click(); panel.locator(".ax-body h1",has_text="화면 편집").wait_for()
        assert (dirA/"보고서/분기 보고.md").read_text()=="# 화면 편집\n" and sha(download()[0])==sha("# 화면 편집\n")
        tab("산출물"); panel.locator(".ax-row small.is-warn",has_text="버전 불일치").wait_for(); panel.locator(".ax-tab [role=tab]").last.click()
        panel.get_by_role("button",name="다음 메시지에 참조").click(); g.get_by_label("분기 보고.md 참조 제거").click(); closetab()
    @case("deleted file: 삭제됨 on open")
    def _():
        send(("workspace_create_file",{"path":"삭제될 문서.md","content":"# 곧 삭제\n"})); f=[i for i in c.get(f"{B}/workspaces/{A['workspace_id']}/files?recursive=true").json() if i["name"]=="삭제될 문서.md"] if False else None
        (dirA/"삭제될 문서.md").unlink(); g.locator(".ax-chips .ax-chip").last.click(); panel.locator(".ax-error",has_text="삭제됨").wait_for(); closetab()
    @case("managed file edited 4 times: first chip 버전 없음, last delivered version opens")
    def _():
        switch(M); send(("workspace_create_file",{"path":"관리.md","content":"# v1\n"})); mid=c.get(f"{B}/workspaces/{M['workspace_id']}/files").json(); 
        for n in range(2,6): put(M,"관리.md",f"# v{n}\n")
        g.locator(".ax-chips .ax-chip").first.click(); panel.locator(".ax-error",has_text="버전 없음").wait_for(); closetab()
        send(("workspace_create_file",{"path":"관리2.md","content":"# w1\n"})); put(M,"관리2.md","# w2\n")
        g.locator(".ax-chips .ax-chip").last.click(); panel.locator(".ax-body h1",has_text="w1").wait_for(); assert sha(download()[0])==sha("# w1\n"); closetab()
    @case("rejected write is not listed")
    def _():
        n=g.locator(".ax-chip").count(); g.locator("textarea").first.fill(msg("저장해 줘.",("workspace_create_file",{"path":"거절.md","content":"x"}))); g.keyboard.press("Enter")
        g.locator(".wf-approval").wait_for(); g.locator(".wf-approval button",has_text="거").last.click(); g.wait_for_timeout(3000)
        tab("산출물"); assert not panel.locator(".ax-row",has_text="거절.md").count() and g.locator(".ax-chip").count()==n
    @case("HTML and SVG shown as text, nothing runs")
    def _():
        put(BW,"x.html","<script>window.__ran=1</script><img src='https://example.invalid/h.png'>"); put(BW,"y.svg","<svg xmlns='http://www.w3.org/2000/svg' onload='window.__ran=1'/>")
        switch(BW); tab("파일")
        for n in ("x.html","y.svg"): panel.locator(".ax-row",has_text=n).click(); panel.locator(".ax-code",has_text="__ran").wait_for(); closetab()
        assert g.evaluate("window.__ran")is None and not [r for r in reqs if "example.invalid" in r]
    @case("closed Workspace: named state, reopen restores")
    def _():
        switch(M); g.locator(".ax-chips .ax-chip").last.click(); panel.locator(".ax-body").wait_for()
        panel.locator(".ax-switch-btn").click(); panel.get_by_role("menuitem",name="닫기",exact=True).click(); panel.locator(".ax-error",has_text="워크스페이스 닫힘").wait_for(); shot("closed")
        panel.locator(".ax-switch-btn").click(); panel.get_by_role("menuitem",name="다시 열기",exact=True).click(); panel.locator(".ax-body").wait_for(); closetab()
    @case("narrow screen: one column, same names told apart by text, chat input and sessions usable")
    def _():
        switch(BW); send(("workspace_create_file",{"path":"1월/요약.md","content":"# 1월\n"}),("workspace_create_file",{"path":"2월/요약.md","content":"# 2월\n"}))
        g.set_viewport_size({"width":390,"height":844}); g.wait_for_timeout(500); tab("산출물"); rows=panel.locator(".ax-row small").all_inner_texts(); assert sorted(rows)==["1월","2월"],rows; shot("narrow_list")
        panel.locator(".ax-row",has_text="2월").click(); panel.locator(".ax-body h1",has_text="2월").wait_for(); shot("narrow_view")
        box=panel.bounding_box(); comp=g.locator(".composer-area").bounding_box(); assert box["width"]==390 and box["y"]+box["height"]<=comp["y"]+1,(box,comp)
        assert g.evaluate("document.documentElement.scrollWidth")<=390
        g.get_by_label("탐색기 닫기",exact=True).last.click() if panel.count() else None; g.locator(".ax-chips .ax-chip").first.wait_for(); shot("narrow_chat"); assert sorted(g.locator(".ax-chips .ax-chip small").all_inner_texts())==["1월","2월"]
        g.set_viewport_size({"width":900,"height":800}); g.wait_for_timeout(300); g.locator(".ax-chips .ax-chip").first.click(); panel.locator(".ax-body h1").wait_for(); shot("tablet"); g.set_viewport_size({"width":1440,"height":900})
    @case("disconnected Workspace: no access, nothing served")
    def _():
        conv=f"conv-x-{T}"; w=ok(c.post(B+"/workspaces/new",json={"name":f"X-{T}","root_id":"test"})).json(); run(w["workspace_id"],conv,("workspace_create_file",{"path":"x.md","content":"x"})); [i]=items(conv)
        bad=dict(i,content_hash=sha("other")); r=get(bad); assert r.status_code==409 and r.json()["detail"]["context"]["reason"]=="version_mismatch",r.text
        ok(c.post(f"{B}/workspaces/{w['workspace_id']}/disconnect",json={})); r=get(i); assert r.status_code==404 and r.json()["detail"]["code"]=="workspace_not_found",r.text; print("after disconnect:",[x["state"] for x in items(conv)])
    @case("no page error")
    def _(): assert not errs, errs
    b.close()
print(); [print(s,n) for n,s in res]; sys.exit(any(s!="PASS" for _,s in res))
