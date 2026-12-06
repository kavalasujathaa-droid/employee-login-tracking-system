import sys
import sqlite3
import time
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app import create_app
from seed import seed, DEMO_PASSWORD

@pytest.fixture
def app(tmp_path):
    app=create_app({'TESTING':True,'SECRET_KEY':'test-only','DATABASE':str(tmp_path/'test.db')})
    seed(app.config['DATABASE'])
    return app

def post(client,path,data):
    token=client.get('/api/csrf').json['csrf_token']
    return client.post(path,json=data,headers={'X-CSRF-Token':token})

def login(client,name='employee',password=DEMO_PASSWORD):
    return post(client,'/api/login',{'identifier':name,'password':password})

def test_login_logout(app):
    with app.test_client() as c:
        assert login(c).status_code==200
        assert c.get('/api/dashboard').json['user']['role']=='employee'
        assert post(c,'/api/logout',{}).status_code==200
        assert c.get('/api/dashboard').status_code==401
    with sqlite3.connect(app.config['DATABASE']) as db:
        status, duration = db.execute('SELECT status,duration FROM login_logs').fetchone()
        assert status == 'logged_out' and duration >= 0

def test_csrf(app):
    with app.test_client() as c:
        assert c.post('/api/login',json={}).status_code==400

def test_roles(app):
    with app.test_client() as c:
        assert login(c).status_code==200
        assert c.get('/api/users').status_code==403
        assert c.get('/api/reports').status_code==403

def test_lock_and_unlock(app):
    with app.test_client() as c:
        for _ in range(4): assert login(c,password='wrong').status_code==401
        assert login(c,password='wrong').status_code==423
        assert login(c).status_code==423
    with app.test_client() as c:
        assert login(c,'admin').status_code==200
        uid=next(u['id'] for u in c.get('/api/users').json if u['username']=='employee')
        assert post(c,f'/api/users/{uid}/unlock',{}).status_code==200
    with app.test_client() as c: assert login(c).status_code==200

def test_idle_timeout(app):
    with app.test_client() as c:
        assert login(c).status_code==200
        with sqlite3.connect(app.config['DATABASE']) as db:
            db.execute('UPDATE login_logs SET login_time=?,last_activity=?',(int(time.time())-2000,int(time.time())-1801))
        assert c.get('/api/dashboard').status_code==401
    with sqlite3.connect(app.config['DATABASE']) as db:
        assert db.execute('SELECT status FROM login_logs').fetchone()[0]=='timed_out'

def test_manager_report(app):
    with app.test_client() as c:
        assert login(c,'manager').status_code==200
        assert c.get('/api/reports?period=weekly&format=csv').status_code==200
        assert c.get('/api/users').status_code==403

def test_admin_create(app):
    with app.test_client() as c:
        assert login(c,'admin').status_code==200
        result=post(c,'/api/users',{'username':'new','email':'new@example.test','full_name':'New Employee','role':'employee','password':DEMO_PASSWORD,'dept_id':1})
        assert result.status_code==201
        assert all('password_hash' not in u for u in c.get('/api/users').json)


def test_health_and_headers(app):
    with app.test_client() as c:
        r=c.get('/api/health')
        assert r.json=={'status':'ok'}
        assert r.headers['X-Frame-Options']=='DENY'
        assert r.headers['Cache-Control']=='no-store'
        assert 'Content-Security-Policy' in r.headers


def test_analytics_scope(app):
    with app.test_client() as c:
        assert c.get('/api/analytics').status_code==401
        assert login(c,'admin').status_code==200
    with app.test_client() as c:
        assert login(c,'employee').status_code==200
        days=c.get('/api/analytics').json['days']
        assert len(days)==14
        assert sum(d['successful'] for d in days)==1


def test_log_filters(app):
    with app.test_client() as c:
        assert login(c).status_code==200
        assert len(c.get('/api/logs?q=Demo%20Employee&status=active').json)==1
        assert c.get('/api/logs?q=not-found').json==[]
        assert c.get('/api/logs?date=invalid').status_code==400
        assert c.get('/api/logs?status=invalid').status_code==400


def test_manager_department_isolation(app):
    with sqlite3.connect(app.config['DATABASE']) as db:
        db.execute("INSERT INTO departments(name) VALUES ('Other')")
        db.execute("UPDATE users SET dept_id=(SELECT id FROM departments WHERE name='Other') WHERE username='employee'")
    with app.test_client() as c:
        assert login(c).status_code==200
    with app.test_client() as c:
        assert login(c,'manager').status_code==200
        assert all(r['identifier']=='manager' for r in c.get('/api/logs').json)
        assert all(r['identifier']=='manager' for r in c.get('/api/reports').json['records'])


def test_unknown_user_and_invalid_csrf(app):
    with app.test_client() as c:
        assert login(c,'unknown').status_code==401
        assert c.post('/api/login',json={'identifier':'admin','password':DEMO_PASSWORD},headers={'X-CSRF-Token':'invalid'}).status_code==400


def test_html_routes(app):
    with app.test_client() as c:
        assert b'Welcome back' in c.get('/').data
        assert login(c).status_code==200
        assert b'Login activity trend' in c.get('/').data
