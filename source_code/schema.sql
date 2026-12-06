PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS departments (
 id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS users (
 id INTEGER PRIMARY KEY, username TEXT NOT NULL COLLATE NOCASE UNIQUE,
 email TEXT NOT NULL COLLATE NOCASE UNIQUE, full_name TEXT NOT NULL,
 password_hash TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('admin','manager','employee')),
 dept_id INTEGER REFERENCES departments(id) ON DELETE SET NULL,
 shift_start TEXT NOT NULL DEFAULT '09:00', active INTEGER NOT NULL DEFAULT 1,
 failed_attempts INTEGER NOT NULL DEFAULT 0, locked_until INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS login_logs (
 id INTEGER PRIMARY KEY, user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
 identifier TEXT NOT NULL, login_time INTEGER NOT NULL, logout_time INTEGER,
 last_activity INTEGER, duration INTEGER, status TEXT NOT NULL CHECK(status IN ('active','logged_out','timed_out','failed','locked','inactive')),
 ip_address TEXT, browser TEXT, device TEXT, is_late INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_logs_user_time ON login_logs(user_id,login_time);
CREATE INDEX IF NOT EXISTS idx_logs_status ON login_logs(status);
