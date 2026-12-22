from drive import *
B=sys.argv[1]; shutil.rmtree(ST,ignore_errors=True); shutil.rmtree(OUT,ignore_errors=True); OUT.mkdir()
F=N/"folder 한글"; shutil.rmtree(F,ignore_errors=True); F.mkdir(); (F/"메모.md").write_bytes("# 메모\n예산 1250\n".encode()+os.urandom(3_500_000)); big=F/"큰 자료.bin"; big.write_bytes(b"small")
instrument(); app=native(B); until(services); u=services()["urls"]["ui"]; print("ui",u,"state",services()["state_dir"])
c=httpx.Client(timeout=60,trust_env=False); w=c.post(u+"/api/v1/workspaces/open-folder",json={"path":str(F)}).json(); w=(w.get("workspace") or w)["workspace_id"]
fid=until(lambda:next((i["file_id"] for i in c.get(f"{u}/api/v1/workspaces/{w}/files",params={"recursive":True}).json().get("items",[]) if i["name"]=="큰 자료.bin"),None))
blk=os.urandom(1<<20)
with open(big,"wb") as h:
    for i in range(160): h.write(i.to_bytes(4,"big")+blk[4:])
    h.write(b"z"*123)
want=sha(big); time.sleep(1); s=watch(app.pid)
(FE/"probe-config.json").write_text(json.dumps({"stages":["base64"] if "base64" in sys.argv else ["x"],"sha":want,"url":f"/api/v1/workspaces/{w}/files/{fid}/content"}))
t0,ipc=stage("ipc"); print(json.dumps(ipc,ensure_ascii=False,indent=1))
print('attachment equal',ipc['pick_files'].get('sha')==sha(F/'메모.md'))
t1,st=stage("stream"); print("stream",st["r"],"bytes ok",(OUT/"큰 자료.bin").exists() and sha(OUT/"큰 자료.bin")==want,"RSS MiB (before, peak)",peak(s,t0,t1))
print("cancel",stage("cancel")[1]["r"]); print("settings",stage("settings")[1]["r"]); 
if "base64" in sys.argv: a=stage("base64-begin")[0]; b,r=stage("base64",120); print("base64",r["r"],"ok",(OUT/"base64.bin").exists() and sha(OUT/"base64.bin")==want,"RSS MiB (before, peak)",peak(s,a,b))
print("saved dir",sorted(p.name for p in OUT.iterdir())); old=services()["pids"]
print("restart",stage("restart")[1]["r"]); print("page after restart",stage("reloaded")[1]); new=services()["pids"]; print("new processes",set(old.values()).isdisjoint(new.values()),"old gone",not any(psutil.pid_exists(p) for p in old.values()))
app.send_signal(signal.SIGTERM); app.wait(20); time.sleep(6); print("after SIGTERM of the host: services left",[n for n,p in new.items() if psutil.pid_exists(p)])
