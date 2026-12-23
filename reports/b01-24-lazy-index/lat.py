import json,glob,sys,os
for base,ds in ((sys.argv[1],sys.argv[2:]),):
  for d in ds:
    for f in sorted(glob.glob(f"{base}/{d}/*.json")):
      if f.endswith("titles.json"): continue
      r=json.load(open(f)); u=r["run"]; mu=u.get("model_usage") or []; m=mu[0] if mu else {}
      us=u.get("usage") or {}
      print(d,r["case"],r["status"],"e2e",r["seconds"],"screen_ttft",round((r.get("screen") or {}).get("first_text") or -1),"run_s",us.get("duration_seconds"),"model_ms",[x.get("duration_ms") for x in mu],"first_byte",m.get("first_byte_ms"),"prep_ms",round((us.get("duration_seconds") or 0)*1000-sum((x.get("duration_ms") or 0) for x in mu)),"calls",us.get("model_dispatches"),"tools",[t["tool_name"].split(".")[-1]+("!" if t["status"]!="completed" else "") for t in u.get("traces") or []],"in/out",us.get("input_tokens"),us.get("output_tokens"),"new",list(r["new"]),"err",(u.get("error") or {}).get("code"),r.get("while_running"))
