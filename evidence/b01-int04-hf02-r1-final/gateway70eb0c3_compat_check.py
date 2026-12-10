"""Frozen Gateway 70eb0c3 <-> AGCore client: server request contract (status + chat). Provider = MockTransport."""
import asyncio, copy, json, sys, tempfile
from pathlib import Path
GW, AG = sys.argv[1], sys.argv[2]
sys.path[:0] = [GW, AG]
import httpx, policy, gateway
from app.gateway.client import AIGatewayClient
from app.schemas.gateway import GatewayMessage

tmp = Path(tempfile.mkdtemp())
boot = copy.deepcopy(policy.DEFAULT)
for r in ('hd2ai-beta',):
    boot['routes'].setdefault(r, policy.make_default_route(r))
(tmp / 'gateway.json').write_text(json.dumps(boot))
(tmp / 'config.json').write_text(json.dumps({'base_url': 'https://provider.invalid/v1', 'api_key': 'TEST_ONLY', 'model': 'x'}))
token = 'b' * 48
(tmp / 'callers.json').write_text(json.dumps({'hd2ai-beta': token}))
provider = []
def engine(request):
    provider.append((request.method, request.url.path, json.loads(request.content or b'null')))
    if request.url.path.endswith('/api/chat'):
        return httpx.Response(200, json={'message': {'role': 'assistant', 'content': 'ok'}, 'done': True, 'done_reason': 'stop'})
    return httpx.Response(200, json={'choices': [{'message': {'role': 'assistant', 'content': 'ok'}, 'finish_reason': 'stop'}]})
app = gateway.create_app(tmp / 'gateway.json', tmp / 'config.json', tmp / 'callers.json', httpx.MockTransport(engine),
                         httpx.MockTransport(lambda r: httpx.Response(204)))
client = AIGatewayClient(base_url='http://gateway', socket_path='/nonexistent.sock', token=token, route='hd2ai-beta')
client._get_transport = lambda: httpx.ASGITransport(app=app)
async def main():
    status = await client.get_route_status()
    print('status', json.dumps(status, ensure_ascii=False))
    assert status['ok'] and set(status['data']) == {'ready', 'model_label', 'context_tokens', 'max_output_tokens',
                                                     'reasoning_effort', 'version', 'revision'}
    assert isinstance(status['data']['context_tokens'], int) and status['data']['ready'] is True
    bad = AIGatewayClient(base_url='http://gateway', socket_path='/nonexistent.sock', token='w' * 48, route='hd2ai-beta')
    bad._get_transport = client._get_transport
    denied = await bad.get_route_status()
    print('wrong token', denied['ok'], denied['status_code'])
    assert denied['ok'] is False
    content, calls, finish = await client.execute([GatewayMessage(role='user', content='hi')])
    print('chat', repr(content), finish, 'provider_calls', len(provider))
    assert content == 'ok' and len(provider) == 1 and 'provider.invalid' not in json.dumps(provider)
asyncio.run(main())
print('COMPAT PASS (Gateway 70eb0c3)')
