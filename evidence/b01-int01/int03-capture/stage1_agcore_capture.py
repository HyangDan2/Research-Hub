"""INT-03 stage 1: capture the exact body AGCore (real code) sends to the Gateway.
No network: AIGatewayClient transport is a MockTransport; only the token-budget helper is stubbed."""
import asyncio, json, sys
import httpx
sys.path.insert(0, sys.argv[1])  # AGCore checkout
from app.gateway import client as gc
from app.schemas.gateway import GatewayMessage, ToolDefinition, ToolFunctionDefinition, ToolCall
import app.core.runtime_config as rc
from app.workflow.planner import LLMPlannerAdapter, PlannerRequest

captured = []
def gateway(request):
    body = json.loads(request.content)
    captured[-1]['body'] = body
    if body.get('stream'):
        txt = 'data: ' + json.dumps({'choices': [{'delta': {'content': '{}'}, 'finish_reason': 'stop'}]}) + '\n\ndata: [DONE]\n\n'
        return httpx.Response(200, text=txt, headers={'content-type': 'text/event-stream'})
    return httpx.Response(200, json={'choices': [{'message': {'role': 'assistant', 'content': '{}'}, 'finish_reason': 'stop'}]})

gc.AIGatewayClient._get_transport = lambda self: httpx.MockTransport(gateway)
async def limits(client, route=None, *, output_tokens=None): return 100000, 2048
rc.get_call_token_limits = limits
client = gc.AIGatewayClient(base_url='http://gateway', socket_path='/nonexistent', token='synthetic', route='hd2ai-beta', require_real=True)

async def case(name, coro):
    captured.append({'case': name})
    try: await coro
    except Exception as e: captured[-1]['agcore_exception'] = type(e).__name__  # reply parsing is out of scope
    assert 'body' in captured[-1], name

async def main():
    # 1. Workflow LLM planner (AGCORE_R3_LLM_PLANNER=on in Beta)
    planner = LLMPlannerAdapter(client, route='hd2ai-beta')
    await case('planner', planner.aplan(PlannerRequest(query='보고서를 요약하고 표로 정리해 줘'),
        available_capabilities=['doc.read'], max_steps=4, max_retries=0, token_limit=100000))
    # 2. Main chat turn with tool schema + tool history (graph.py path: messages + tools, no task_instructions)
    tools = [ToolDefinition(function=ToolFunctionDefinition(name='agtools.web_search', description='Search the web',
        parameters={'type': 'object', 'properties': {'query': {'type': 'string'}}, 'required': ['query']}))]
    msgs = [GatewayMessage(role='system', content='SYSTEM_SENTINEL'), GatewayMessage(role='user', content='USER_1'),
            GatewayMessage(role='assistant', content=None, tool_calls=[ToolCall(id='call1', type='function', function={'name': 'agtools.web_search', 'arguments': '{"query":"x"}'})]),
            GatewayMessage(role='tool', tool_call_id='call1', content='TOOL_RESULT_SENTINEL'),
            GatewayMessage(role='user', content='USER_2')]
    for stream in (False, True):
        await case(f'chat_tools_stream={stream}', client.execute(messages=msgs, tools=tools, tool_choice='auto', stream=stream, reasoning_effort='medium', _structured=True))
    # 3. Task service model call (services.py: user only + task_instructions)
    await case('task_service', client.complete(messages=[GatewayMessage(role='user', content='TASK_BODY')], task_instructions='TASK_INSTRUCTIONS_SENTINEL',
        response_format={'type': 'json_object'}, tool_choice='none', max_tokens=512, reasoning_effort='off'))
    # 4. Semantic memory (system + user, no task_instructions)
    await case('semantic_memory', client.complete(messages=[GatewayMessage(role='system', content='MEMORY_PROMPT'), GatewayMessage(role='user', content='{}')],
        temperature=0, reasoning_effort='off', max_tokens=768))
asyncio.run(main())
json.dump(captured, open(sys.argv[2], 'w'), ensure_ascii=False, indent=1)
for c in captured:
    b = c['body']; print(c['case'], [m['role'] for m in b['messages']], 'task_instructions' in b, 'tools' in b, b.get('stream'))
