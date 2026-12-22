"""CRITICAL 1: the real page inside the native window. Attachment, tool, error, deny, approve, native save. Mock model."""
from drive import *
sys.path.insert(0,str(N.parent)); from lib import msg
B=sys.argv[1]; shutil.rmtree(ST,ignore_errors=True); shutil.rmtree(OUT,ignore_errors=True); OUT.mkdir()
F=N/"folder 한글"; shutil.rmtree(F,ignore_errors=True); F.mkdir(); (F/"메모.md").write_text("# 메모\n\n승인된 예산은 1,250만원입니다.\n")
instrument(); shutil.copy(N/"ui.js",FE/"probe.js"); app=native(B); until(services); u=services()["urls"]
print(subprocess.run([sys.executable,str(N/"reg_at.py"),u["dta"]],capture_output=True,text=True))
c=httpx.Client(timeout=60,trust_env=False); w=c.post(u["ui"]+"/api/v1/workspaces/open-folder",json={"path":str(F),"name":"네이티브"}).json(); w=(w.get("workspace") or w)["workspace_id"]
P=["system_task_plan_update",{"plan":"확인","todos":[{"id":"t1","title":"확인","status":"pending"}],"contract":{"scope":"targeted","deliverables":["예산"],"completion_criteria":["확인"]}}]; R="workspace_read_file"
cfg={"name":"네이티브","attach":msg("첨부 봐 줘.",[],"첨부 확인 끝"),"read":msg("예산은?",[P,[R,{"path":"메모.md"}]],"승인된 예산은 1,250만원입니다. 읽기 확인 끝"),
 "missing":msg("없는 파일.",[P,[R,{"path":"없음.md"}]],"없습니다"),"deny":msg("저장.",[["workspace_create_file",{"path":"거절.md","content":"x"}]],"저장했습니다"),"save":msg("저장.",[["workspace_create_file",{"path":"결과/보고.md","content":"# 보고\n예산 1,250만원\n"}]],"저장했습니다")}
time.sleep(2); 
a=c.get(u["ui"]+"/api/v1/health").status_code; got.clear(); (FE/"probe-config.json").write_text(json.dumps(cfg))
stage("ui-done",240)
for _,g in got: print(json.dumps(g,ensure_ascii=False)[:900])
runs=[json.loads(l) for l in open(N.parent.parent/"stub.log")][-14:]; print("model saw tools:",sorted({t for r in runs for t in r.get("tools",[])})[:60])
print("denied file absent",not (F/"거절.md").exists(),"| saved",(F/"결과/보고.md").exists(),"| native download equal",[(p.name,p.read_bytes()==(F/"결과/보고.md").read_bytes()) for p in OUT.iterdir()])
pids=services()["pids"]; app.send_signal(signal.SIGTERM); app.wait(20); time.sleep(6); print("left",[n for n,p in pids.items() if psutil.pid_exists(p)])
