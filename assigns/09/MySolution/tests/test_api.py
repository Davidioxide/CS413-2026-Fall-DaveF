import io, json, threading, unittest
from wsgiref.util import setup_testing_defaults
import sys
sys.path.insert(0, __import__('pathlib').Path(__file__).parents[1].as_posix())
import app
from storage import InMemoryDatabase
import validation

def call(method, path, body=None, headers=None):
    env={}; setup_testing_defaults(env); env.update({'REQUEST_METHOD':method,'PATH_INFO':path,'QUERY_STRING':path.split('?',1)[1] if '?' in path else ''})
    env['PATH_INFO']=path.split('?',1)[0]; raw=b'' if body is None else json.dumps(body).encode(); env['CONTENT_LENGTH']=str(len(raw)); env['wsgi.input']=io.BytesIO(raw)
    for k,v in (headers or {}).items(): env['CONTENT_TYPE' if k.lower()=='content-type' else 'HTTP_'+k.upper().replace('-','_')]=v
    got={}; chunks=app.app(env,lambda status,hs: got.update(status=status,headers=dict(hs))); data=b''.join(chunks); got['body']=json.loads(data) if data else None; return int(got['status'].split()[0]),got

class ApiTests(unittest.TestCase):
    def setUp(self): app.DB=InMemoryDatabase()
    def program(self,name='P'):
        return call('POST','/api/v1/programs',{'name':name,'source':'42'},{'Content-Type':'application/json'})
    def collection(self,name='C'):
        return call('POST','/api/v1/collections',{'name':name},{'Content-Type':'application/json'})
    def test_health_content_and_malformed(self):
        status,r=call('GET','/api/v1/health'); self.assertEqual(status,200); self.assertEqual(r['body']['status'],'ok'); self.assertEqual(r['headers']['Content-Type'],'application/json')
        status,r=call('POST','/api/v1/programs',{'name':'x'}) ; self.assertEqual(status,415)
        status,r=call('POST','/api/v1/programs',None,{'Content-Type':'application/json'}); self.assertEqual(status,400)
    def test_program_crud_and_revisions(self):
        status,r=self.program(); self.assertEqual(status,201); p=r['body']['program']; self.assertEqual(p['revision'],1); self.assertEqual(r['headers']['ETag'],'"1"')
        status,r=call('GET','/api/v1/programs/'+p['id']); self.assertEqual(status,200)
        status,r=call('PUT','/api/v1/programs/'+p['id'],{'name':'P2','source':'43'}, {'Content-Type':'application/json','If-Match':'"1"'}); self.assertEqual(status,200); self.assertEqual(r['body']['program']['revision'],2)
        status,r=call('PUT','/api/v1/programs/'+p['id'],{'name':'P3','source':'44'}, {'Content-Type':'application/json','If-Match':'"1"'}); self.assertEqual(status,409); self.assertEqual(r['body']['error']['code'],'revision_conflict')
        status,_=call('DELETE','/api/v1/programs/not-here'); self.assertEqual(status,404)
        status,_=call('DELETE','/api/v1/programs/'+p['id'],None,{'If-Match':'"2"'}); self.assertEqual(status,204)
    def test_validation_duplicates_and_expected_shape(self):
        self.program(); status,r=self.program(); self.assertEqual(status,409); self.assertEqual(r['body']['error']['code'],'duplicate_name')
        status,r=call('POST','/api/v1/collections',{'name':'C','unexpected':1},{'Content-Type':'application/json'}); self.assertEqual(status,400)
        status,r=self.collection(); c=r['body']['collection']; h={'Content-Type':'application/json','If-Match':'"1"'}
        status,r=call('POST',f'/api/v1/collections/{c["id"]}/cases',{'name':'x','source':'1','expected':{'kind':'value','value':'1','extra':0}},h); self.assertEqual(status,400)
    def test_cases_preserve_order_and_snapshot(self):
        _,r=self.collection(); c=r['body']['collection']; h={'Content-Type':'application/json','If-Match':'"1"'}
        _,r=call('POST',f'/api/v1/collections/{c["id"]}/cases',{'name':'b','source':'2','expected':{'kind':'value','value':'2'}},h); c=r['body']['collection']; h['If-Match']='"2"'
        _,r=call('POST',f'/api/v1/collections/{c["id"]}/cases',{'name':'a','source':'1','expected':{'kind':'error','category':'syntax'}},h); c=r['body']['collection']; self.assertEqual([x['name'] for x in c['cases']],['b','a'])
        self.collection('second'); _,r=call('GET','/api/v1/collections?limit=1'); cursor=r['body']['next_cursor']; self.collection('later'); status,r=call('GET','/api/v1/collections?limit=1&cursor='+cursor); self.assertEqual(status,200); self.assertEqual(len(r['body']['items']),1)
    def test_collection_crud_and_case_mutations(self):
        status,r=self.collection(); self.assertEqual(status,201); c=r['body']['collection']; self.assertEqual(c['revision'],1)
        status,r=call('GET',f'/api/v1/collections/{c["id"]}'); self.assertEqual(status,200); self.assertEqual(r['body']['collection']['cases'],[])
        h={'Content-Type':'application/json','If-Match':'"1"'}; case={'name':'first','source':'42','expected':{'kind':'value','value':'42'}}
        status,r=call('POST',f'/api/v1/collections/{c["id"]}/cases',case,h); self.assertEqual(status,201); c=r['body']['collection']; self.assertEqual(c['revision'],2); cid=c['cases'][0]['id']
        h['If-Match']='"2"'; updated={**case,'name':'renamed','description':'edited'}
        status,r=call('PUT',f'/api/v1/collections/{c["id"]}/cases/{cid}',updated,h); self.assertEqual(status,200); c=r['body']['collection']; self.assertEqual(c['cases'][0]['name'],'renamed'); self.assertEqual(c['revision'],3)
        h['If-Match']='"3"'; status,r=call('DELETE',f'/api/v1/collections/{c["id"]}/cases/{cid}',None,h); self.assertEqual(status,200); self.assertEqual(r['body']['collection']['cases'],[])
        h['If-Match']='"4"'; status,r=call('PUT',f'/api/v1/collections/{c["id"]}',{'name':'C2','description':'new'},h); self.assertEqual(status,200); self.assertEqual(r['body']['collection']['revision'],5)
        status,_=call('DELETE',f'/api/v1/collections/{c["id"]}',None,{'If-Match':'"5"'}); self.assertEqual(status,204)
        status,_=call('GET',f'/api/v1/collections/{c["id"]}'); self.assertEqual(status,404)
    def test_contract_method_and_precondition_errors(self):
        status,_=call('PUT','/api/v1/collections/unknown',{'name':'x'},{'Content-Type':'application/json'}); self.assertEqual(status,404)
        _,r=self.collection(); ident=r['body']['collection']['id']; status,r=call('POST',f'/api/v1/collections/{ident}/cases',{'name':'x','source':'1','expected':{'kind':'value','value':'1'}},{'Content-Type':'application/json'}); self.assertEqual(status,428)
        status,_=call('GET',f'/api/v1/collections/{ident}/cases'); self.assertEqual(status,405)
        status,_=call('GET','/api/v1/collections?limit=0'); self.assertEqual(status,400)
        status,_=call('GET','/api/v1/collections?cursor=not-a-real-cursor'); self.assertEqual(status,400)
    def test_field_types_blank_sizes_unknown_fields_and_body_limit(self):
        bad_requests=[
            {'name':'','source':'1'},
            {'name':'p','source':''},
            {'name':'p','source':12},
            {'name':12,'source':'1'},
            {'name':'p','source':'1','description':12},
            {'name':'p','source':'1','extra':True},
        ]
        for body in bad_requests:
            status,_=call('POST','/api/v1/programs',body,{'Content-Type':'application/json'}); self.assertEqual(status,400)
        status,_=call('POST','/api/v1/programs',{'name':'p','source':'x'*(validation.MAX_SOURCE+1)},{'Content-Type':'application/json'}); self.assertEqual(status,400)
        status,_=call('POST','/api/v1/programs',{'name':'p','source':'1','description':'x'*(validation.MAX_DESCRIPTION+1)},{'Content-Type':'application/json'}); self.assertEqual(status,400)
        status,_=call('POST','/api/v1/programs',{'name':'p','source':'x'*validation.MAX_BODY},{'Content-Type':'application/json'}); self.assertEqual(status,413)
        status,_=call('POST','/api/v1/collections',{'name':'  '},{'Content-Type':'application/json'}); self.assertEqual(status,400)
        status,r=self.collection(); cid=r['body']['collection']['id']; status,_=call('POST',f'/api/v1/collections/{cid}/cases',{'name':'x','source':'1','expected':{'kind':'error','category':'bad'}},{'Content-Type':'application/json','If-Match':'"1"'}); self.assertEqual(status,400)
    def test_capacity_limits(self):
        app.DB=InMemoryDatabase(max_records=1,max_cases=1)
        self.program(); status,r=self.collection('second'); self.assertEqual(status,409); self.assertEqual(r['body']['error']['code'],'capacity_limit')
        app.DB=InMemoryDatabase(max_records=10,max_cases=1); status,r=self.collection(); c=r['body']['collection']; h={'Content-Type':'application/json','If-Match':'"1"'}; case={'name':'one','source':'1','expected':{'kind':'value','value':'1'}}
        status,r=call('POST',f'/api/v1/collections/{c["id"]}/cases',case,h); self.assertEqual(status,201); status,r=call('POST',f'/api/v1/collections/{c["id"]}/cases',{**case,'name':'two'}, {'Content-Type':'application/json','If-Match':'"2"'}); self.assertEqual(status,409)
    def test_snapshot_freezes_updates_deletes_and_cursor_reuse(self):
        self.program('one'); self.program('two'); status,r=call('GET','/api/v1/programs?limit=1'); first=r['body']['items'][0]; cursor=r['body']['next_cursor']; self.assertIsNotNone(cursor)
        call('PUT',f'/api/v1/programs/{first["id"]}',{'name':'changed','source':'new'},{'Content-Type':'application/json','If-Match':'"1"'}); call('DELETE',f'/api/v1/programs/{first["id"]}',None,{'If-Match':'"2"'})
        status,r=call('GET','/api/v1/programs?limit=1&cursor='+cursor); self.assertEqual(status,200); self.assertEqual(r['body']['items'][0]['name'],'two')
        status,_=call('GET','/api/v1/programs?limit=1&cursor='+cursor); self.assertEqual(status,400)
    def test_precondition_variants_and_cross_kind_cursor(self):
        status,r=self.program(); pid=r['body']['program']['id']; status,_=call('PUT',f'/api/v1/programs/{pid}',{'name':'x','source':'1'}); self.assertEqual(status,428)
        status,_=call('PUT',f'/api/v1/programs/{pid}',{'name':'x','source':'1'},{'Content-Type':'application/json','If-Match':'1'}); self.assertEqual(status,400)
        status,_=call('DELETE',f'/api/v1/programs/{pid}',None,{'If-Match':'"99"'}); self.assertEqual(status,409)
        _,r=call('GET','/api/v1/programs'); cursor=r['body']['next_cursor'];
        if cursor:
            status,_=call('GET','/api/v1/collections?cursor='+cursor); self.assertEqual(status,400)
    def test_atomic_same_revision(self):
        _,r=self.program(); p=r['body']['program']; results=[]; barrier=threading.Barrier(2)
        def worker(n):
            barrier.wait(); results.append(call('PUT',f'/api/v1/programs/{p["id"]}',{'name':n,'source':'1'},{'Content-Type':'application/json','If-Match':'"1"'})[0])
        a=threading.Thread(target=worker,args=('one',)); b=threading.Thread(target=worker,args=('two',)); a.start(); b.start(); a.join(); b.join(); self.assertEqual(sorted(results),[200,409])

if __name__=='__main__': unittest.main()
