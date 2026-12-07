"""Hakka Glimmer - Flask application and JSON API."""
from __future__ import annotations

import os
import random
import sqlite3
from datetime import date
from typing import Any

import requests
from flask import Flask, jsonify, render_template, request
from flask_cors import CORS

from database import get_db, init_db

app = Flask(__name__)
app.config["JSON_AS_ASCII"] = False
CORS(app)
init_db()


def error(message: str, status: int = 400):
    return jsonify({"error": message}), status


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/health")
def health():
    return jsonify({"status": "ok", "app": "Hakka Glimmer"})


@app.get("/api/lessons")
def lessons():
    accent = request.args.get("accent", "sixian")
    if accent not in ("sixian", "hailu"):
        return error("accent must be sixian or hailu")
    conn = get_db()
    rows = conn.execute("SELECT * FROM lessons ORDER BY id").fetchall()
    conn.close()
    result = []
    for row in rows:
        item = dict(row)
        item["phrases"] = __import__("json").loads(item["phrases_json"])
        item["quiz"] = __import__("json").loads(item["quiz_json"])
        item.pop("phrases_json", None)
        item.pop("quiz_json", None)
        result.append(item)
    return jsonify({"accent": accent, "lessons": result})


@app.get("/api/wall")
def get_wall():
    conn = get_db()
    posts = conn.execute("SELECT * FROM posts ORDER BY pinned DESC, created_at DESC, id DESC").fetchall()
    conn.close()
    return jsonify({"posts": [dict(p) for p in posts]})


@app.post("/api/wall")
def create_post():
    data = request.get_json(silent=True) or {}
    content = str(data.get("content", "")).strip()
    if not content or len(content) > 280:
        return error("貼文需為 1–280 個字")
    author = str(data.get("author", "微光旅人")).strip()[:30] or "微光旅人"
    conn = get_db()
    cur = conn.execute("INSERT INTO posts (author, category, title, content, emoji, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                       (author, "學習打卡", "今天的客語微光", content, "✨", date.today().isoformat()))
    conn.commit()
    post = dict(conn.execute("SELECT * FROM posts WHERE id = ?", (cur.lastrowid,)).fetchone())
    conn.close()
    return jsonify({"post": post}), 201


@app.delete("/api/wall/<int:post_id>")
def delete_post(post_id: int):
    conn = get_db()
    cur = conn.execute("DELETE FROM posts WHERE id = ?", (post_id,))
    conn.commit()
    conn.close()
    return ("", 204) if cur.rowcount else error("找不到這則貼文", 404)


@app.get("/api/checkins")
def get_checkins():
    conn = get_db()
    rows = conn.execute("SELECT checkin_date, note FROM checkins ORDER BY checkin_date DESC LIMIT 60").fetchall()
    conn.close()
    dates = [r["checkin_date"] for r in rows]
    streak = 0
    cursor = date.today()
    if dates and dates[0] != cursor.isoformat():
        from datetime import timedelta
        cursor -= timedelta(days=1)
    date_set = set(dates)
    from datetime import timedelta
    while cursor.isoformat() in date_set:
        streak += 1
        cursor -= timedelta(days=1)
    return jsonify({"streak": streak, "dates": dates, "checkins": [dict(r) for r in rows]})


@app.post("/api/checkins")
def checkin():
    data = request.get_json(silent=True) or {}
    note = str(data.get("note", "完成今天的 5 分鐘客語練習 ✨")).strip()[:120]
    today = date.today().isoformat()
    conn = get_db()
    conn.execute("INSERT OR IGNORE INTO checkins (checkin_date, note) VALUES (?, ?)", (today, note))
    conn.commit()
    conn.close()
    return jsonify({"message": "打卡成功", "date": today, "streak": get_checkins().json["streak"]})


def call_gohakka_asr(audio_base64: str, accent: str) -> dict[str, Any]:
    """Optional ASR adapter. Configure GOHAKKA_API_URL and GOHAKKA_API_TOKEN.

    Expected API contract: POST JSON {audio_base64, accent} with Bearer token;
    response JSON should contain transcript and optionally confidence.
    Replace this adapter's payload mapping to match your GoHakka account API.
    """
    url = os.getenv("GOHAKKA_API_URL")
    token = os.getenv("GOHAKKA_API_TOKEN")
    if not url or not token:
        return {"transcript": "𠊎想愛一杯咖啡，謝謝。", "confidence": 0.91, "mode": "demo"}
    response = requests.post(url, json={"audio_base64": audio_base64, "accent": accent},
                             headers={"Authorization": f"Bearer {token}"}, timeout=20)
    response.raise_for_status()
    result = response.json()
    return {"transcript": result.get("transcript", ""), "confidence": result.get("confidence"), "mode": "api"}


def coach_reply(message: str, role: str, accent: str) -> dict[str, Any]:
    """Gemini REST adapter; keyless path returns a warm, local demo response."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        hints = ["這句講得真自然！試試把句尾放輕一點，聽起來會更親切。",
                 "你已經把意思說清楚了。可以把「想愛」再慢慢練一次，不用急。",
                 "做得好！今天先記住這個說法，下一次通勤再多練一遍就好。"]
        return {"reply": random.choice(hints), "suggestion": "慢慢講、講得出來就很棒。", "mode": "demo"}
    prompt = (f"你是親切、零壓力的台灣客家{role}，使用{accent}。針對學習者說的「{message[:300]}」，"
              "用繁體中文給一句簡短鼓勵與一個具體詞彙或發音建議，不嘲笑、不評分。")
    response = requests.post(
        "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent",
        params={"key": api_key}, json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=20)
    response.raise_for_status()
    text = response.json()["candidates"][0]["content"]["parts"][0]["text"]
    return {"reply": text, "suggestion": "挑一個喜歡的詞，再說一次就很好。", "mode": "api"}


@app.post("/api/coach")
def coach():
    data = request.get_json(silent=True) or {}
    role = data.get("role", "長輩")
    accent = data.get("accent", "四縣腔")
    message = str(data.get("message", "")).strip()
    audio = data.get("audio_base64")
    if role not in ("長輩", "同事"):
        return error("role must be 長輩 or 同事")
    if accent not in ("四縣腔", "海陸腔"):
        return error("accent must be 四縣腔 or 海陸腔")
    if not message and not audio:
        return error("請輸入一句話或錄一段語音")
    asr = call_gohakka_asr(audio, accent) if audio else None
    spoken = message or asr["transcript"]
    try:
        response = coach_reply(spoken, role, accent)
    except (requests.RequestException, KeyError, ValueError) as exc:
        app.logger.warning("Coach provider failed; using demo: %s", exc)
        response = coach_reply(spoken, role, accent) if not os.getenv("GEMINI_API_KEY") else {
            "reply": "剛剛連線有點不穩，不過你願意開口已經很棒了！我們再試一次。",
            "suggestion": "慢慢講就好。", "mode": "fallback"}
    return jsonify({"user_text": spoken, "asr": asr, **response})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=os.getenv("FLASK_DEBUG") == "1")
