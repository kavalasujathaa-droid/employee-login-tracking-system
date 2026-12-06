"""Create synthetic demo users. Do not use demo credentials in production."""
from app import create_app
import sqlite3
from werkzeug.security import generate_password_hash

DEMO_PASSWORD='DemoOnly123!'

def seed(database):
    with sqlite3.connect(database) as conn:
        conn.execute('PRAGMA foreign_keys=ON')
        conn.execute("INSERT OR IGNORE INTO departments(name) VALUES ('Engineering')")
        dept=conn.execute("SELECT id FROM departments WHERE name='Engineering'").fetchone()[0]
        for username,role,name in [('admin','admin','Demo Admin'),('manager','manager','Demo Manager'),('employee','employee','Demo Employee')]:
            conn.execute('INSERT OR IGNORE INTO users(username,email,full_name,password_hash,role,dept_id) VALUES(?,?,?,?,?,?)',(username,username+'@example.test',name,generate_password_hash(DEMO_PASSWORD,method='pbkdf2:sha256:600000'),role,dept))

if __name__=='__main__':
    app=create_app(); seed(app.config['DATABASE']); print('Demo accounts created: admin, manager, employee')
