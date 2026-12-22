from drive import *
shutil.rmtree(ST,ignore_errors=True); r=cli("start","--no-open"); d=services()["urls"]["dta"]
r=subprocess.run([sys.executable,str(N/"add_lan.py"),d],capture_output=True,text=True); print(r.stdout[-300:],r.stderr[-900:]); print((ST/"provider-registry.json").read_text()[:600] if (ST/"provider-registry.json").exists() else "none"); cli("stop")
