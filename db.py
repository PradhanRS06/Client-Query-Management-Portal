import os
import sqlite3
from typing import Optional, List, Tuple, Dict, Any
import pandas as pd
from datetime import datetime
from contextlib import contextmanager

DB_PATH = os.getenv("SQLITE_PATH", "app.db")

# ---------------------------------------------------------
# DATABASE CONNECTION HANDLER
# ---------------------------------------------------------

@contextmanager

def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()

# ---------------------------------------------------------
# CHECK IF TABLE IS EMPTY (USED TO PREVENT RELOADING CSV)
# ---------------------------------------------------------

def _queries_table_empty() -> bool:
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='queries'")
        if not cur.fetchone():
            return True
        cur.execute("SELECT COUNT(*) FROM queries")
        cnt = cur.fetchone()[0]
        return cnt == 0
    
# ---------------------------------------------------------
# INITIALIZE DATABASE + OPTIONAL CSV LOAD
# ---------------------------------------------------------

def init_db(load_demo_csv: Optional[str] = None):
    # Create tables if missing
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                username TEXT PRIMARY KEY,
                hashed_password TEXT NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('Client','Support'))
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS queries (
                query_id INTEGER PRIMARY KEY AUTOINCREMENT,
                mail_id TEXT,
                mobile_number TEXT,
                query_heading TEXT,
                query_description TEXT,
                status TEXT CHECK (status IN ('Open','Closed')) NOT NULL DEFAULT 'Open',
                query_created_time TEXT NOT NULL,
                query_closed_time TEXT
            )
            """
        )
    # Only load demo CSV if table is empty and a CSV path was provided
    if load_demo_csv and _queries_table_empty():
        df = pd.read_csv(load_demo_csv)
        df.columns = [c.strip() for c in df.columns]
        if "query_created_time" in df.columns:
            df["query_created_time"] = pd.to_datetime(df["query_created_time"], errors="coerce").dt.strftime("%Y-%m-%d %H:%M:%S")
        if "query_closed_time" in df.columns:
            df["query_closed_time"] = pd.to_datetime(df["query_closed_time"], errors="coerce").dt.strftime("%Y-%m-%d %H:%M:%S")
        if "status" in df.columns:
            df["status"] = df["status"].fillna("Open")
        with get_conn() as conn:
            cur = conn.cursor()
            for _, r in df.iterrows():
                raw_id = r.get("query_id")
                qid = None
                if pd.notna(raw_id):
                    s = str(raw_id).strip()
                    if s.isdigit():
                        try:
                            qid = int(s)
                        except Exception:
                            qid = None
                cur.execute(
                    """
                    INSERT OR REPLACE INTO queries
                    (query_id, mail_id, mobile_number, query_heading, query_description, status, query_created_time, query_closed_time)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        qid,
                        r.get("mail_id"),
                        r.get("mobile_number"),
                        r.get("query_heading"),
                        r.get("query_description"),
                        r.get("status") if r.get("status") in ("Open","Closed") else "Open",
                        r.get("query_created_time") or datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        r.get("query_closed_time") if pd.notna(r.get("query_closed_time")) else None,
                    )
                )

# ---------------------------------------------------------
# USER AUTHENTICATION FUNCTIONS
# ---------------------------------------------------------

def create_user(username: str, hashed_password: str, role: str) -> bool:
    try:
        with get_conn() as conn:
            conn.execute(
                "INSERT INTO users (username, hashed_password, role) VALUES (?,?,?)",
                (username, hashed_password, role),
            )
        return True
    except Exception:
        return False

def authenticate(username: str, hashed_password: str) -> Optional[Tuple[str,str]]:
    with get_conn() as conn:
        cur = conn.execute(
            "SELECT username, role FROM users WHERE username=? AND hashed_password=?",
            (username, hashed_password),
        )
        row = cur.fetchone()
        if row:
            return (row["username"], row["role"])
    return None

# ---------------------------------------------------------
# QUERY INSERTION (CLIENT)
# ---------------------------------------------------------

def insert_query(mail_id: str, mobile_number: str, heading: str, desc: str) -> int:
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO queries (mail_id, mobile_number, query_heading, query_description, status, query_created_time)
            VALUES (?,?,?,?, 'Open', ?)
            """,
            (mail_id, mobile_number, heading, desc, now),
        )
        return cur.lastrowid

def close_query(query_id: int) -> bool:
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("UPDATE queries SET status='Closed', query_closed_time=? WHERE query_id=?", (now, query_id))
        return cur.rowcount > 0
    
# ---------------------------------------------------------
# LIST / SEARCH QUERIES (CLIENT + SUPPORT)
# ---------------------------------------------------------

def list_queries(status: Optional[str]=None, search: Optional[str]=None) -> List[Dict[str,Any]]:
    sql = "SELECT * FROM queries"
    params = []
    conds = []
    if status in ("Open","Closed"):
        conds.append("status=?")
        params.append(status)
    if search:
        conds.append("(LOWER(query_heading) LIKE ? OR LOWER(query_description) LIKE ?)")
        params.extend([f"%{search.lower()}%", f"%{search.lower()}%"])
    if conds:
        sql += " WHERE " + " AND ".join(conds)
    sql += " ORDER BY query_created_time DESC"
    with get_conn() as conn:
        cur = conn.execute(sql, params)
        return [dict(r) for r in cur.fetchall()]
    
# ---------------------------------------------------------
# METRICS (SUPPORT DASHBOARD)
# ---------------------------------------------------------

def metrics() -> Dict[str, Any]:
    with get_conn() as conn:
        cur = conn.cursor()
        total = cur.execute("SELECT COUNT(*) FROM queries").fetchone()[0]
        open_cnt = cur.execute("SELECT COUNT(*) FROM queries WHERE status='Open'").fetchone()[0]
        closed_cnt = total - open_cnt
        cur.execute("""
            SELECT AVG((julianday(query_closed_time) - julianday(query_created_time)) * 24.0) AS avg_hours
            FROM queries WHERE status='Closed' AND query_closed_time IS NOT NULL
        """)
        avg_hours_row = cur.fetchone()
        avg_hours = avg_hours_row[0] if avg_hours_row and avg_hours_row[0] is not None else None
        top = conn.execute("""
            SELECT query_heading, COUNT(*) as c FROM queries
            GROUP BY query_heading ORDER BY c DESC LIMIT 5
        """).fetchall()
        top5 = [(r[0], r[1]) for r in top]
    return {"total": total, "open": open_cnt, "closed": closed_cnt, "avg_resolution_hours": avg_hours, "top_query_headings": top5}
