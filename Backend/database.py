"""Thin SQL layer. Production = MySQL (PyMySQL). DB_BACKEND=sqlite is for offline tests only.
All SQL in the code base is written with %s placeholders and plain portable syntax."""
import json, sqlite3, threading, datetime as dt
from contextlib import contextmanager
from Backend import config

def now() -> str:
    return dt.datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")

def iso(ts):
    """DB timestamp -> ISO-8601 UTC string for the API."""
    if ts is None: return None
    if isinstance(ts, (dt.datetime, dt.date)): return ts.strftime("%Y-%m-%dT%H:%M:%SZ")
    s = str(ts).replace(" ", "T"); return s if s.endswith("Z") else s + "Z"

def j(v): return json.dumps(v, default=str)
def unj(v, default=None):
    if v is None or v == "": return default
    try: return json.loads(v)
    except Exception: return default

# table name -> (columns, indexes). {PK} expands per dialect.
SCHEMA = {
 "users": (["id {PK}", "full_name VARCHAR(120) NOT NULL", "email VARCHAR(190) NOT NULL UNIQUE", "password_hash VARCHAR(255) NOT NULL",
            "role VARCHAR(10) NOT NULL DEFAULT 'user'", "status VARCHAR(12) NOT NULL DEFAULT 'active'", "created_at DATETIME NOT NULL", "last_login DATETIME NULL"], []),
 "predictions": (["id {PK}", "public_id VARCHAR(24) NOT NULL UNIQUE", "user_id INT NOT NULL", "created_at DATETIME NOT NULL", "origin VARCHAR(40) NOT NULL",
                  "destination VARCHAR(40) NOT NULL", "cargo_type VARCHAR(40) NOT NULL", "transport_mode VARCHAR(40) NOT NULL", "tonnage DOUBLE NOT NULL",
                  "rate DOUBLE NOT NULL", "total DOUBLE NOT NULL", "latency_ms DOUBLE NULL", "model_version VARCHAR(40) NULL",
                  "inputs_json {LONG} NOT NULL", "result_json {LONG} NOT NULL"], ["user_id", "created_at"]),
 "recommendations": (["id {PK}", "prediction_id INT NOT NULL UNIQUE", "user_id INT NOT NULL", "created_at DATETIME NOT NULL", "arm VARCHAR(30) NOT NULL",
                      "policy_version INT NOT NULL", "propensity DOUBLE NOT NULL", "explored TINYINT NOT NULL DEFAULT 0", "recommended_vessel VARCHAR(30) NOT NULL", "recommended_charter VARCHAR(30) NOT NULL", "profile_source VARCHAR(10) NOT NULL DEFAULT 'policy'",
                      "context_json {LONG} NOT NULL", "options_json {LONG} NOT NULL", "trace_json {LONG} NOT NULL"], ["user_id"]),
 "feedback": (["id {PK}", "recommendation_id INT NOT NULL UNIQUE", "user_id INT NOT NULL", "created_at DATETIME NOT NULL", "used TINYINT NOT NULL",
               "not_used_reason VARCHAR(255) NULL", "satisfaction INT NULL", "actual_cost_usd_per_tonne DOUBLE NULL", "actual_transit_days DOUBLE NULL",
               "was_delayed TINYINT NULL", "actual_vessel VARCHAR(30) NULL", "actual_charter VARCHAR(30) NULL", "comments TEXT NULL"], ["user_id"]),
 "reward_records": (["id {PK}", "feedback_id INT NOT NULL UNIQUE", "recommendation_id INT NOT NULL", "user_id INT NOT NULL", "created_at DATETIME NOT NULL",
                     "arm VARCHAR(30) NOT NULL", "reward DOUBLE NOT NULL", "components_json TEXT NOT NULL", "used_in_version INT NULL"], ["used_in_version"]),
 "rl_policy_versions": (["id {PK}", "version INT NOT NULL UNIQUE", "created_at DATETIME NOT NULL", "status VARCHAR(12) NOT NULL", "parent_version INT NULL",
                         "n_samples INT NOT NULL DEFAULT 0", "params_json {LONG} NOT NULL", "validation_json {LONG} NULL", "note VARCHAR(255) NULL", "triggered_by VARCHAR(190) NULL"], []),
 "chat_messages": (["id {PK}", "user_id INT NOT NULL", "created_at DATETIME NOT NULL", "role VARCHAR(10) NOT NULL", "content {LONG} NOT NULL",
                    "sources_json TEXT NULL", "grounded TINYINT NULL", "llm_used TINYINT NULL"], ["user_id"]),
 "news_items": (["id {PK}", "link_hash CHAR(40) NOT NULL UNIQUE", "source VARCHAR(80) NOT NULL", "title VARCHAR(500) NOT NULL", "link VARCHAR(1000) NOT NULL",
                 "summary TEXT NULL", "image_url VARCHAR(1000) NULL", "category VARCHAR(30) NULL", "published_at DATETIME NULL", "fetched_at DATETIME NOT NULL"], ["published_at"]),
 "news_sources": (["name VARCHAR(80) NOT NULL PRIMARY KEY", "url VARCHAR(500) NOT NULL", "last_attempt_at DATETIME NULL", "last_ok_at DATETIME NULL",
                   "last_error VARCHAR(300) NULL", "item_count INT NOT NULL DEFAULT 0"], []),
 "audit_logs": (["id {PK}", "created_at DATETIME NOT NULL", "type VARCHAR(30) NOT NULL", "level VARCHAR(10) NOT NULL", "user_email VARCHAR(190) NULL", "message VARCHAR(500) NOT NULL"],
                ["created_at", "type"]),
}

