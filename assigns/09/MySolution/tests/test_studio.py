import io, json, os, sys, unittest, uuid
from pathlib import Path
from unittest.mock import patch
from wsgiref.util import setup_testing_defaults

sys.path.insert(0, Path(__file__).parents[1].as_posix())
import app

def call(method, path, body=None, headers=None):
    env={}; setup_testing_defaults(env); env.update({'REQUEST_METHOD':method,'PATH_INFO':path,'QUERY_STRING':''})
    raw=b'' if body is None else json.dumps(body).encode(); env['CONTENT_LENGTH']=str(len(raw)); env['wsgi.input']=io.BytesIO(raw)
    for k,v in (headers or {}).items(): env['CONTENT_TYPE' if k.lower()=='content-type' else 'HTTP_'+k.upper().replace('-','_')]=v
    result={}; data=b''.join(app.app(env,lambda status,hs: result.update(status=status,headers=dict(hs))))
    result['body']=json.loads(data) if data else None
    return int(result['status'].split()[0]), result

class FakeResponse:
    status=200
    def __enter__(self): return self
    def __exit__(self, *_): pass
    def read(self, _limit): return json.dumps({'jsonrpc':'2.0','id':'case-1','result':{'type':'sint','value':'42'}}).encode()

class StudioTests(unittest.TestCase):
    def setUp(self): self.original_url=app.LAMBDA3_URL
    def tearDown(self): app.LAMBDA3_URL=self.original_url

    def test_static_studio_has_interactive_workflows(self):
        html=(Path(__file__).parents[1]/'static/index.html').read_text()
        js=(Path(__file__).parents[1]/'static/app.js').read_text()
        for text in ('program-name','program-source','collection-name','case-name','save-program','run-collection'):
            self.assertIn(text,html)
        self.assertIn("'/api/v1/lambda-rpc'",js)
        self.assertIn('lambda.interpret',js)
        self.assertIn('snapshot',js)
        self.assertNotIn("prompt('LAMBDA3 JSON-RPC URL'",js)

    def test_same_origin_proxy_forwards_json_rpc(self):
        app.LAMBDA3_URL='http://assign07.example/rpc'
        with patch('app.urlopen', return_value=FakeResponse()) as upstream:
            status,result=call('POST','/api/v1/lambda-rpc',{'jsonrpc':'2.0','id':'case-1','method':'lambda.interpret','params':{'source':'20 + 22'}},{'Content-Type':'application/json'})
            self.assertEqual(status,200); self.assertEqual(result['body']['result']['value'],'42')
            outgoing=upstream.call_args.args[0]
            self.assertEqual(outgoing.full_url,'http://assign07.example/rpc')
            self.assertEqual(json.loads(outgoing.data.decode())['params']['source'],'20 + 22')

    def test_proxy_reports_unavailable_lambdA3(self):
        app.LAMBDA3_URL='http://127.0.0.1:1/rpc'
        status,result=call('POST','/api/v1/lambda-rpc',{'jsonrpc':'2.0','id':'case-1','method':'lambda.interpret','params':{'source':'20 + 22'}},{'Content-Type':'application/json'})
        self.assertEqual(status,502); self.assertEqual(result['body']['error']['code'],'lambda_service_unavailable')

@unittest.skipUnless(os.environ.get('RUN_LIVE'), 'run with make test-live against Assign07')
class LiveLambda3IntegrationTest(unittest.TestCase):
    def _request(self, path, payload, extra_headers=None):
        from urllib.request import Request, urlopen
        headers={'Content-Type':'application/json',**(extra_headers or {})}
        request=Request('http://127.0.0.1:8080'+path,data=json.dumps(payload).encode(),headers=headers)
        with urlopen(request,timeout=5) as response: return response.status, json.load(response)

    def test_actual_studio_workflow_through_assign09_proxy(self):
        suffix=uuid.uuid4().hex[:10]
        status,program=self._request('/api/v1/programs',{'name':'live-studio-program-'+suffix,'source':'20 + 22'}); self.assertEqual(status,201)
        status,collection=self._request('/api/v1/collections',{'name':'live-studio-collection-'+suffix}); self.assertEqual(status,201)
        saved=collection['collection']; case={'name':'live-addition','source':'20 + 22','expected':{'kind':'value','value':'42'}}
        status,collection=self._request('/api/v1/collections/'+saved['id']+'/cases',case,{'If-Match':'"1"'}); self.assertEqual(status,201)
        saved=collection['collection']; source=saved['cases'][0]['source']
        status,rpc=self._request('/api/v1/lambda-rpc',{'jsonrpc':'2.0','id':saved['cases'][0]['id'],'method':'lambda.interpret','params':{'source':source}})
        self.assertEqual(status,200); self.assertEqual(rpc['result']['value'],'42')

if __name__=='__main__': unittest.main()
