"""N01-N04 on the combined candidate: real sockets on this machine's LAN address, synthetic model and key."""
from drive import *
import socket,ssl
from playwright.sync_api import sync_playwright
u=socket.socket(socket.AF_INET,socket.SOCK_DGRAM); u.connect(("192.0.2.1",9)); IP=u.getsockname()[0]; u.close()
import ipaddress; assert ipaddress.ip_address(IP).is_private
seen=[]; KEY="synthetic-"+os.urandom(6).hex()
class M(http.server.BaseHTTPRequestHandler):
    def out(s,o,code=200,h={}):
        b=json.dumps(o).encode(); s.send_response(code); [s.send_header(*x) for x in {"Content-Type":"application/json","Content-Length":str(len(b)),**h}.items()]; s.end_headers(); s.wfile.write(b)
    def rec(s): seen.append((s.server.tag,s.path,s.headers.get("Authorization")))
    def do_GET(s):
        s.rec()
        if s.server.tag=="redirect": return s.out({},302,{"Location":"https://example.net/v1"})
        s.out({"object":"list","data":[{"id":"lan-model","object":"model"}]})
    def do_POST(s):
        s.rec(); b=json.loads(s.rfile.read(int(s.headers["Content-Length"])))
        if s.server.tag=="redirect": return s.out({},302,{"Location":"https://example.net/v1"})
        if "embeddings" in s.path: return s.out({"object":"list","data":[{"index":0,"embedding":[1.0,0.0]}],"model":"lan-model","usage":{"prompt_tokens":1,"total_tokens":1}})
        m={"role":"assistant","content":"LAN 응답입니다."}
        if not b.get("stream"): return s.out({"id":"x","object":"chat.completion","created":1,"model":"lan-model","choices":[{"index":0,"message":m,"finish_reason":"stop"}],"usage":{"prompt_tokens":1,"completion_tokens":1,"total_tokens":2}})
        s.send_response(200); s.send_header("Content-Type","text/event-stream"); s.end_headers()
        for ch in ({"index":0,"delta":m,"finish_reason":None},{"index":0,"delta":{},"finish_reason":"stop"}): s.wfile.write(b"data: "+json.dumps({"id":"x","object":"chat.completion.chunk","created":1,"model":"lan-model","choices":[ch]}).encode()+b"\n\n")
        s.wfile.write(b"data: [DONE]\n\n")
    def log_message(s,*a): pass
def serve(tag,tls=None):
    h=http.server.ThreadingHTTPServer((IP,0),M); h.tag=tag
    if tls: h.socket=tls.wrap_socket(h.socket,server_side=True)
    threading.Thread(target=h.serve_forever,daemon=True).start(); return h.server_address[1]
