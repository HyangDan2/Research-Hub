"""INT-04: read-only Model Management compatibility on production policy/state copies.
In-process ASGI, admin auth mocked (204), provider transport records calls (expected 0), run under IPAddressDeny=any."""
import asyncio, hashlib, json, os, shutil, sys, tempfile
rel, gwdir, cred_src, callers_src, out = sys.argv[1:6]
sys.path.insert(0, rel)
import httpx, gateway
tmp = tempfile.mkdtemp()
for f in ('gateway.json', 'model-checks.json', 'registry-requests.json', 'custom-keys.json'):
    if os.path.exists(os.path.join(gwdir, f)): shutil.copy(os.path.join(gwdir, f), tmp)
def h(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
before = {f: h(os.path.join(tmp, f)) for f in os.listdir(tmp)}
provider_calls = []
app = gateway.create_app(os.path.join(tmp, 'gateway.json'), credential=cred_src, callers=callers_src,
    transport=httpx.MockTransport(lambda r: provider_calls.append(str(r.url)) or httpx.Response(599)),
    auth_transport=httpx.MockTransport(lambda r: httpx.Response(204)), dynamic_keys_path=os.path.join(tmp, 'custom-keys.json'))
secrets = [json.load(open(cred_src)).get('api_key', '')] + [v for v in json.load(open(os.path.join(tmp, 'custom-keys.json'))).values() if isinstance(v, str)] if os.path.exists(os.path.join(tmp, 'custom-keys.json')) else []
paths = ['capabilities', 'service-profiles', 'engines', 'model-checks', 'settings', 'profiles', 'embedding-profiles', 'registry', 'hd2ai-beta/status']
res = {}
async def main():
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://gw') as c:
        for p in paths:
            r = await c.get('/admin/ai-gateway/api/' + p, headers={'cookie': '__Host-hd2lab_admin=synthetic'})
            body = r.text
            res[p] = {'status': r.status_code, 'sha256': hashlib.sha256(body.encode()).hexdigest()[:16], 'len': len(body),
                      'secret_leak': any(s and len(s) > 8 and s in body for s in secrets), 'json': r.json() if r.headers.get('content-type', '').startswith('application/json') else None}
asyncio.run(main())
after = {f: h(os.path.join(tmp, f)) for f in os.listdir(tmp) if f in before}
summary = {'files_unchanged': before == after, 'new_files': sorted(set(os.listdir(tmp)) - set(before)), 'provider_calls': len(provider_calls),
           'endpoints': {p: {k: v for k, v in r.items() if k != 'json'} for p, r in res.items()}}
print(json.dumps(summary, ensure_ascii=False))
json.dump({'summary': summary, 'bodies': {p: r['json'] for p, r in res.items()}}, open(out, 'w'), ensure_ascii=False, indent=1)
shutil.rmtree(tmp)
