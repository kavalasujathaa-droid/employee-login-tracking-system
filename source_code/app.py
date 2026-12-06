"""ELTS academic prototype. All timestamps stored as Unix UTC seconds."""
import csv
import io
import os
import re
import secrets
import sqlite3
import time
from datetime import datetime, timedelta, timezone
from functools import wraps
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from flask import Flask, g, request, session, jsonify, render_template, redirect, url_for, abort, Response
from werkzeug.security import generate_password_hash, check_password_hash

ROOT = Path(__file__).resolve().parent
IDLE_SECONDS = 1800
LOCK_SECONDS = 3600
MAX_FAILURES = 5
try:
    LOCAL_ZONE = ZoneInfo('Asia/Kolkata')
except ZoneInfoNotFoundError:
    LOCAL_ZONE = timezone(timedelta(hours=5, minutes=30))


def create_app(config=None):
    app = Flask(__name__, template_folder=str(ROOT.parent / "frontend" / "templates"), static_folder=str(ROOT.parent / "frontend" / "static"))
    app.config.update(SECRET_KEY=os.environ.get('SECRET_KEY') or secrets.token_hex(32),
                      DATABASE=os.environ.get('ELTS_DATABASE', str(ROOT / 'elts.db')),
                      MAX_CONTENT_LENGTH=64 * 1024, SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax',
                      SESSION_COOKIE_SECURE=os.environ.get('ELTS_HTTPS') == '1')
    if config:
        app.config.update(config)

    def db():
        if 'db' not in g:
            g.db = sqlite3.connect(app.config['DATABASE'])
            g.db.row_factory = sqlite3.Row
            g.db.execute('PRAGMA foreign_keys=ON')
        return g.db

    @app.teardown_appcontext
    def close_db(error=None):
        conn = g.pop('db', None)
        if conn is not None:
            conn.close()

    def now():
        return int(time.time())

    def local_date(ts):
        return datetime.fromtimestamp(ts, LOCAL_ZONE)

    def csrf_token():
        if 'csrf' not in session:
            session['csrf'] = secrets.token_urlsafe(32)
        return session['csrf']

    def payload():
        data = request.get_json(silent=True) if request.is_json else request.form
        return data if hasattr(data, 'get') else {}

    def finish(log_id, status, stamp):
        db().execute('UPDATE login_logs SET logout_time=?, duration=MAX(0,?-login_time), status=? WHERE id=? AND status=\'active\'',
                     (stamp, stamp, status, log_id))

    @app.before_request
    def security():
        if request.endpoint == 'static':
            return
        t = now()
        # Close idle sessions even when another user accesses the application.
        db().execute("UPDATE login_logs SET logout_time=last_activity+?, duration=MAX(0,last_activity+?-login_time), status='timed_out' WHERE status='active' AND last_activity<=?", (IDLE_SECONDS, IDLE_SECONDS, t-IDLE_SECONDS))
        db().commit()
        if request.method in ('POST', 'PUT', 'PATCH', 'DELETE'):
            supplied = request.headers.get('X-CSRF-Token') or payload().get('csrf_token', '')
            if not isinstance(supplied, str) or not session.get('csrf') or not secrets.compare_digest(session['csrf'], supplied):
                abort(400, 'Invalid CSRF token')
        g.user = None
        if session.get('user_id'):
            user = db().execute('SELECT * FROM users WHERE id=? AND active=1', (session['user_id'],)).fetchone()
            log = db().execute("SELECT id FROM login_logs WHERE id=? AND user_id=? AND status='active'", (session.get('log_id'), session['user_id'])).fetchone()
            if user and log:
                g.user = user
                db().execute('UPDATE login_logs SET last_activity=? WHERE id=?', (t, log['id']))
                db().commit()
            else:
                if log:
                    finish(log['id'], 'logged_out', t)
                    db().commit()
                session.clear()

    def require(*roles):
        def decorate(fn):
            @wraps(fn)
            def wrapped(*args, **kwargs):
                if not g.user:
                    if request.path.startswith('/api/'):
                        abort(401)
                    return redirect(url_for('index'))
                if roles and g.user['role'] not in roles:
                    abort(403)
                return fn(*args, **kwargs)
            return wrapped
        return decorate

    @app.errorhandler(400)
    @app.errorhandler(401)
    @app.errorhandler(403)
    @app.errorhandler(404)
    @app.errorhandler(413)
    def error(e):
        return jsonify(error=e.description), e.code

    @app.after_request
    def response_headers(response):
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['Referrer-Policy'] = 'no-referrer'
        response.headers['Content-Security-Policy'] = "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
        if request.endpoint != 'static':
            response.headers['Cache-Control'] = 'no-store'
        return response

    def visible_logs():
        role = g.user['role']
        sql = 'SELECT l.*, u.full_name, u.dept_id FROM login_logs l LEFT JOIN users u ON l.user_id=u.id WHERE 1=1'
        args = []
        if role == 'manager':
            sql += ' AND u.dept_id=?'
            args.append(g.user['dept_id'])
        elif role == 'employee':
            sql += ' AND l.user_id=?'
            args.append(g.user['id'])
        return sql, args

    def safe_user(u):
        return {k:u[k] for k in ('id','username','email','full_name','role','dept_id','shift_start','active','locked_until')}

    def audit(u, identifier, status, t, late=0):
        agent = request.user_agent.string[:500]
        device = 'Mobile' if re.search('Android|iPhone|Mobile', agent, re.I) else 'Desktop/Other'
        return db().execute('INSERT INTO login_logs(user_id,identifier,login_time,last_activity,status,ip_address,browser,device,is_late) VALUES(?,?,?,?,?,?,?,?,?)',
                            (u['id'] if u else None,identifier[:254],t,t,status,request.remote_addr,agent,device,late)).lastrowid

    @app.get('/')
    def index():
        return render_template('index.html', user=safe_user(g.user) if g.user else None, csrf=csrf_token())

    @app.get('/api/csrf')
    def csrf():
        return jsonify(csrf_token=csrf_token())

    @app.post('/api/login')
    def login():
        if g.user:
            return jsonify(error='Log out before switching accounts'), 409
        data = payload()
        identifier = str(data.get('identifier','')).strip()
        password = str(data.get('password',''))
        if not identifier or not password:
            return jsonify(error='Credentials required'), 400
        t = now()
        conn = db()
        conn.execute('BEGIN IMMEDIATE')
        u = conn.execute('SELECT * FROM users WHERE username=? OR email=?', (identifier,identifier)).fetchone()
        if u and u['locked_until'] > t:
            audit(u,identifier,'locked',t); conn.commit()
            return jsonify(error='Account temporarily locked'), 423
        if u and not u['active']:
            audit(u,identifier,'inactive',t); conn.commit()
            return jsonify(error='Invalid credentials'), 401
        if not u or not check_password_hash(u['password_hash'], password):
            status = 'failed'
            if u:
                attempts = (0 if u['locked_until'] and u['locked_until']<=t else u['failed_attempts'])+1
                locked = t+LOCK_SECONDS if attempts>=MAX_FAILURES else 0
                status = 'locked' if locked else 'failed'
                conn.execute('UPDATE users SET failed_attempts=?,locked_until=? WHERE id=?',(attempts,locked,u['id']))
            audit(u,identifier,status,t); conn.commit()
            return jsonify(error='Account temporarily locked' if status=='locked' else 'Invalid credentials'), (423 if status=='locked' else 401)
        conn.execute('UPDATE users SET failed_attempts=0,locked_until=0 WHERE id=?',(u['id'],))
        local = local_date(t)
        midnight = int(local.replace(hour=0,minute=0,second=0,microsecond=0).timestamp())
        first = conn.execute("SELECT is_late FROM login_logs WHERE user_id=? AND login_time>=? AND status IN ('active','logged_out','timed_out') ORDER BY login_time,id LIMIT 1",(u['id'],midnight)).fetchone()
        late = first['is_late'] if first else int(local.strftime('%H:%M:%S')>u['shift_start']+':00')
        log_id = audit(u,identifier,'active',t,late)
        conn.commit()
        session.clear()
        session.update(user_id=u['id'],log_id=log_id,csrf=secrets.token_urlsafe(32))
        return jsonify(message='Login successful', role=u['role'], is_late=bool(late),csrf_token=session['csrf'])

    @app.post('/api/logout')
    @require()
    def logout():
        finish(session['log_id'],'logged_out',now()); db().commit(); session.clear()
        return jsonify(message='Logged out')

    @app.get('/api/dashboard')
    @require()
    def dashboard():
        t=now(); local=local_date(t)
        week=int((local-timedelta(days=local.weekday())).replace(hour=0,minute=0,second=0,microsecond=0).timestamp())
        midnight=int(local.replace(hour=0,minute=0,second=0,microsecond=0).timestamp())
        sql,args=visible_logs()
        rows=db().execute(sql+' AND l.login_time>=? ORDER BY l.login_time DESC,l.id DESC',args+[week]).fetchall()
        success=[r for r in rows if r['status'] in ('active','logged_out','timed_out')]
        online=db().execute(sql+" AND l.status='active'",args).fetchall()
        recent=db().execute(sql+' ORDER BY l.login_time DESC,l.id DESC LIMIT 10',args).fetchall()
        own_today=[r for r in reversed(success) if r['user_id']==g.user['id'] and r['login_time']>=midnight]
        return jsonify(user=safe_user(g.user),weekly_hours=round(sum((r['duration'] if r['duration'] is not None else t-r['login_time']) for r in success)/3600,2),
                       online_users=len({r['user_id'] for r in online}),late_today=len({r['user_id'] for r in success if r['login_time']>=midnight and r['is_late']}),
                       punctuality=('Late' if own_today[0]['is_late'] else 'On Time') if own_today else 'No login today',recent_logs=[dict(r) for r in recent])

    @app.get('/api/health')
    def health():
        db().execute('SELECT 1').fetchone()
        return jsonify(status='ok')

    @app.get('/api/analytics')
    @require()
    def analytics():
        t=now(); today=local_date(t).replace(hour=0,minute=0,second=0,microsecond=0)
        start=today-timedelta(days=13)
        sql,args=visible_logs()
        records=db().execute(sql+" AND l.login_time>=? AND l.login_time<?",args+[int(start.timestamp()),int((today+timedelta(days=1)).timestamp())]).fetchall()
        buckets={(start+timedelta(days=i)).date().isoformat(): {'date':(start+timedelta(days=i)).date().isoformat(),'successful':0,'failed':0,'late':0} for i in range(14)}
        for r in records:
            day=buckets[local_date(r['login_time']).date().isoformat()]
            if r['status'] in ('active','logged_out','timed_out'):
                day['successful']+=1; day['late']+=int(bool(r['is_late']))
            else:
                day['failed']+=1
        return jsonify(days=list(buckets.values()))

    @app.get('/api/logs')
    @require()
    def logs():
        sql,args=visible_logs()
        status=request.args.get('status')
        if status:
            if status not in ('active','logged_out','timed_out','failed','locked','inactive'): abort(400,'Invalid status')
            sql+=' AND l.status=?'; args.append(status)
        query=request.args.get('q','').strip()[:100]
        if query:
            sql+=" AND (instr(lower(coalesce(u.full_name,'')),lower(?))>0 OR instr(lower(l.identifier),lower(?))>0)"; args.extend([query,query])
        date=request.args.get('date')
        if date:
            try:
                day=datetime.strptime(date,'%Y-%m-%d').replace(tzinfo=LOCAL_ZONE)
            except ValueError: abort(400,'Invalid date')
            sql+=' AND l.login_time>=? AND l.login_time<?'; args.extend([int(day.timestamp()),int((day+timedelta(days=1)).timestamp())])
        return jsonify([dict(r) for r in db().execute(sql+' ORDER BY l.login_time DESC,l.id DESC LIMIT 200',args)])

    @app.get('/api/users')
    @require('admin')
    def users():
        return jsonify([safe_user(u) for u in db().execute('SELECT * FROM users ORDER BY id')])

    @app.get('/api/departments')
    @require('admin')
    def departments():
        return jsonify([dict(r) for r in db().execute('SELECT * FROM departments ORDER BY id')])

    @app.post('/api/users')
    @require('admin')
    def add_user():
        data=payload()
        username,email,name,password,role=[str(data.get(k,'')).strip() for k in ('username','email','full_name','password','role')]
        shift=str(data.get('shift_start','09:00'))
        dept=data.get('dept_id') or None
        if not re.fullmatch(r'[A-Za-z0-9_.-]{1,64}',username) or '@' not in email or not name or len(password)<8 or role not in ('admin','manager','employee') or not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',shift) or (role=='manager' and not dept):
            return jsonify(error='Invalid user details'),400
        try:
            cur=db().execute('INSERT INTO users(username,email,full_name,password_hash,role,dept_id,shift_start) VALUES(?,?,?,?,?,?,?)', (username,email,name,generate_password_hash(password,method='pbkdf2:sha256:600000'),role,dept,shift)); db().commit()
        except (sqlite3.IntegrityError,sqlite3.ProgrammingError):
            db().rollback(); return jsonify(error='Duplicate or invalid user/department'),409
        return jsonify(id=cur.lastrowid),201

    @app.post('/api/users/<int:user_id>/unlock')
    @require('admin')
    def unlock(user_id):
        cur=db().execute('UPDATE users SET failed_attempts=0,locked_until=0 WHERE id=?',(user_id,)); db().commit()
        if not cur.rowcount: abort(404)
        return jsonify(message='Account unlocked')

    @app.post('/api/users/<int:user_id>/active')
    @require('admin')
    def set_active(user_id):
        active=payload().get('active')
        if not isinstance(active,bool) or user_id==g.user['id']: abort(400,'Boolean active required; cannot disable own account')
        cur=db().execute('UPDATE users SET active=? WHERE id=?',(int(active),user_id))
        if not cur.rowcount: abort(404)
        if not active:
            t=now()
            db().execute("UPDATE login_logs SET status='logged_out',logout_time=?,duration=MAX(0,?-login_time) WHERE user_id=? AND status='active'",(t,t,user_id))
        db().commit(); return jsonify(message='Account updated')

    @app.get('/api/reports')
    @require('admin','manager')
    def reports():
        period=request.args.get('period','daily')
        try:
            day=datetime.strptime(request.args.get('date',local_date(now()).strftime('%Y-%m-%d')),'%Y-%m-%d').replace(tzinfo=LOCAL_ZONE)
            if period=='daily': start,end=day,day+timedelta(days=1)
            elif period=='weekly':
                start=day-timedelta(days=day.weekday()); end=start+timedelta(days=7)
            elif period=='monthly':
                start=day.replace(day=1); end=(start.replace(day=28)+timedelta(days=4)).replace(day=1)
            else: raise ValueError()
        except ValueError: abort(400,'Invalid date or period')
        sql,args=visible_logs()
        rows=db().execute(sql+" AND l.login_time>=? AND l.login_time<? AND l.status IN ('active','logged_out','timed_out') ORDER BY l.login_time",args+[int(start.timestamp()),int(end.timestamp())]).fetchall()
        records=[dict(r) for r in rows]
        if request.args.get('format')=='csv':
            out=io.StringIO(); fields=['user_id','full_name','login_time','logout_time','duration','status','is_late']
            writer=csv.DictWriter(out,fieldnames=fields,extrasaction='ignore'); writer.writeheader()
            for row in records:
                row=row.copy()
                for k in ('login_time','logout_time'):
                    row[k]=local_date(row[k]).isoformat() if row[k] is not None else ''
                if row['full_name'] and row['full_name'].lstrip().startswith(('=','+','-','@','\t','\r')): row['full_name']="'"+row['full_name']
                writer.writerow(row)
            return Response(out.getvalue(),mimetype='text/csv',headers={'Content-Disposition':'attachment; filename=attendance.csv'})
        return jsonify(period=period,start=start.date().isoformat(),end_exclusive=end.date().isoformat(),records=records)

    def init_db():
        db().executescript((ROOT/'schema.sql').read_text()); db().commit()
    app.init_db=init_db
    with app.app_context(): init_db()
    return app


if __name__=='__main__':
    create_app().run(host='127.0.0.1',port=5000,debug=False)
