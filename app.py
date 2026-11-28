"""Belmo 演示小站：Flask 留言板 + 访问统计 + 服务器信息。

部署说明：
- Belmo 上新建 Web Service，选这个仓库，Language 选 Python，
  Start Command 填 python app.py。
- 数据存在 SQLite 文件里（data/guestbook.db），服务重启/重建后
  数据可能丢失，演示用没问题，别当正式数据库用。
- /health 是平台健康检查要访问的地址，必须返回 200。
"""
import os
import sqlite3
import sys
from datetime import datetime

from flask import Flask, g, redirect, render_template_string, request, url_for

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.environ.get("DATA_DIR", os.path.join(APP_DIR, "data"))
DB_PATH = os.path.join(DATA_DIR, "guestbook.db")

app = Flask(__name__)


def get_db():
    if "db" not in g:
        os.makedirs(DATA_DIR, exist_ok=True)
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute(
            """CREATE TABLE IF NOT EXISTS messages (
                   id INTEGER PRIMARY KEY AUTOINCREMENT,
                   name TEXT NOT NULL,
                   body TEXT NOT NULL,
                   created_at TEXT NOT NULL
               )"""
        )
        g.db.execute(
            """CREATE TABLE IF NOT EXISTS stats (
                   key TEXT PRIMARY KEY,
                   value INTEGER NOT NULL DEFAULT 0
               )"""
        )
        g.db.commit()
        # 第一次建表时留一条欢迎留言，页面一打开就不空
        count = g.db.execute("SELECT COUNT(*) FROM messages").fetchone()[0]
        if count == 0:
            g.db.execute(
                "INSERT INTO messages (name, body, created_at) VALUES (?, ?, ?)",
                ("站长", "欢迎来到演示小站！在下面留个言试试，提交后马上就能看到。",
                 datetime.now().strftime("%Y-%m-%d %H:%M")),
            )
            g.db.commit()
    return g.db


@app.teardown_appcontext
def close_db(exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def mem_usage_mb():
    try:
        with open("/proc/self/status", encoding="utf-8") as f:
            for line in f:
                if line.startswith("VmRSS:"):
                    return round(int(line.split()[1]) / 1024, 1)
    except OSError:
        pass
    return None


PAGE = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Belmo 演示小站</title>
<style>
  body { margin: 0; background: #0f172a; color: #e2e8f0;
         font-family: -apple-system, "PingFang SC", "Microsoft YaHei", sans-serif; }
  .wrap { max-width: 640px; margin: 0 auto; padding: 32px 16px 64px; }
  h1 { color: #a78bfa; text-align: center; margin: 8px 0 4px; }
  .sub { text-align: center; color: #94a3b8; margin: 0 0 24px; }
  .cards { display: flex; gap: 12px; margin-bottom: 24px; }
  .card { flex: 1; background: #1e293b; border-radius: 12px; padding: 14px;
          text-align: center; }
  .card b { display: block; font-size: 26px; color: #a78bfa; }
  .card span { font-size: 13px; color: #94a3b8; }
  form { background: #1e293b; border-radius: 12px; padding: 16px; margin-bottom: 24px; }
  input, textarea { width: 100%; box-sizing: border-box; background: #0f172a;
    border: 1px solid #334155; color: #e2e8f0; border-radius: 8px;
    padding: 10px; margin-bottom: 10px; font-size: 15px; }
  button { background: #8b5cf6; color: #fff; border: none; border-radius: 8px;
    padding: 10px 20px; font-size: 15px; cursor: pointer; }
  .msg { background: #1e293b; border-radius: 12px; padding: 14px 16px; margin-bottom: 12px; }
  .msg .meta { font-size: 13px; color: #94a3b8; margin-bottom: 6px; }
  .msg .del { float: right; background: none; color: #f87171; padding: 0;
             font-size: 13px; }
  .foot { text-align: center; color: #64748b; font-size: 13px; margin-top: 32px; }
</style>
</head>
<body>
<div class="wrap">
  <h1>🚀 Belmo 演示小站</h1>
  <p class="sub">跑在 Belmo 免费容器里的 Flask 留言板 · 每次打开都是一次真实后端请求</p>
  <div class="cards">
    <div class="card"><b>{{ visits }}</b><span>累计访问</span></div>
    <div class="card"><b>{{ count }}</b><span>留言条数</span></div>
    <div class="card"><b>{{ mem }} MB</b><span>内存占用</span></div>
  </div>
  <form method="post" action="/add">
    <input name="name" maxlength="20" placeholder="你的名字" required>
    <textarea name="body" rows="3" maxlength="200" placeholder="写点什么…" required></textarea>
    <button type="submit">发布留言</button>
  </form>
  {% for m in messages %}
  <div class="msg">
    <form method="post" action="/delete/{{ m.id }}" style="display:inline; background:none; padding:0; margin:0;">
      <button class="del" type="submit">删除</button>
    </form>
    <div class="meta"><b>{{ m.name }}</b> · {{ m.created_at }}</div>
    <div>{{ m.body }}</div>
  </div>
  {% endfor %}
  <p class="foot">服务器时间 {{ now }} · Python {{ py }} · 跑在 Belmo 免费容器上</p>
</div>
</body>
</html>
"""


@app.route("/")
def index():
    db = get_db()
    db.execute("INSERT INTO stats (key, value) VALUES ('visits', 1) "
               "ON CONFLICT(key) DO UPDATE SET value = value + 1")
    db.commit()
    visits = db.execute("SELECT value FROM stats WHERE key='visits'").fetchone()[0]
    messages = db.execute(
        "SELECT * FROM messages ORDER BY id DESC").fetchall()
    return render_template_string(
        PAGE,
        visits=visits,
        count=len(messages),
        messages=messages,
        mem=mem_usage_mb() or "—",
        now=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        py=sys.version.split()[0],
    )


@app.route("/add", methods=["POST"])
def add():
    name = (request.form.get("name") or "匿名").strip()[:20]
    body = (request.form.get("body") or "").strip()[:200]
    if body:
        db = get_db()
        db.execute(
            "INSERT INTO messages (name, body, created_at) VALUES (?, ?, ?)",
            (name, body, datetime.now().strftime("%Y-%m-%d %H:%M")),
        )
        db.commit()
    return redirect(url_for("index"))


@app.route("/delete/<int:mid>", methods=["POST"])
def delete(mid):
    db = get_db()
    db.execute("DELETE FROM messages WHERE id = ?", (mid,))
    db.commit()
    return redirect(url_for("index"))


@app.route("/health")
def health():
    return "ok", 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port)
