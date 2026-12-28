"""Supabase 같은 Postgres 데이터베이스를 db.py가 SQLite와 같은 방식으로 쓰게 해 주는 얇은 연결 층.

- 표는 public이 아닌 전용 스키마에 둔다. Supabase가 자동으로 공개하는 API에 드러나지 않는다. 행 단위 보호(RLS)도 켠다.
- Supabase의 Transaction pooler(포트 6543)에 맞춰, 연결에 상태를 남기지 않고 미리 준비한 문장(prepared statement)도 쓰지 않는다.
- 접속 정보는 Streamlit Secrets(또는 환경 변수)에서만 받는다. 연결이 끊기면 서버 기록에 주소와 계정 이름이 남을 수 있지만 비밀번호는 남지 않는다.

[생성형 AI 사용 공개] 이 파일의 코드는 생성형 AI(Anthropic Claude, Claude Code)로 작성했다.
"""
import re
import time
from functools import lru_cache

from psycopg import Connection, Error, conninfo
from psycopg_pool import ConnectionPool

LOCK = 7203001  # 이 앱만 쓰는 잠금 번호
IDLE_CHECK = 30  # 이만큼(초) 쉰 연결은 살아 있는지 먼저 확인한다
TABLES = "partners appointments messages members reviews ai_usage signals profiles requests blocks reports meta".split()
_NAMES = re.compile(rf"\b(FROM|INTO|UPDATE|TABLE IF NOT EXISTS|TABLE|ON)\s+({'|'.join(TABLES)})\b")
_TYPES = {"INTEGER PRIMARY KEY AUTOINCREMENT": "BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY", " BLOB": " BYTEA", " REAL": " DOUBLE PRECISION"}


class Row(dict):
    """sqlite3.Row처럼 이름과 순서 번호로 모두 읽을 수 있는 한 줄."""

    def __getitem__(self, key):
        return list(self.values())[key] if isinstance(key, int) else super().__getitem__(key)


def _rows(cursor):
    names = [c.name for c in cursor.description or []]
    return lambda values: Row(zip(names, values))


@lru_cache(None)
def translate(sql, schema):
    if sql == "BEGIN IMMEDIATE":  # SQLite의 쓰기 잠금처럼 확인과 저장 사이에 다른 요청이 끼어들지 못하게 한다
        return f"SELECT pg_advisory_xact_lock({LOCK})"
    if sql.startswith(("CREATE TABLE", "ALTER TABLE")):
        for old, new in _TYPES.items():
            sql = sql.replace(old, new)
    return _NAMES.sub(rf"\1 {schema}.\2", sql).replace("?", "%s")


def _clean(x):
    return x.replace("\x00", "") if isinstance(x, str) else x  # Postgres 글자 칸에는 NUL을 넣을 수 없다


class Session:
    """sqlite3 연결과 같은 사용법: `with closing(con)`은 돌려주기, `with con`은 한 묶음으로 저장하기."""

    def __init__(self, store):
        self.store, self.raw, self.unit = store, store.pool.getconn(), None

    def execute(self, sql, args=()):
        return self.raw.execute(translate(sql, self.store.schema), [_clean(a) for a in args] or None)

    def insert(self, sql, args):
        return self.execute(sql + " RETURNING id", args).fetchone()[0]

    def columns(self, table):
        q = "SELECT column_name FROM information_schema.columns WHERE table_schema=%s AND table_name=%s"
        return [r[0] for r in self.raw.execute(q, (self.store.schema, table))]

    def __enter__(self):
        self.unit = self.raw.transaction()
        self.unit.__enter__()
        return self

    def __exit__(self, *error):
        return self.unit.__exit__(*error)

    def close(self):
        self.raw.used = time.monotonic()
        self.store.pool.putconn(self.raw)


def _alive(raw):
    if time.monotonic() - getattr(raw, "used", 0) > IDLE_CHECK:
        ConnectionPool.check_connection(raw)


class Store:
    def __init__(self, url, password=None, schema="gonggang"):
        if not re.fullmatch(r"[a-z_][a-z0-9_]*", schema):
            raise ValueError("bad schema name")
        # 대시보드에서 복사한 주소의 [YOUR-PASSWORD] 자리는 지우고, 따로 받은 비밀번호를 쓴다.
        parts = conninfo.conninfo_to_dict(re.sub(r":\[YOUR[^\]]*\]@", "@", url.strip()))
        if password:
            parts["password"] = password
        self.host, self.schema = parts.get("host", ""), schema
        if not self.host.startswith("/") and self.host not in ("localhost", "127.0.0.1"):
            parts.setdefault("sslmode", "require")
            if parts["sslmode"] in ("disable", "allow", "prefer"):
                parts["sslmode"] = "require"
        parts.setdefault("connect_timeout", 8)
        self.pool = ConnectionPool(
            kwargs={**parts, "autocommit": True, "prepare_threshold": None, "row_factory": _rows},
            connection_class=Connection, min_size=1, max_size=8, timeout=10, max_idle=300, check=_alive, open=True,
        )

    def region(self):
        """Supabase 주소에서 읽은 지역 이름. 예: us-east-1"""
        found = re.search(r"aws-\d+-([a-z0-9-]+)\.pooler\.supabase\.com$", self.host)
        return found[1] if found else ""

    def prepare(self, con):
        con.raw.execute(f"CREATE SCHEMA IF NOT EXISTS {self.schema}")

    def protect(self, con):
        for table in TABLES:
            con.raw.execute(f"ALTER TABLE {self.schema}.{table} ENABLE ROW LEVEL SECURITY")
