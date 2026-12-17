#!/bin/bash
# Public / shared state snapshot (no model calls)
for u in hd2lab-agcore-public hd2lab-agtools hd2lab-ai-gateway hd2chatbot-public hd2lab-agcore hd2lab-agtools-beta; do
  printf '%s active=%s pid=%s restarts=%s\n' $u "$(systemctl is-active $u 2>/dev/null)" "$(systemctl show $u -p MainPID --value 2>/dev/null)" "$(systemctl show $u -p NRestarts --value 2>/dev/null)"
done
for p in 8201/api/v1/health 8006/api/v1/tools/manifest 8200/api/v1/health 8016/api/v1/tools/manifest; do
  printf '%s %s\n' $p "$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 http://127.0.0.1:$p)"
done
sha256sum /var/lib/hd2lab-agcore/tool_policy.json /var/lib/hd2lab-agcore/runtime_config.json /var/www/services/AGTools/data/metadata.sqlite3 /etc/nginx/snippets/hd2ai-releases.conf /var/lib/hd2lab-admin/hd2ai-releases/catalog.json | sed 's#  # #'
for d in /etc/systemd/system/hd2lab-agcore-public.service.d /etc/systemd/system/hd2lab-agtools.service.d /etc/systemd/system/hd2lab-ai-gateway.service.d; do echo "$d $(cat $d/* 2>/dev/null | sha256sum | cut -c1-16)"; done
