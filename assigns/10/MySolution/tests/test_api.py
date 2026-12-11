from pathlib import Path
import tempfile
from dbservice import create_app
from dbservice.store import SQLiteStore

def client():
    app=create_app(SQLiteStore(tempfile.mktemp(suffix='.sqlite3'))); app.config['TESTING']=True
    return app.test_client()

def csrf(c): return c.get('/api/v1/auth/csrf').get_json()['csrf_token']

def signed_in(c, username='Alice_1'):
    token=csrf(c); password='a sufficiently long password'
    assert c.post('/api/v1/auth/register',json={'username':username,'password':password},headers={'X-CSRF-Token':token}).status_code == 201
    response=c.post('/api/v1/auth/login',json={'username':username,'password':password},headers={'X-CSRF-Token':token})
    assert response.status_code == 200
    return response.get_json()['csrf_token']

def test_anonymous_workspace_is_available_without_durable_storage():
    c=client(); assert c.get('/api/v1/programs').status_code == 200
    token = csrf(c)
    response = c.post('/api/v1/programs',json={'name':'temporary','source':'1'},headers={'X-CSRF-Token':token})
    assert response.status_code == 201
    db = c.application.extensions['database_store'].connect()
    assert db.execute('SELECT count(*) FROM programs').fetchone()[0] == 0
    db.close()
    token=signed_in(c); assert c.get('/api/v1/auth/me').get_json()['account']['username']=='Alice_1'
    response=c.post('/api/v1/programs',json={'name':'p','source':'1'},headers={'X-CSRF-Token':token})
    assert response.status_code==201

def test_csrf_and_durable_owner_scope():
    c=client(); token=signed_in(c)
    assert c.post('/api/v1/programs',json={'name':'p','source':'1'}).status_code == 403
    row=c.post('/api/v1/programs',json={'name':'p','source':'1'},headers={'X-CSRF-Token':token}).get_json()['program']
    db=Path(c.application.extensions['database_store'].path); assert db.exists()
    assert c.get('/api/v1/programs').get_json()['items'][0]['id']==row['id']

def test_password_policy_and_generic_login_error():
    c=client(); token=csrf(c)
    assert c.post('/api/v1/auth/register',json={'username':'ab','password':'long enough password'},headers={'X-CSRF-Token':token}).status_code==400
    assert c.post('/api/v1/auth/login',json={'username':'unknown','password':'long enough password'},headers={'X-CSRF-Token':token}).status_code==401
