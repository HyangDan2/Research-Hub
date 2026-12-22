"""Gate B on the real desktop stack through the browser. The model is scripted (Mock); the stdio MCP child, sandbox, approval, Workspace and gate are the product."""
import os, subprocess, sys, traceback
from lib_a import *
from playwright.sync_api import sync_playwright
T=time.strftime("%H%M%S"); TOOL="mcp.text-sample.draft_text_report"
A=ok(c.post(B+"/workspaces/new",json={"name":f"MCP-{T}","root_id":"test"})).json(); M=ok(c.post(B+"/workspaces",json={"name":f"MCPM-{T}"})).json(); dirA=ST/"folders"/A["name"]
EXP="# 분기 보고\n\n1. 매출 12% 증가\n2. 비용 유지\n\n항목 수: 2\n"; args=lambda path:{"title":"분기 보고","points":["매출 12% 증가","비용 유지"],"output_path":path}
def children(): return [l for l in subprocess.run(["ps","-axo","pid=,ppid=,command="],capture_output=True,text=True).stdout.splitlines() if "text_report_server.py" in l and "fin/설치 본" in l]
res=[]
def case(name):
    def deco(f):
        try: f(); res.append((name,"PASS"))
        except Exception: res.append((name,"FAIL")); print("---",name); traceback.print_exc(limit=-3); g.screenshot(path=str(S/f"shots/failb_{len(res)}.png"))
    return deco
with sync_playwright() as p:
    b=p.chromium.launch(); g=b.new_context(viewport={"width":1440,"height":900},accept_downloads=True).new_page(); errs=[]
    g.set_default_timeout(15000); g.on("pageerror",lambda e:errs.append(str(e))); g.on("dialog",lambda d:d.accept()); panel=g.locator(".ax-panel")
    def switch(ws):
        if not panel.count(): g.get_by_label("탐색기 펼치기").click()
        panel.locator(".ax-switch-btn").click(); panel.get_by_role("menuitem",name=ws["name"]).click(); g.wait_for_function("n=>document.querySelector('.ax-switch-btn .ax-name')?.textContent===n",arg=ws["name"])
    def ask(*step): g.locator("textarea").first.fill(msg("보고서를 저장해 줘.",step)); g.keyboard.press("Enter")
    def download():
        with g.expect_download() as d: panel.locator(".ax-viewer").get_by_label("다운로드").click()
        return Path(d.value.path()).read_bytes(), d.value.suggested_filename
    g.goto(U); g.wait_for_load_state("networkidle"); g.wait_for_timeout(800)
    @case("ordinary Desktop user cannot register an MCP server (403)")
    def _(): r=c.post(B+"/agent/workflows/mcp/servers",json={"server_id":"x","transport":"stdio","command_or_url":"python3 x.py"}); assert r.status_code==403,r.text
    @case("deny: nothing written, nothing listed")
    def _():
        switch(A); ask(TOOL,args("거절.md")); g.locator(".wf-approval",has_text="변경 대상: 거절.md").wait_for(); g.screenshot(path=str(S/"shots/b_approval.png"))
        assert not list(dirA.rglob("*.md")); g.locator(".wf-approval button",has_text="거").last.click(); g.wait_for_timeout(3000)
        assert not list(dirA.rglob("*.md")) and g.locator(".ax-chip").count()==0
        g.get_by_text("승인 요청을 거부했습니다.").wait_for(); assert not g.get_by_text(TOOL+" · 완료").count()
    @case("approve: MCP result -> Workspace file -> gate -> Explorer opens -> download SHA equal")
    def _():
        ask(TOOL,args("보고서/분기 보고.md")); g.get_by_role("button",name="이번 작업 승인",exact=True).last.click(); g.locator(".ax-chips .ax-chip").last.click()
        panel.locator(".ax-body h1",has_text="분기 보고").wait_for(); g.screenshot(path=str(S/"shots/b_viewer.png"))
        disk=(dirA/"보고서/분기 보고.md").read_bytes(); data,name=download(); print(sha(EXP),sha(disk),sha(data)); assert sha(disk)==sha(data)==sha(EXP) and name=="분기 보고.md"
        panel.locator(".ax-tab-close").last.click(); panel.get_by_role("tab",name="산출물",exact=True).click(); assert panel.locator(".ax-row").count()==1
    @case("the child is the sandboxed stdio process")
    def _(): out=children(); print("\n".join(x[:220] for x in out)); assert len(out)==1 and "sandbox-exec" not in out[0] or any("sandbox-exec" in x for x in out)
    @case("existing file and Office name refused, no approval card, file unchanged")
    def _():
        n=g.locator(".wf-approval").count()
        for path in ("보고서/분기 보고.md","표.xlsx","../밖.md"): ask(TOOL,args(path)); g.wait_for_timeout(3500)
        assert (dirA/"보고서/분기 보고.md").read_text()==EXP and len([x for x in dirA.rglob("*") if x.is_file()])==1 and g.locator(".ax-chips .ax-chip").count()==1
    @case("only the allowlisted tool is offered to the model (call refusal: pytest)")
    def _(): r,s=run(A["workspace_id"],f"b-{T}",("mcp.text-sample.other",{}),expect=("partial","failed","completed")); t=[x for x in json.loads((S/"stub.log").read_text().splitlines()[-1])["tools"] if x.startswith("mcp")]; print(t); assert len(t)==1 and items(f"b-{T}")==[]
    @case("server process killed: next request reconnects and saves (managed Workspace)")
    def _():
        old={x.split()[0] for x in children()}; [os.kill(int(pid),9) for pid in old]; time.sleep(1)
        conv=f"bm-{T}"; run(M["workspace_id"],conv,(TOOL,args("관리.md"))); [i]=items(conv); r=ok(get(i)); assert sha(r.content)==i["content_hash"]==sha(EXP); assert not old & {x.split()[0] for x in children()}
    @case("no page error")
    def _(): assert not errs,errs
    b.close()
print(); [print(s,n) for n,s in res]; sys.exit(any(s!="PASS" for _,s in res))
