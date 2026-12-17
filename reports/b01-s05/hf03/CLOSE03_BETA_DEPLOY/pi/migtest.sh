#!/bin/bash
set -euo pipefail
B=$(ls -d /var/backups/hd2lab-close03-beta-* | tail -1); M=/var/tmp/close03-migtest; rm -rf $M; mkdir -p $M
cp -a $B/agcore-state $M/state; chown -R pi:pi $M
P=$(systemctl show hd2lab-agcore -p MainPID --value)
tr '\0' '\n' < /proc/$P/environ | grep -E '^(AGCORE_|AGTOOLS_|PYTHON|PORT|LANG)' | sed "s#/var/lib/hd2lab-agcore#$M/state#g" \
 | grep -vE '^(AGCORE_AGTOOLS_URL|AGCORE_BETA_GATEWAY_TOKEN_FILE|PYTHONPATH)=' > $M/env
printf 'AGCORE_STATE_DIR=%s\nAI_GATEWAY_SOCKET=%s\nAGCORE_AGTOOLS_URL=http://127.0.0.1:9/api/v1\nPYTHONPATH=/var/www/releases/agcore/close03-wpa-ccf2e91\n' "$M/state" "$M/nogw.sock" >> $M/env
chmod 600 $M/env
python3 /tmp/close03beta/schema.py $M/state > $M/schema_before.json
systemd-run -q --unit=close03-migtest -p User=pi -p PrivateNetwork=yes -p EnvironmentFile=$M/env -p WorkingDirectory=/var/www/releases/agcore/close03-wpa-ccf2e91 \
  /opt/hd2lab-close03/agcore-venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 18299 --workers 1
sleep 30; MP=$(systemctl show close03-migtest -p MainPID --value)
nsenter -t $MP -n python3 -c "
import urllib.request,json
for p in ('/api/v1/health',):
  r=urllib.request.urlopen('http://127.0.0.1:18299'+p,timeout=20); b=json.load(r); print(p,r.status,{k:b.get(k) for k in ('status','gateway_connected','version')})"
systemctl stop close03-migtest
journalctl -u close03-migtest --no-pager -o cat | grep -iE "error|traceback|migrat|alter" | head -15 || true
python3 /tmp/close03beta/schema.py $M/state > $M/schema_after.json
python3 - $M <<'P'
import json,sys
a=json.load(open(sys.argv[1]+"/schema_before.json")); b=json.load(open(sys.argv[1]+"/schema_after.json"))
for k in sorted(set(a)|set(b)):
    x,y=a.get(k,{}),b.get(k,{})
    add=sorted(set(y.get("schema",[]))-set(x.get("schema",[]))); rem=sorted(set(x.get("schema",[]))-set(y.get("schema",[])))
    rows={t:(x.get("rows",{}).get(t),n) for t,n in y.get("rows",{}).items() if x.get("rows",{}).get(t)!=n}
    if add or rem or rows or x.get("user_version")!=y.get("user_version") or k not in a:
        print("CHANGED",k,"new" if k not in a else "", "uv",x.get("user_version"),"->",y.get("user_version"),"rows",rows)
        for s in add: print("  +",s[:160])
        for s in rem: print("  -",s[:160])
print("files before",len(a),"after",len(b))
P
for f in runtime_config.json tool_policy.json; do cmp -s $B/agcore-state/$f $M/state/$f && echo "$f unchanged" || echo "$f changed"; done
