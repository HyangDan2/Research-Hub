import assert from 'node:assert/strict';
import http from 'node:http';
import { readFile } from 'node:fs/promises';
import path from 'node:path';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const { chromium } = require(process.env.S04_PLAYWRIGHT_MODULE || 'playwright-core');

const [profile, distPath] = process.argv.slice(2);
if (!['desktop', 'server'].includes(profile) || !distPath) throw new Error('Usage: node browser_fixture.mjs <desktop|server> <dist>');
const desktop = profile === 'desktop';
const base = desktop ? '/' : '/admin/hd2ai-beta/';
const dist = path.resolve(distPath);
const mime = {'.html':'text/html','.js':'text/javascript','.mjs':'text/javascript','.css':'text/css','.png':'image/png','.svg':'image/svg+xml'};
const host = http.createServer(async (req, res) => {
  const name = new URL(req.url, 'http://127.0.0.1').pathname;
  if (!name.startsWith(base)) return res.writeHead(404).end();
  const target = path.resolve(dist, name.slice(base.length) || 'index.html');
  if (!target.startsWith(dist + path.sep)) return res.writeHead(404).end();
  try {
    const data = await readFile(target);
    res.writeHead(200, {'content-type': mime[path.extname(target)] || 'application/octet-stream'}).end(data);
  } catch { res.writeHead(404).end(); }
});
await new Promise(resolve => host.listen(0, '127.0.0.1', resolve));
const origin = `http://127.0.0.1:${host.address().port}`;
const browser = await chromium.launch({
  ...(process.env.CHROMIUM_PATH ? {executablePath: process.env.CHROMIUM_PATH} : {}),
  args: ['--no-sandbox'],
});
const page = await browser.newPage();
if (desktop) await page.addInitScript(() => {
  window.__HD2AI_PROFILE__ = {
    id:'desktop',base:'/',mode:'orchestrator',
    endpoints:{orchestrator:{enabled:true,runs:'/api/v1/agent/runs',conversations:'/api/v1/conversations',workspace:'/api/v1/workspaces',service:'hdai-desktop'},gateway:{chatApi:'/api/v1/agent'}},
    features:{workspace:true,canvas:false,sessionAttachments:false},
  };
});
const issues = [];
page.on('pageerror', err => {issues.push(err.message); console.error(err.stack);});
page.setDefaultTimeout(15000);
const frame = (run, seq, type, data) => `id: ${run}-${seq}\nevent: ${type}\ndata: ${JSON.stringify(data)}\n\n`;
const agentCalls=[];
const authored=new Map();
let ids=0;
const gates=new Map();
const workspace = {workspace_id:'ws-s04',name:'S04 fixture',description:'',lifecycle_state:'open',status:'open',
  root:{storage_provider:'managed',status:'available',canonical_path:'',display_path:''}};
