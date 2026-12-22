exec(open("fin/loops.py").read().split("rd=[R")[0])
rd=[R,{"workspace_id":w,"path":"short.md"}]
go("empty search only, invented figure",[con("targeted"),["workspace_retrieve",{"query":"zzqx"}]],"예산은 9,999만원입니다.")
go("contract only, nothing read, invented figure",[con("targeted")],"예산은 9,999만원입니다.")
go("all-scope contract, nothing read",[con("all")],"예산은 9,999만원입니다.")
go("no contract, no tools",[],"안녕하세요.")
go("empty search without contract",[["workspace_retrieve",{"query":"zzqx"}]],"예산은 9,999만원입니다.")
