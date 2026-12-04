# -*- coding: utf-8 -*-
"""네이버 블로그 트렌드 분석기 백엔드.

- snapshots 테이블에 날짜별 수집 스냅샷(JSON)을 보관한다.
- GET  /api/load                : 저장된 날짜 목록 + 최신 스냅샷
- GET  /api/snapshot?date=...   : 특정 날짜 스냅샷
- POST /api/ingest              : 스냅샷 업서트(정기 수집 루틴이 호출)
"""

import json
import os
import sqlite3
from datetime import datetime, timedelta, timezone

from flask import Flask, jsonify, request

app = Flask(__name__)

KST = timezone(timedelta(hours=9))


def data_dir():
    d = os.environ.get("DATA_DIR") or os.path.join(os.getcwd(), "data")
    os.makedirs(d, exist_ok=True)
    return d


def db_path():
    return os.path.join(data_dir(), "trends.db")


def connect():
    conn = sqlite3.connect(db_path(), timeout=10)
    conn.execute(
        "CREATE TABLE IF NOT EXISTS snapshots ("
        " date TEXT PRIMARY KEY,"
        " payload TEXT NOT NULL,"
        " updated_at TEXT NOT NULL)"
    )
    return conn


def upsert(conn, snap):
    now = datetime.now(KST).isoformat(timespec="seconds")
    conn.execute(
        "INSERT INTO snapshots(date, payload, updated_at) VALUES(?,?,?)"
        " ON CONFLICT(date) DO UPDATE SET payload=excluded.payload,"
        " updated_at=excluded.updated_at",
        (snap["date"], json.dumps(snap, ensure_ascii=False), now),
    )


def init_db():
    conn = connect()
    try:
        n = conn.execute("SELECT COUNT(*) FROM snapshots").fetchone()[0]
        if n == 0:
            from seed_data import SEED
            upsert(conn, SEED)
        conn.commit()
    finally:
        conn.close()


def summarize(snap):
    cats = len(snap.get("search", {}).get("categories", []))
    demo = len(snap.get("search", {}).get("demographics", []))
    return {
        "date": snap.get("date"),
        "label": snap.get("label") or snap.get("date"),
        "collected_at": snap.get("collected_at"),
        "categories": cats,
        "demographics": demo,
        "insights": len(snap.get("insights", [])),
    }


@app.get("/api/load")
def load():
    init_db()
    conn = connect()
    try:
        rows = conn.execute(
            "SELECT payload FROM snapshots ORDER BY date DESC").fetchall()
    finally:
        conn.close()
    snapshots = [json.loads(r[0]) for r in rows]
    if not snapshots:
        return jsonify(ok=False, message="저장된 스냅샷이 없습니다.")
    latest = snapshots[0]
    return jsonify(
        ok=True,
        latest=latest["date"],
        dates=[summarize(s) for s in snapshots],
        snapshot=latest,
    )


@app.get("/api/snapshot")
def snapshot():
    init_db()
    date = (request.args.get("date") or "").strip()
    conn = connect()
    try:
        if date:
            row = conn.execute(
                "SELECT payload FROM snapshots WHERE date=?", (date,)).fetchone()
        else:
            row = conn.execute(
                "SELECT payload FROM snapshots ORDER BY date DESC LIMIT 1").fetchone()
    finally:
        conn.close()
    if not row:
        return jsonify(ok=False, message="해당 날짜의 스냅샷이 없습니다.", date=date), 404
    return jsonify(ok=True, snapshot=json.loads(row[0]))


@app.post("/api/ingest")
def ingest():
    init_db()
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify(ok=False, message="JSON 본문이 필요합니다."), 400
    snap = body.get("snapshot") if isinstance(body.get("snapshot"), dict) else body
    date = str(snap.get("date") or "").strip()
    if len(date) != 10 or date[4] != "-" or date[7] != "-":
        return jsonify(ok=False, message="date는 YYYY-MM-DD 형식이어야 합니다."), 400
    snap["date"] = date
    snap.setdefault("label", date)
    if not isinstance(snap.get("search"), dict):
        return jsonify(ok=False, message="search 데이터가 없습니다."), 400
    conn = connect()
    try:
        upsert(conn, snap)
        conn.commit()
        total = conn.execute("SELECT COUNT(*) FROM snapshots").fetchone()[0]
    finally:
        conn.close()
    return jsonify(ok=True, date=date, stored=total, summary=summarize(snap))