await page.route('**/*', async route => {
  const req=route.request();
  const u=new URL(req.url());
  const pathname=u.pathname;
  const method=req.method();
  if (u.origin !== origin) return route.abort();
  const json = (body, status=200) => route.fulfill({json:body,status});
  const sse = (body) => route.fulfill({contentType:'text/event-stream',body});
  if (pathname==='/auth/session') return json({authenticated:true,csrf:'fixture',username:'tester'});
  if (pathname.endsWith('/status') && !pathname.includes('/agent/runs/')) return json({ready:true,reasoning_available:false});
  if (pathname.endsWith('/workspaces')) return json({items:[workspace]});
  if (pathname.endsWith('/workspaces/ws-s04')) return json(workspace);
  if (pathname.endsWith('/context')) return json({workspace_id:'ws-s04', file_metadata:{files:0}, workspace_root:{read_only:false,display_path:'fixture'}, tools:[], files:[]});
  if (pathname.endsWith('/files')) return json({items:[]});
  if (pathname.includes('/conversations/') && pathname.endsWith('/workspace')) {
    return json({workspace_id:req.postDataJSON().workspace_id, conversation_id:pathname.split('/').at(-2)});
  }
  if (pathname.endsWith('/agent/runs') && method==='POST') {
    const body=req.postDataJSON();
    const id=`fixture-run-${++ids}`;
    agentCalls.push([method,pathname,body]);
    const state={plan:'터미널 검증 계획',todos:[{id:'review',title:'승인 받기',status:'in_progress',priority:50,evidence_call_ids:[]}]};
    const start=frame(id,1,'run.started',{run_id:id})+frame(id,2,'run.task_state',{run_id:id,task_state:state});
    if (body.message.includes('초안을')) {
      return sse(start+frame(id,3,'run.completed',{answer:'제안된 스킬 본문'}));
    }
    if (body.workflow || body.message.startsWith('/skill')) return sse(start+frame(id,3,'run.completed',{answer:'정의 재사용 완료'}));
    const decision=body.message.includes('거부') ? 'deny' : 'approve';
    gates.set(id,{choice:decision});
    return sse(start+frame(id,3,'run.awaiting_approval',{
      run_id:id, approval_id:`gate-${id}`, tool_name:'workspace.write', capability:'workspace.file.write',
      args_hash:'fixture-hash', contract_revision:'contract-1',target_file_id:'wf_test',target_revision:7,expires_at:Date.now()/1000+60
    }));
  }
  const action=pathname.match(/\/agent\/runs\/([^/]+)\/(approve|cancel|events|steer)$/);
  if (action) {
    const [,id,op]=action;
    const row=gates.get(id);
    if (op==='events') {
      assert.equal(req.headers()['last-event-id'],`${id}-3`);
      agentCalls.push([method,pathname,op]);
      if (row.steered) return sse(frame(id,4,'run.steering',{run_id:id,steering_id:'s-1',status:'applied',approval_invalidated:true})
        +frame(id,5,'run.completed',{answer:'추가 지시 결과'}));
      if (row.choice==='deny') return sse(frame(id,4,'run.cancelled',{run_id:id,decision:'deny'}));
      return sse(frame(id,4,'run.completed',{answer:'같은 실행에서 저장 완료'}));
    }
    if (op==='cancel') {agentCalls.push([method,pathname,op]);return json({status:'cancelled'});}
    const data=req.postDataJSON();
    agentCalls.push([method,pathname,data]);
    if(op==='approve') {
      assert.equal(data.expected_approval_id,`gate-${id}`);
      assert.equal(data.expected_target_revision,7);
      assert.equal(data.expected_args_hash,'fixture-hash');
      assert.equal(data.decision,row.choice);
      return json({run_id:id,decision:data.decision,status:'running'});
    }
    assert.equal(data.instruction,'추가 조건을 적용하세요');
    row.steered=true;
    return json({run_id:id,status:'queued',steering_id:'s-1',approval_invalidated:true,invalidated_approval_id:`gate-${id}`});
  }
  if (pathname.includes('/projects/ws-s04/customizations/')) {
    const relative=pathname.split('/customizations').at(-1);
    if (relative==='/items/skills'||relative==='/items/workflows') {
      return json({items:[...authored.values()].filter(item=>item.kind===relative.split('/').at(-1))});
    }
    if (relative==='/file' || relative==='/history') {
      const item=[...authored.values()].find(item=>item.path===u.searchParams.get('path'));
      if (!item) return json({},404);
      if (relative==='/history') return json({revisions:item.history.map((text,index)=>({revision:index+1}))});
      const revision=Number(u.searchParams.get('revision')) || item.revision;
      return json({...item,revision,text:item.history[revision-1]});
    }
    if (relative==='/export') return json({format:'agcore.project-bundle/1',files:Object.fromEntries([...authored.values()].map(item=>[item.path,item.text]))});
    if (relative==='/import') {
      const body=req.postDataJSON();
      assert.equal(body.overwrite,false);
      const written=[];
      for (const [path, text] of Object.entries(body.bundle.files)) {
        const id=path.split('/')[2];
        assert.equal(id,'imported');
        authored.set(id,{id,kind:'skills',path,enabled:false,content_hash:`hash-${id}-1`,revision:1,text,history:[text]});
        written.push(path);
      }
      return json({written,skipped:[],failed:[]});
    }
    const [,kind,id,operation]=relative.split('/').slice(1);
    if (operation==='preview') return json({ok:true,validation:{errors:[],warnings:[]}});
    if (operation==='activation') {
      const item=authored.get(id);
      const body=req.postDataJSON();
      assert.equal(body.expected_content_hash,item.content_hash);
      item.enabled=body.enabled;
      return json({enabled:item.enabled,content_hash:item.content_hash});
    }
    if (operation==='rollback') {
      const item=authored.get(id);
      const body=req.postDataJSON();
      assert.equal(body.expected_content_hash,item.content_hash);
      const text=item.history[body.revision-1];
      item.history.push(text); item.revision++; item.text=text; item.content_hash=`hash-${id}-${item.revision}`; item.enabled=false;
      return json(item);
    }
    if (method==='PUT' && id) {
      const body=req.postDataJSON(); assert.equal(body.draft,true);
      const previous=authored.get(id);
      assert.equal(body.expected_content_hash,previous?.content_hash);
      const history=[...previous?.history ?? [],body.text];
      const item={id,kind,path:`.agcore/${kind}/${id}`,enabled:false,content_hash:`hash-${id}-${history.length}`,revision:history.length,text:body.text,history};
      authored.set(id,item);
      return json(item);
    }
    return json({},404);
  }
  return route.continue();
});
async function send(text) {
  await page.getByRole('textbox',{name:'에이전트 지시 입력'}).fill(text);
  await page.getByRole('button',{name:'보내기',exact:true}).click();
}
try {
  await page.goto(origin+base);
  await page.getByRole('textbox',{name:'에이전트 지시 입력'}).waitFor();
  await send('저장을 승인합니다');
  await page.getByRole('region',{name:'실행 승인 요청'}).waitFor();
  await page.getByRole('region',{name:'작업 계획'}).getByText('터미널 검증 계획').waitFor();
  await page.getByRole('button',{name:'승인',exact:true}).click();
  await page.getByText('같은 실행에서 저장 완료').waitFor();
  await send('저장을 거부합니다');
  await page.getByRole('button',{name:'거부',exact:true}).click();
  await page.getByText('승인 요청을 거부했습니다.').waitFor();
  await send('저장을 변경합니다');
  await page.getByRole('region',{name:'실행 승인 요청'}).waitFor();
  await page.getByRole('textbox',{name:'에이전트 지시 입력'}).fill('추가 조건을 적용하세요');
  await page.getByRole('button',{name:'추가 지시',exact:true}).click();
  await page.getByText('추가 지시 결과').waitFor();
  await send('저장을 취소합니다');
  await page.getByRole('button',{name:'실행 취소',exact:true}).click();
  await page.getByText('실행이 취소되었습니다.').waitFor();
  assert.equal(agentCalls.filter(([m,p])=>m==='POST'&&p.endsWith('/agent/runs')).length,4);
  assert.equal(agentCalls.filter(([m,p])=>m==='POST'&&p.endsWith('/approve')).length,2);
  console.log(`Browser ${desktop ? 'Desktop' : 'Server'}: same-run approval, rejection, scoped cursor, steering, cancellation and task progress PASS`);

  await page.getByRole('button',{name:'S04 fixture 새 세션'}).click();
  await page.getByRole('button',{name:'스킬 · 워크플로',exact:true}).click();
  const dialog=page.getByRole('dialog',{name:'스킬 · 워크플로 작성'});
  await dialog.getByLabel('항목 ID').fill('s04-skill');
  await dialog.getByRole('button',{name:'템플릿 넣기'}).click();
  await dialog.getByRole('button',{name:'검증 · 미리보기'}).click();
  await dialog.getByText('검증 통과').waitFor();
  await dialog.getByRole('button',{name:'초안 저장'}).click();
  await dialog.getByText('리비전 1 · 비활성').waitFor();
  await dialog.getByRole('button',{name:'활성화',exact:true}).click();
  await dialog.getByText('리비전 1 · 활성',{exact:true}).waitFor();
  await dialog.getByLabel('Agent에게 전달할 지시').fill('문장을 수정해 주세요.');
  await dialog.getByRole('button',{name:'Agent 초안 제안'}).click();
  await dialog.getByRole('region',{name:'Agent 초안'}).getByText('제안된 스킬 본문').waitFor();
  await dialog.getByRole('button',{name:'편집기에 적용'}).click();
  assert.equal(await dialog.getByLabel('스킬 원문').inputValue(),'제안된 스킬 본문');
  assert.equal(authored.get('s04-skill').text.includes('제안된'),false);
  await dialog.getByRole('button',{name:'초안 저장'}).click();
  await dialog.getByText('리비전 2 · 비활성').waitFor();
  await dialog.getByLabel('리비전 기록').selectOption('1');
  await dialog.getByRole('button',{name:'이 리비전으로 복원'}).click();
  await dialog.getByText('리비전 3 · 비활성').waitFor();
  assert.equal((await dialog.getByLabel('스킬 원문').inputValue()).includes('제안된'),false);
  const imported = {format:'agcore.project-bundle/1',files:{'.agcore/skills/imported/SKILL.md':'fixture skill authoring text'}};
  await dialog.getByLabel('번들 파일').setInputFiles({name:'authoring.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(imported))});
  await dialog.getByRole('button',{name:'가져오기 (1)'}).click();
  await dialog.getByText('가져오기 완료 · 저장 1 · 건너뜀 0 · 실패 0').waitFor();
  const downloadReady=page.waitForEvent('download');
  await dialog.getByRole('button',{name:'내보내기'}).click();
  const download=await downloadReady;
  const exported=JSON.parse(await readFile(await download.path(), 'utf8'));
  assert.equal(exported.files['.agcore/skills/imported/SKILL.md'],'fixture skill authoring text');
  await dialog.getByRole('button',{name:'닫기'}).click();
  await page.getByRole('button',{name:'스킬 · 워크플로',exact:true}).click();
  await dialog.getByLabel('종류').selectOption('workflows');
  await dialog.getByLabel('항목 ID').fill('s04-flow');
  await dialog.getByRole('button',{name:'템플릿 넣기'}).click();
  await dialog.getByRole('button',{name:'초안 저장'}).click();
  await dialog.getByRole('button',{name:'활성화',exact:true}).click();
  await dialog.getByLabel('워크플로 매개변수 (JSON)').fill('{"topic":"S04"}');
  await dialog.getByLabel('Agent에게 전달할 지시').fill('정의를 사용해 주세요.');
  await dialog.getByRole('button',{name:'대화에서 사용'}).click();
  await page.getByText('정의 재사용 완료').waitFor();
  const use=agentCalls.filter(([m,p,b])=>m==='POST'&&p.endsWith('/agent/runs')&&b.workflow).at(-1)[2];
  assert.deepEqual(use.workflow,{definition_id:'s04-flow',source:'project',expected_content_hash:'hash-s04-flow-1',inputs:{topic:'S04'}});
  assert.deepEqual(issues,[]);
  console.log(`Browser ${desktop ? 'Desktop' : 'Server'}: Skill manual draft/edit/preview/activation, explicit Agent proposal, revision rollback, bundle import/export, Workflow draft/activation/scoped run PASS`);
} finally {
  await browser.close();
  await new Promise(resolve=>host.close(resolve));
}
