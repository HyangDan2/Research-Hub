"""INT-06: Public/Solver/Beta-QA route compatibility. Same caller bodies through Gateway code on the
production policy copy; provider payloads captured by MockTransport (synthetic keys, no network)."""
import asyncio, hashlib, json, os, shutil, sys, tempfile
rel, policy_src, out_path = sys.argv[1:4]
sys.path.insert(0, rel)
import httpx, gateway
tmp = tempfile.mkdtemp(); pol = os.path.join(tmp, 'gateway.json'); shutil.copy(policy_src, pol)
p = json.load(open(pol))
cred = os.path.join(tmp, 'cred.json'); json.dump({'base_url': 'https://provider.invalid/v1', 'api_key': 'synthetic-key', 'model': 'synthetic-model'}, open(cred, 'w'))
keys = os.path.join(tmp, 'custom-keys.json')
json.dump({n: 'synthetic-key' for e in p.get('custom_engines', []) for n in (e.get('key_ref'), e.get('id')) if n}, open(keys, 'w'))
routes = ['hd2ai-public', 'hd2ai-solver', 'hd2ai-beta-qa']
tok = {r: 'synthetic-' + r + '-' + 'x' * 32 for r in routes}
callers = os.path.join(tmp, 'callers.json'); json.dump(tok, open(callers, 'w'))
sent = []
def provider(req):
    b = json.loads(req.content) if req.content else {}
    sent.append({'host': req.url.host, 'path': req.url.path, 'body': b})
    if req.url.path.endswith('/api/chat'):
        return httpx.Response(200, json={'message': {'role': 'assistant', 'content': 'OK'}, 'done': True})
    if b.get('stream'):
        return httpx.Response(200, text='data: ' + json.dumps({'choices': [{'delta': {'content': 'OK'}, 'finish_reason': 'stop'}]}) + '\n\ndata: [DONE]\n\n', headers={'content-type': 'text/event-stream'})
    return httpx.Response(200, json={'choices': [{'message': {'role': 'assistant', 'content': 'OK'}, 'finish_reason': 'stop'}]})
app = gateway.create_app(pol, credential=cred, callers=callers, transport=httpx.MockTransport(provider), dynamic_keys_path=keys)
bodies = {
  'system_user': {'messages': [{'role': 'system', 'content': 'CALLER_SYSTEM'}, {'role': 'user', 'content': 'hello'}], 'max_tokens': 64},
  'history': {'messages': [{'role': 'user', 'content': 'q1'}, {'role': 'assistant', 'content': 'a1'}, {'role': 'user', 'content': 'q2'}], 'max_tokens': 64, 'stream': True},
}
results = []
async def main():
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://gw') as c:
        for r in routes:
            for name, b in bodies.items():
                n = len(sent)
                resp = await c.post(f'/internal/{r}/chat/completions', json=b, headers={'Authorization': 'Bearer ' + tok[r]})
                out = sent[n]['body'] if len(sent) > n else None
                results.append({'route': r, 'case': name, 'status': resp.status_code, 'provider_calls': len(sent) - n,
                    'out_roles': [m['role'] for m in out['messages']] if out and 'messages' in out else None,
                    'payload_sha256': hashlib.sha256(json.dumps(out, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16] if out else None,
                    'error': None if out else resp.text[:160]})
asyncio.run(main())
for x in results: print(json.dumps(x, ensure_ascii=False))
json.dump({'results': results, 'payloads': sent}, open(out_path, 'w'), ensure_ascii=False, indent=1)
shutil.rmtree(tmp)
