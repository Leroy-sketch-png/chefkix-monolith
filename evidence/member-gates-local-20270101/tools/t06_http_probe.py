"""Current image, real HTTP, read-only accepted graph, no provider network or ranking grant."""
import os,json,secrets,socket,threading,time,urllib.request,hashlib,sys
sys.path.insert(0,'/app')
from pathlib import Path
PIN='5e3e5a905de6f60a26ceb7abc2d5c9db100fbd4379bc5d2908ad8c2f14574b5e'
assert hashlib.sha256(Path('/bundle/manifest.json').read_bytes()).hexdigest()==PIN
research_key=secrets.token_hex(32)
os.environ.update(GRAPH_ACCEPTED_POOL_ENABLED='true',GRAPH_ACCEPTED_POOL_BUNDLE_PATH='/bundle',GRAPH_ACCEPTED_POOL_MANIFEST_SHA256=PIN,IRON_CHEF_RESEARCH_API_KEY=research_key,AI_SERVICE_API_KEY=secrets.token_hex(32))
import uvicorn
from src.app import app,settings
assert app.state.graph_preflight_v2_enabled
receipts=[]
with socket.socket() as sock:
    sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
    server=uvicorn.Server(uvicorn.Config(app,lifespan='off',log_level='error'))
    thread=threading.Thread(target=server.run,kwargs={'sockets':[sock]},daemon=True);thread.start()
    try:
        for _ in range(100):
            if server.started:break
            time.sleep(.05)
        assert server.started
        for name in ['0','unmapped_control_c5']:
            payload={'ingredient':name,'reason':'unavailable','allergen_flags':['soy']}
            req=urllib.request.Request(f'http://127.0.0.1:{port}/api/v1/suggest_substitutions',data=json.dumps(payload).encode(),headers={'Content-Type':'application/json','X-AI-Service-Key':settings.ai_service_api_key,'X-Iron-Chef-Research-Key':research_key})
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req,timeout=20) as res:
                body=json.load(res);data=body['data']
                assert res.status==200 and data['disposition']=='abstain' and not data.get('candidates')
                if name=='0':assert data['graphStatus']=='ready' and set(data['abstentionReasons'])=={'hard_filter_unavailable','calibration_not_ok'}
                else:assert data['abstentionReason']=='source_identity_unresolved'
                receipts.append({'request':payload,'http':res.status,'response':body})
    finally:server.should_exit=True;thread.join(5)
Path('/audit/t06').mkdir(exist_ok=True)
Path('/audit/t06/http.json').write_text(json.dumps({'scope':'isolated current image, accepted M-A graph mounted read-only, network none; no production setting changed','manifestSha256':PIN,'cases':receipts},indent=2),encoding='utf-8')
print('T06 HTTP abstention: 2/2 passed')