C=N/"ca"; shutil.rmtree(C,ignore_errors=True); C.mkdir()
sh=lambda x:subprocess.run(x,shell=True,cwd=C,check=True,capture_output=True)
sh('openssl req -x509 -newkey rsa:2048 -nodes -keyout ca.key -out ca.pem -days 2 -subj "/CN=HDAI synthetic CA" -addext "basicConstraints=critical,CA:TRUE" -addext "keyUsage=critical,keyCertSign,cRLSign"')
sh('openssl req -newkey rsa:2048 -nodes -keyout s.key -out s.csr -subj "/CN=lan"'); (C/"e").write_text(f"subjectAltName=IP:{IP}\nbasicConstraints=CA:FALSE\n"); sh('openssl x509 -req -in s.csr -CA ca.pem -CAkey ca.key -CAcreateserial -days 2 -extfile e -out s.pem')
cert=next((N/"pkg/runtime").rglob("certifi/cacert.pem")); keep=cert.read_bytes()
t=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); t.load_cert_chain(C/"s.pem",C/"s.key")
plain,tls,red=serve("http"),serve("https",t),serve("redirect")
shutil.rmtree(ST,ignore_errors=True); (FE/"probe-config.json").write_text('{"stages":[]}')
def check(n,ok,d=""): print("PASS" if ok else "FAIL",n,str(d).replace(IP,"<LAN>")[:260]); check.bad+=not ok
check.bad=0
try:
    cert.write_bytes(keep+(C/"ca.pem").read_bytes()); r=cli("start","--no-open"); assert r.returncode==0,r.stderr
    with sync_playwright() as p:
        b=p.chromium.launch(); g=b.new_page(); g.goto(services()["urls"]["dta"])
        def api(m,path,body=None): return g.evaluate("""async([m,p,b])=>{const n=SESSION_NONCE;const r=await fetch(p,{method:m,headers:{'X-Adapter-Session':n,...(b?{'Content-Type':'application/json'}:{})},body:b?JSON.stringify(b):undefined});return[r.status,await r.text()]}""".replace("SESSION_NONCE",repr(nonce)),[m,path,body])
        import re; nonce=re.search(r"SESSION_NONCE\s*=\s*['\"]([^'\"]+)",g.content()).group(1)
        g.click('[data-nav="models"]'); g.click("#btn-add-model"); g.fill("#m-name","LAN 모델"); g.select_option("#m-type","local"); g.fill("#m-url",f"http://{IP}:{plain}/v1"); g.fill("#m-model-id","lan-model"); g.evaluate("document.querySelectorAll('details').forEach(d=>d.open=true)")
        g.select_option("#m-auth-mode","none"); g.check("#m-private-auth"); g.locator("input[value=tool_calling]").first.check(); g.fill("#m-ctx","131072"); g.fill("#m-maxout","8192"); g.click("#btn-save-model"); g.wait_for_timeout(1200)
        ms=json.loads(api("GET","/api/models")[1]); ms=ms.get("models") or ms; mid=ms[0]["id"]; check("N01 registered in the console with LAN approval and no authentication",ms[0]["authentication"]=="none" and ms[0]["private_network_authorized"],mid)
        x=api("PUT","/api/routing/chat",{"model_id":mid}); y=api("POST",f"/api/models/{mid}/test",{"capabilities":["chat"]}); check("N01 connection test",'"ok":true' in y[1].replace(" ",""),y[1][:120])
        ui=services()["urls"]["ui"]; c=httpx.Client(timeout=60,trust_env=False)
        def ask():
            r=c.post(ui+"/api/v1/agent/runs",json={"message":"안녕하세요","conversation_id":"c-"+os.urandom(4).hex()}).json()["run_id"]
            return until(lambda:next((s for s in [c.get(f"{ui}/api/v1/agent/runs/{r}").json()] if s["status"] in("completed","partial","failed")),None))
        a=ask(); check("N01 answer through the product (UI proxy, AGCore, DTA, LAN socket)",a["status"]=="completed" and a["answer"]=="LAN 응답입니다.",(a["status"],a["answer"],a.get("error")))
        check("N01 no Authorization on any LAN HTTP request",seen and all(z[2] is None for z in seen),f"{len(seen)} requests")
        n=len(seen); d=api("POST","/api/models",{"name":"k","type":"local","base_url":f"http://{IP}:{plain}/v1","model_id":"lan-model","private_network_authorized":True,"authentication":"api_key","api_key":KEY}); check("N02 a key over LAN HTTP is refused, not sent, not echoed",d[0]==422 and "https_required" in d[1] and KEY not in d[1] and len(seen)==n,d[:1])
        d=api("POST","/api/models",{"id":"lan-tls","name":"t","type":"local","base_url":f"https://{IP}:{tls}/v1","model_id":"lan-model","private_network_authorized":True,"authentication":"api_key","api_key":KEY}); y=api("POST","/api/models/lan-tls/test",{"capabilities":["chat"]}); check("N02 a key over trusted HTTPS reaches its endpoint",'"ok":true' in y[1].replace(" ","") and any(z[0]=="https" and z[2]=="Bearer "+KEY for z in seen),d[0])
        n=len(seen); rs=[api("POST","/api/models",{"name":"q","type":"local","base_url":x,"model_id":"m","authentication":"none"})[0] for x in (f"http://{IP}:{plain}/v1","http://8.8.8.8/v1","http://example.net/v1")]; check("N03 unapproved LAN and public HTTP refused",rs==[422]*3 and len(seen)==n,rs)
        api("POST","/api/models",{"id":"lan-red","name":"r","type":"local","base_url":f"http://{IP}:{red}/v1","model_id":"m","private_network_authorized":True,"authentication":"none"}); y=api("POST","/api/models/lan-red/test"); check("N03 redirect blocked",'redirect_blocked' in y[1],y[1][:80])
        d=api("PATCH",f"/api/models/{mid}",{"base_url":f"http://{IP}:{red}/v1"}); check("N03 approval does not follow a new address",d[0]==422,d[0])
        cli("stop"); check("N04 key is not in any state file",not any(KEY.encode() in f.read_bytes() for f in ST.rglob("*") if f.is_file()))
        assert cli("start","--no-open").returncode==0; ui=services()["urls"]["ui"]; g.goto(services()["urls"]["dta"]); nonce=re.search(r"SESSION_NONCE\s*=\s*['\"]([^'\"]+)",g.content()).group(1)
        ms=json.loads(api("GET","/api/models")[1]); ms={m["id"]:m for m in ms.get("models") or ms}; check("N04 approval and mode restored; the key must be entered again",ms[mid]["authentication"]=="none" and ms[mid]["private_network_authorized"] and not ms["lan-tls"]["credential_configured"])
        a=ask(); check("N04 answer after restart, still no Authorization on HTTP",a["status"]=="completed" and all(z[2] is None for z in seen if z[0]!="https"),a["status"]); b.close()
finally: cert.write_bytes(keep); cli("stop")
print("failed",check.bad)
