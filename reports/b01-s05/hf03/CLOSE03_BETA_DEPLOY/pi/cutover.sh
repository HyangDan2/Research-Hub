#!/bin/bash
set -euo pipefail
T=/tmp/close03beta; RA=/var/www/releases/agtools/close03-beta-50a0225; RC=/var/www/releases/agcore/close03-wpa-ccf2e91
B=$(ls -d /var/backups/hd2lab-close03-beta-* | tail -1)
bash $T/snap.sh > $B/snap_before.txt; cp /etc/nginx/snippets/hd2ai-beta-agtools-server.conf $B/
# A. Beta-only AGTools (:8016), own data/config paths
install -d -m 750 -o root -g pi /etc/hd2lab-agtools-beta
P=$(systemctl show hd2lab-agtools -p MainPID --value)
tr '\0' '\n' < /proc/$P/environ | grep -E '^(LANGUAGE|AGTOOLS_|KNOWLEDGE_|DOCUMENT_SERVICE_TOKEN)=' > /etc/hd2lab-agtools-beta/agtools-beta.env
printf 'PYTHONPATH=%s\nPORT=8016\nHD2_DATA_DIR=/var/lib/hd2lab-agtools-beta/data\n' $RA >> /etc/hd2lab-agtools-beta/agtools-beta.env
chmod 640 /etc/hd2lab-agtools-beta/agtools-beta.env; chown root:pi /etc/hd2lab-agtools-beta/agtools-beta.env
cat > /etc/systemd/system/hd2lab-agtools-beta.service <<U
# CLOSE-03 ADD02 REV.01: HD2AI Beta-only AGTools 50a0225 (PO UAT). Public keeps hd2lab-agtools :8006.
# Rollback: systemctl disable --now hd2lab-agtools-beta; rm this file; daemon-reload (data kept in /var/lib/hd2lab-agtools-beta).
[Unit]
Description=HD2AI Beta AGTools (close03 50a0225)
After=network.target
[Service]
User=pi
Group=pi
WorkingDirectory=$RA
EnvironmentFile=/etc/hd2lab-agtools-beta/agtools-beta.env
ExecStart=/opt/hd2lab-r32/agtools-venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8016
Restart=always
[Install]
WantedBy=multi-user.target
U
systemctl daemon-reload; systemctl enable -q --now hd2lab-agtools-beta
for i in $(seq 1 60); do c=$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8016/api/v1/tools/manifest || true); [ "$c" != 000 ] && break; sleep 1; done; echo "agtools-beta manifest(no token) $c"
# B. Beta AGCore ccf2e91 → new AGTools, own tool policy file (the shared one stays as Public reads it)
install -d -o pi -g pi /var/lib/hd2lab-agcore/close03-beta
cp -p /var/lib/hd2lab-agcore/tool_policy.json /var/lib/hd2lab-agcore/close03-beta/tool_policy.json
cat > /etc/hd2lab-agcore/agcore-close03-beta.env <<E
PYTHONPATH=$RC
AGCORE_AGTOOLS_URL=http://127.0.0.1:8016/api/v1
AGCORE_R3_OFFICE_AGTOOLS_URL=http://127.0.0.1:8016
AGCORE_TOOL_POLICY_FILE=/var/lib/hd2lab-agcore/close03-beta/tool_policy.json
E
chmod 644 /etc/hd2lab-agcore/agcore-close03-beta.env
cat > /etc/systemd/system/hd2lab-agcore.service.d/95-close03-wpa.conf <<D
# CLOSE-03 ADD02 REV.01 WP-A candidate (AGCore ccf2e9107831d2c9e0b76a3813421940df9041e8) for PO UAT; AGTools → hd2lab-agtools-beta :8016.
# Rollback: rm this file and /etc/hd2lab-agcore/agcore-close03-beta.env, daemon-reload, restart (returns to 94-b01-int03 = a362612);
# data: restore $B/agcore-state (online backups) if needed.
[Service]
WorkingDirectory=$RC
Environment=PYTHONPATH=$RC
EnvironmentFile=/etc/hd2lab-agcore/agcore-close03-beta.env
ExecStart=
ExecStart=/opt/hd2lab-close03/agcore-venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8200 --workers 1
D
systemctl daemon-reload; systemctl restart hd2lab-agcore
for i in $(seq 1 90); do c=$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8200/api/v1/health || true); [ "$c" = 200 ] && break; sleep 1; done; echo "agcore /health $c"
# C. nginx: only the Beta document route moves to :8016
sed -i 's#proxy_pass http://127.0.0.1:8006/api/v1/documents#proxy_pass http://127.0.0.1:8016/api/v1/documents#' /etc/nginx/snippets/hd2ai-beta-agtools-server.conf
grep -c 8016 /etc/nginx/snippets/hd2ai-beta-agtools-server.conf
nginx -t 2>&1 | tail -1 && systemctl reload nginx
sleep 3; bash $T/snap.sh > $B/snap_after.txt; diff $B/snap_before.txt $B/snap_after.txt || true