def ddl(dialect):
    pk = "INT AUTO_INCREMENT PRIMARY KEY" if dialect == "mysql" else "INTEGER PRIMARY KEY AUTOINCREMENT"
    out = []
    for t, (cols, idx) in SCHEMA.items():
        c = [x.replace("{PK}", pk).replace("{LONG}", "LONGTEXT" if dialect == "mysql" else "TEXT") for x in cols]
        if dialect == "mysql":
            c += ["KEY idx_%s_%s (%s)" % (t, i, i) for i in idx]
            out.append("CREATE TABLE IF NOT EXISTS %s (\n  %s\n) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;" % (t, ",\n  ".join(c)))
        else:
            c = [x.replace(" DATETIME", " TEXT").replace(" DOUBLE", " REAL").replace(" TINYINT", " INTEGER") for x in c]
            out.append("CREATE TABLE IF NOT EXISTS %s (%s);" % (t, ", ".join(c)))
            out += ["CREATE INDEX IF NOT EXISTS idx_%s_%s ON %s (%s);" % (t, i, t, i) for i in idx]
    return out


class Database:
    def __init__(self):
        self.kind = config.DB_BACKEND
        self._lock = threading.RLock()
        if self.kind == "sqlite":
            self._sq = sqlite3.connect(config.SQLITE_PATH, check_same_thread=False, isolation_level=None)
            self._sq.row_factory = sqlite3.Row
        else:
            import pymysql  # noqa: F401  (imported lazily so sqlite tests do not need it)

    def _my(self):
        import pymysql
        return pymysql.connect(host=config.DB_HOST, port=config.DB_PORT, user=config.DB_USER, password=config.DB_PASSWORD, database=config.DB_NAME,
                               charset="utf8mb4", autocommit=True, cursorclass=pymysql.cursors.DictCursor, connect_timeout=8)

    def _norm(self, row):
        return {k: (v.strftime("%Y-%m-%d %H:%M:%S") if isinstance(v, dt.datetime) else v) for k, v in dict(row).items()}

    def query(self, sql, params=()):
        if self.kind == "sqlite":
            with self._lock:
                return [self._norm(r) for r in self._sq.execute(sql.replace("%s", "?"), params).fetchall()]
        c = self._my()
        try:
            with c.cursor() as cur:
                cur.execute(sql, params); return [self._norm(r) for r in cur.fetchall()]
        finally: c.close()

    def one(self, sql, params=()):
        r = self.query(sql, params); return r[0] if r else None

    def execute(self, sql, params=()):
        """Returns last inserted id (or affected rows for UPDATE/DELETE)."""
        if self.kind == "sqlite":
            with self._lock:
                cur = self._sq.execute(sql.replace("%s", "?"), params); return cur.lastrowid if sql.lstrip().upper().startswith("INSERT") else cur.rowcount
        c = self._my()
        try:
            with c.cursor() as cur:
                cur.execute(sql, params); return cur.lastrowid if sql.lstrip().upper().startswith("INSERT") else cur.rowcount
        finally: c.close()

    def init_schema(self):
        if self.kind == "mysql":
            import pymysql
            c = pymysql.connect(host=config.DB_HOST, port=config.DB_PORT, user=config.DB_USER, password=config.DB_PASSWORD, charset="utf8mb4", autocommit=True)
            with c.cursor() as cur: cur.execute("CREATE DATABASE IF NOT EXISTS `%s` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci" % config.DB_NAME)
            c.close()
        for stmt in ddl(self.kind): self.execute(stmt)

    def ping(self):
        try: self.one("SELECT 1 AS ok"); return True
        except Exception: return False


db = Database()
