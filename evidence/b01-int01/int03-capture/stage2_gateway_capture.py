"""INT-03 stage 2: feed AGCore-captured bodies through Gateway code (in-process, ASGI) with the
production policy copy; capture the final provider HTTP payload with a MockTransport.
No lifespan (no model_checks loop), no network (run under IPAddressDeny=any)."""
import asyncio, hashlib, json, os, shutil, sys, tempfile
rel, policy_src, bodies_path, out_path = sys.argv[1:5]
sys.path.insert(0, rel)
import httpx, gateway
tmp = tempfile.mkdtemp()
shutil.copy(policy_src, os.path.join(tmp, 'gateway.json'))
cred = os.path.join(tmp, 'cred.json'); json.dump({'base_url': 'https://provider.invalid/v1', 'api_key': 'synthetic-key', 'model': 'synthetic-model'}, open(cred, 'w'))
token = 'synthetic-route-token-' + 'x' * 32
callers = os.path.join(tmp, 'callers.json'); json.dump({'hd2ai-beta': token}, open(callers, 'w'))
sent = []
def provider(req):
    body = json.loads(req.content); sent.append({'host': req.url.host, 'path': req.url.path, 'body': body})
    if body.get('stream'):
        return httpx.Response(200, text='data: ' + json.dumps({'choices': [{'delta': {'content': 'OK'}, 'finish_reason': 'stop'}]}) + '\n\ndata: [DONE]\n\n', headers={'content-type': 'text/event-stream'})
    return httpx.Response(200, json={'choices': [{'message': {'role': 'assistant', 'content': 'OK'}, 'finish_reason': 'stop'}], 'usage': {'prompt_tokens': 1, 'completion_tokens': 1, 'total_tokens': 2}})
app = gateway.create_app(os.path.join(tmp, 'gateway.json'), credential=cred, callers=callers, transport=httpx.MockTransport(provider))
results = []
async def main():
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://gw') as c:
        for item in json.load(open(bodies_path)):
            n = len(sent)
            r = await c.post('/internal/hd2ai-beta/chat/completions', json=item['body'], headers={'Authorization': 'Bearer ' + token})
            inb = item['body']; out = sent[n]['body'] if len(sent) > n else None
            res = {'case': item['case'], 'status': r.status_code, 'provider_calls': len(sent) - n}
            if out:
                om = out['messages']; im = inb['messages']
                ti = inb.get('task_instructions')
                res.update(
                    out_roles=[m['role'] for m in om],
                    caller_messages_preserved_in_order=[m for m in om if not (ti and m.get('role') == 'system' and m.get('content') == ti and om.index(m) >= len([x for x in im if x['role'] == 'system']))] == im or om == im,
                    messages_identical_to_caller=om == im,
                    task_instructions_occurrences=sum(1 for m in om if ti and m.get('content') == ti),
                    tools_identical=out.get('tools') == inb.get('tools'),
                    tool_choice_out=out.get('tool_choice'), stream_out=out.get('stream'),
                    extra_body_keys=sorted(set(out) - {'model', 'messages', 'stream', 'temperature', 'max_tokens', 'tools', 'tool_choice', 'response_format'}),
                    out_sha256=hashlib.sha256(json.dumps(om, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:16])
            else:
                res['error'] = r.text[:200]
            results.append(res)
asyncio.run(main())
json.dump({'results': results, 'provider_payloads': sent}, open(out_path, 'w'), ensure_ascii=False, indent=1)
for r in results: print(json.dumps(r, ensure_ascii=False))
shutil.rmtree(tmp)
