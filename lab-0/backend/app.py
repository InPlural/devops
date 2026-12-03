import os
import time
from contextlib import closing

import psycopg2
from dotenv import load_dotenv
from flask import Flask, jsonify, request
from flask_cors import CORS
from psycopg2.extras import RealDictCursor

load_dotenv()

app = Flask(__name__)
CORS(app)
app.json.ensure_ascii = False

INSTANCE_ID = os.getenv("INSTANCE_ID", "backend-1")


def get_conn():
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("DB_NAME", "labdb"),
        user=os.getenv("DB_USER", "labuser"),
        password=os.getenv("DB_PASSWORD", "labpass"),
        connect_timeout=3,
    )


def init_db(retries=15):
    for _ in range(retries):
        try:
            with closing(get_conn()) as conn, conn, conn.cursor() as cur:
                cur.execute(
                    """CREATE TABLE IF NOT EXISTS notes (
                           id SERIAL PRIMARY KEY,
                           text TEXT NOT NULL,
                           created_at TIMESTAMPTZ NOT NULL DEFAULT now())"""
                )
            return
        except psycopg2.Error as e:
            print(f"БД недоступна, повтор через 2 с: {e}", flush=True)
            time.sleep(2)
    raise RuntimeError("Не удалось подключиться к БД")


@app.after_request
def add_instance_header(resp):
    resp.headers["X-Backend-Instance"] = INSTANCE_ID
    return resp


@app.errorhandler(psycopg2.Error)
def db_error(_):
    return jsonify(error="database unavailable", instance=INSTANCE_ID), 503


@app.get("/api/health")
def health():
    with closing(get_conn()) as conn, conn.cursor() as cur:
        cur.execute("SELECT 1")
    return jsonify(status="ok", instance=INSTANCE_ID)


@app.get("/api/notes")
def list_notes():
    with closing(get_conn()) as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute("SELECT id, text, created_at FROM notes ORDER BY id DESC LIMIT 50")
        rows = cur.fetchall()
    for r in rows:
        r["created_at"] = r["created_at"].isoformat()
    return jsonify(instance=INSTANCE_ID, notes=rows)


@app.post("/api/notes")
def add_note():
    data = request.get_json(silent=True) or {}
    text = str(data.get("text", "")).strip()
    if not text or len(text) > 500:
        return jsonify(error="text must be 1..500 chars"), 400
    with closing(get_conn()) as conn, conn, conn.cursor() as cur:
        cur.execute("INSERT INTO notes (text) VALUES (%s) RETURNING id", (text,))
        note_id = cur.fetchone()[0]
    return jsonify(id=note_id, instance=INSTANCE_ID), 201


if __name__ == "__main__":
    init_db()
    app.run(host=os.getenv("HOST", "0.0.0.0"), port=int(os.getenv("PORT", "5000")))
