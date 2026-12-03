import json, sqlite3
from datetime import datetime, timezone
from backend.config import DB_PATH

class EventStore:
    def __init__(self, path=DB_PATH):
        self.path = path
        self.initialize()

    def connect(self):
        con = sqlite3.connect(self.path, check_same_thread=False)
        con.row_factory = sqlite3.Row
        return con

    def initialize(self):
        with self.connect() as con:
            con.execute('''CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                event_type TEXT NOT NULL,
                severity TEXT NOT NULL,
                description TEXT NOT NULL,
                measurements TEXT NOT NULL,
                dedupe_key TEXT
            )''')
            con.execute('CREATE INDEX IF NOT EXISTS idx_events_time ON events(timestamp DESC)')

    def add(self, event_type, severity, description, measurements=None, dedupe_key=None):
        with self.connect() as con:
            if dedupe_key:
                row = con.execute('SELECT id FROM events WHERE dedupe_key=? ORDER BY id DESC LIMIT 1', (dedupe_key,)).fetchone()
                if row:
                    return row['id']
            cur = con.execute('INSERT INTO events(timestamp,event_type,severity,description,measurements,dedupe_key) VALUES(?,?,?,?,?,?)',
                (datetime.now(timezone.utc).isoformat(), event_type, severity, description, json.dumps(measurements or {}), dedupe_key))
            return cur.lastrowid

    def list(self, limit=200, severity=None, event_type=None):
        sql, args = 'SELECT * FROM events WHERE 1=1', []
        if severity:
            sql += ' AND severity=?'; args.append(severity.upper())
        if event_type:
            sql += ' AND event_type=?'; args.append(event_type)
        sql += ' ORDER BY timestamp DESC, id DESC LIMIT ?'; args.append(max(1, min(int(limit), 1000)))
        with self.connect() as con:
            rows = con.execute(sql, args).fetchall()
        return [dict(id=r['id'], timestamp=r['timestamp'], event_type=r['event_type'], severity=r['severity'], description=r['description'], measurements=json.loads(r['measurements'])) for r in rows]
