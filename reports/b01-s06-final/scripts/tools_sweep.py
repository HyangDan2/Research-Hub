"""CRITICAL 3: every offered tool through UI proxy -> AGCore -> validator/approval -> provider -> result. Mock model."""
from lib import *
import fixtures, os, subprocess
STUB="/private/tmp/claude-501/s/035365726350/scratchpad/stub.log"
fixtures.make(ST/"folders/tools"); w,fs=folder("tools",6); print(sorted(fs))
def last_results():
    ds=[json.loads(l) for l in open(STUB)]; ds=[d for d in ds if "results" in d]; return ds[-1]["results"],ds
PLAN=["system.task_plan_update",{"plan":"문서 확인","todos":[{"id":"t1","title":"확인","status":"pending"}],"contract":{"scope":"targeted","deliverables":["확인"],"completion_criteria":["확인"]}}]
fid=lambda n:fs[n]["file_id"]
SK="---\nname: sweep-skill\nversion: 1.0.0\ndescription: 요약 규칙\n---\n세 줄로 요약한다.\n"
WF={"schema":"agcore.workflow/1","id":"sweep-flow","version":"1.0.0","name":"점검","inputs":[{"name":"q","type":"string"}],"steps":[{"step_id":"s1","name":"계산","capability":"math.calculate"}]}
D=True
CASES=[
 ("workspace.list_files",{}),("workspace.find_files",{"glob":"*.docx"}),("workspace.get_file_info",{"path":"short.pdf"}),
 *[("workspace.read_file",{"path":"short."+e},D) for e in ("md","txt","docx","pdf","pptx","xlsx")],
 ("workspace.search_text",{"query":"시설팀"},D),("workspace.retrieve",{"query":"승인된 예산"},D),("workspace.view_page",{"path":"short.pdf","page":1},D),
 ("office.xlsx.analyze",{"file_ref":"short.xlsx"},D),("office.xlsx.analyze",{"file_ref":fid("short.xlsx"),"sheet":"예산"},D),("office.xlsx.analyze",{"file_ref":"short.xlsx","sheet":"없음"},D),("office.docx.compare",{"base_ref":"short.docx","target_ref":"short.docx"},D),
 ("text.measure",{"text":"가나다"}),("text.measure",{"file_id":fid("short.md")},D),("math.calculate",{"expression":"1250+300"}),("system.get_datetime",{}),
 ("workspace.create_directory",{"path":"out"}),("workspace.create_file",{"path":"out/a.md","content":"# 가\n\n나\n"}),
 ("workspace.patch_file",{"path":"out/a.md","edits":[{"find":"나","replace":"다"}]}),
 *[("workspace.create_document",{"path":"out/b."+e,"blocks":[{"kind":"heading","text":"제목","level":1},{"kind":"table","rows":[["항목","금액"],["시설",1250]]}]}) for e in ("docx","xlsx","pptx")],
 ("workspace.update_document",{"path":"out/b.xlsx","operations":[{"op":"set_cell","sheet":"Sheet1","cell":"B3","value":200}],"output_path":"out/b2.xlsx"}),
 ("workspace.move_file",{"path":"out/a.md","new_path":"out/c.md"}),("workspace.delete_file",{"path":"out/c.md","confirm":True}),("workspace.delete_file",{"path":"out/none.md","confirm":True}),
 ("office.pptx.generate",{"title":"발표","slides":[{"title":"1","bullets":["가"]}],"output_path":"out/d.pptx"}),
 ("docx.from_markdown",{"markdown":"# 제목\n\n본문"}),("project.memory.save",{"title":"결정","body":"세 줄 요약","category":"decisions"}),
 ("project.skill_draft_save",{"skill_id":"sweep-skill","text":SK}),("project.workflow_draft_save",{"workflow_id":"sweep-flow","definition":WF}),
 ("skill.list",{"kind":"all"}),("skill.load",{"name":"document-comparison"}),
 ("system.delegate",{"id":"d1","mode":"sequential","tasks":[{"id":"c1","role":"계산","objective":"계산한다","capabilities":["math.calculate"]}]}),
 ("artifact.verify",{"file_id":fid("short.docx")},D),
]
bad=0
for i,(t,a,*d) in enumerate(CASES):
    try: s=run(w,f"sweep-{os.getpid()}-{i}",[*([PLAN] if d else []),[t,({'workspace_id':w,**a} if t=='artifact.verify' else a)]],text="도구를 실행해 줘.")
    except AssertionError as e: print("FAIL",t,str(e)[:200]); bad+=1; continue
    tr=traces(s); r,_=last_results(); okk=any(x[0].replace('_','.')==t.replace('_','.') and x[1] in("completed","success","ok","succeeded") for x in tr)
    bad+=not okk; print("PASS" if okk else "FAIL",t,json.dumps(a,ensure_ascii=False)[:70],s["status"],tr,"|",(r[-1] if r else "")[:230 if okk else 700].replace("\n"," "))
print("not ok",bad)
print("offered",len(last_results()[1][-1]["tools"]),last_results()[1][-1]["tools"])
