"""SQLite storage and idempotent demo data setup."""
import json
import os
import sqlite3

DB_PATH = os.getenv("DATABASE_PATH", os.path.join(os.path.dirname(__file__), "hakka_glimmer.db"))

LESSONS = [
    ("台北買咖啡", "通勤路上的暖心點單", "☕", 5, [
        {"hakka": "𠊎想愛一杯拿鐵。", "hailu": "𠊎想愛一杯拿鐵。", "mandarin": "我想要一杯拿鐵。", "romanization": "Ngaiˇ xiongˊ oiˇ idˋ buiˊ naˇ thiedˋ.", "audio": "我要一杯拿鐵"},
        {"hakka": "請問有燕麥奶無？", "hailu": "請問有燕麥奶無？", "mandarin": "請問有燕麥奶嗎？", "romanization": "Qinˋ munˋ iuˊ ienˋ magˋ naiˇ moˇ?", "audio": "請問有燕麥奶嗎"},
        {"hakka": "恁仔細，祝你一日順序！", "hailu": "恁仔細，祝你一日順序！", "mandarin": "謝謝，祝你今天順利！", "romanization": "Anˋ ziiˋ seˊ, zhuˋ ngiˇ idˋ ngidˋ sunˋ xi!", "audio": "謝謝祝你今天順利"}], [
        {"question": "「𠊎想愛一杯拿鐵」是什麼意思？", "options": ["我想要一杯拿鐵", "我要回家", "今天下雨了"], "answer": 0},
        {"question": "點單後想說謝謝，可以說哪一句？", "options": ["𠊎肚屎枵", "恁仔細", "天時恁好"], "answer": 1}]),
    ("下班聊美食", "跟同事分享今晚的口袋名單", "🍜", 5, [
        {"hakka": "你暗晡想食麼个？", "hailu": "你暗晡想食麼个？", "mandarin": "你今晚想吃什麼？", "romanization": "Ngiˇ amˋ buˊ xiongˊ siidˋ maˇ gaiˋ?", "audio": "你今晚想吃什麼"},
        {"hakka": "這間店个客家粄條當好食。", "hailu": "這間店个客家粄條蓋好食。", "mandarin": "這家店的客家粄條很好吃。", "romanization": "Liaˋ gienˊ diamˊ geˊ Hagˋ gaˊ banˋ tiauˇ dongˊ hoˋ siidˋ.", "audio": "這家店的客家粄條很好吃"},
        {"hakka": "下擺換你帶路喔！", "hailu": "下擺換你帶路喔！", "mandarin": "下次換你帶路喔！", "romanization": "Haˊ baiˋ van ngiˇ dai luˊ o!", "audio": "下次換你帶路喔"}], [
        {"question": "「暗晡」是什麼時間？", "options": ["早上", "中午", "晚上"], "answer": 2},
        {"question": "「當好食」是在稱讚什麼？", "options": ["很好吃", "很遠", "很便宜"], "answer": 0}]),
    ("週末回老家", "帶著城市近況回家坐尞", "🏡", 5, [
        {"hakka": "這禮拜𠊎會轉屋下。", "hailu": "這禮拜𠊎會轉屋下。", "mandarin": "這週我會回家。", "romanization": "Liaˋ liˊ baiˋ ngaiˇ voiˊ zhonˋ vugˋ haˊ.", "audio": "這禮拜我會回家"},
        {"hakka": "臺北个生活當鬧熱。", "hailu": "臺北个生活蓋鬧熱。", "mandarin": "台北的生活很熱鬧。", "romanization": "Toiˇ bedˋ geˊ sangˊ fadˋ dongˊ nauˊ ngiedˋ.", "audio": "台北的生活很熱鬧"},
        {"hakka": "轉來共𠊎講講你个生活。", "hailu": "轉來摎𠊎講講你个生活。", "mandarin": "回來跟我聊聊你的生活。", "romanization": "Zhonˋ loiˇ gung ngaiˇ gongˋ gongˋ ngiˇ geˊ sangˊ fadˋ.", "audio": "回來跟我聊聊你的生活"}], [
        {"question": "「轉屋下」的意思是？", "options": ["回家", "上班", "去旅行"], "answer": 0},
        {"question": "「鬧熱」形容什麼？", "options": ["安靜", "熱鬧", "寒冷"], "answer": 1}]),
]

POSTS = [
    ("Mina・台北上班族", "音樂拾光", "通勤歌單新發現", "捷運上聽到一首融合客語和 city pop 的歌，突然覺得回家的路很近。推薦大家找找這週的客語獨立音樂新聲！", "🎧", "2026-12-06"),
    ("阿凱的週末廚房", "巷口食堂", "中山區的客家味", "下班後找到一間很舒服的客家小館，薑絲大腸配白飯太療癒。老闆還教我一句新的海陸腔說法。", "🍲", "2026-12-05"),
    ("Yuki", "微光打卡", "五分鐘也算數", "今天在咖啡店練了三句點單客語。說得慢沒關係，願意開口就是進步。大家今天也辛苦了！", "✨", "2026-12-04"),
    ("城市客語散步", "週末提案", "帶家人去逛市集", "週末去大稻埕散步，看到好多新世代品牌把花布做成日常穿搭。文化在生活裡，真的很美。", "🌿", "2026-12-03"),
]

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    os.makedirs(os.path.dirname(os.path.abspath(DB_PATH)), exist_ok=True)
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS lessons (
            id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, subtitle TEXT NOT NULL,
            emoji TEXT NOT NULL, duration INTEGER NOT NULL, phrases_json TEXT NOT NULL, quiz_json TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT, author TEXT NOT NULL, category TEXT NOT NULL,
            title TEXT NOT NULL, content TEXT NOT NULL, emoji TEXT NOT NULL,
            created_at TEXT NOT NULL, pinned INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS checkins (
            id INTEGER PRIMARY KEY AUTOINCREMENT, checkin_date TEXT NOT NULL UNIQUE, note TEXT NOT NULL
        );
    """)
    if conn.execute("SELECT COUNT(*) FROM lessons").fetchone()[0] == 0:
        conn.executemany("INSERT INTO lessons (title, subtitle, emoji, duration, phrases_json, quiz_json) VALUES (?, ?, ?, ?, ?, ?)",
                         [(t, s, e, d, json.dumps(p, ensure_ascii=False), json.dumps(q, ensure_ascii=False)) for t, s, e, d, p, q in LESSONS])
    if conn.execute("SELECT COUNT(*) FROM posts").fetchone()[0] == 0:
        conn.executemany("INSERT INTO posts (author, category, title, content, emoji, created_at, pinned) VALUES (?, ?, ?, ?, ?, ?, 0)", POSTS)
    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    print(f"Initialized {DB_PATH}")
