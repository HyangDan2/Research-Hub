from lib import *
import fixtures,uuid
n="ref"+uuid.uuid4().hex[:4]; fixtures.make(ST/"folders"/n); w,fs=folder(n,6)
def one(t,a):
    s=run(w,"r-"+uuid.uuid4().hex[:8],[[t,a]]); d=[json.loads(l) for l in open(F.parent/"stub.log")]; r=[x for x in d if "results" in x][-1]["results"]; j=json.loads(r[-1]) if r else {}
    print(t,s["status"],(s.get("error") or {}).get("message"),"|",j.get("code") or j.get("status") or list(j)[:4],"|",(j.get("message") or "")[:200])
B1=[{"kind":"heading","text":"제목","level":1}]
for i in range(2): one("workspace.create_document",{"path":"a.docx","blocks":B1})
one("workspace.create_file",{"path":"a.docx.md","content":"# 가"}); one("workspace.delete_file",{"path":"none.md","confirm":True}); one("workspace.move_file",{"path":"none.md","new_path":"x.md"})
one("workspace.patch_file",{"path":"short.md","edits":[{"find":"없는 문장","replace":"가"}]}); one("workspace.patch_file",{"path":"short.md","edits":[{"find":"3월 2일","replace":"3월 3일"}]})
M={"title":"결정","body":"세 줄 요약","category":"decisions"}
one("project.memory.save",M); one("project.memory.save",M); one("project.memory.save",{**M,"title":"다른 결정","body":"표로 정리"})
S={"title":"발표","slides":[{"title":"1","bullets":["가"]}]}
one("office.pptx.generate",{**S,"template_ref":"kd_none","output_path":"p.pptx"}); one("office.pptx.generate",{**S,"output_path":"p.pptx"})
one("workspace.update_document",{"path":"short.xlsx","operations":[{"op":"set_cell","sheet":"없음","cell":"B2","value":1}],"output_path":"u.xlsx"}); one("workspace.update_document",{"path":"short.xlsx","operations":[{"op":"set_cell","sheet":"예산","cell":"B2","value":1}],"output_path":"u.xlsx"})
SK=lambda b:"---\nname: rs\nversion: 1.0.0\ndescription: d\n---\n"+b
one("project.skill_draft_save",{"skill_id":"rs","text":"나쁜 형식"}); one("project.skill_draft_save",{"skill_id":"rs","text":SK("요약")})
one("project.item_activate",{"kind":"skills","item_id":"rs","expected_content_hash":"sha256:"+"0"*64}); one("skill.list",{"kind":"skills"})
