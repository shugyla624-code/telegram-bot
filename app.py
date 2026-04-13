from flask import Flask, request, render_template, jsonify
import sqlite3
from datetime import datetime

app = Flask(__name__)
DB = "support.db"

# Инициализация базы
def init_db():
    conn = sqlite3.connect(DB)
    cursor = conn.cursor()
    cursor.execute("""CREATE TABLE IF NOT EXISTS clients (
        id INTEGER PRIMARY KEY,
        username TEXT,
        status TEXT,
        last_message TEXT
    )""")
    cursor.execute("""CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        client_id INTEGER,
        text TEXT,
        sender TEXT,
        timestamp DATETIME
    )""")
    cursor.execute("""CREATE TABLE IF NOT EXISTS reviews (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        client_id INTEGER,
        text TEXT,
        timestamp DATETIME
    )""")
    cursor.execute("""CREATE TABLE IF NOT EXISTS complaints (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        client_id INTEGER,
        text TEXT,
        timestamp DATETIME
    )""")
    conn.commit()
    conn.close()

init_db()

# Клиентский чат (Web App)
@app.route("/")
def index():
    return render_template("index.html")

# Админская панель
active_tokens = {}

@app.route("/generate_admin_link")
def generate_admin_link():
    import secrets
    token = secrets.token_urlsafe(16)
    active_tokens[token] = True
    return f"http://127.0.0.1:5000/admin?token={token}"

@app.route("/admin")
def admin():
    token = request.args.get("token")

    if token in active_tokens:
        # удаляем токен сразу после входа (одноразовый)
        del active_tokens[token]
        return render_template("admin.html")

    return "Доступ запрещён!"

# Получить все сообщения клиента
@app.route("/api/messages/<int:client_id>")
def get_messages(client_id):
    conn = sqlite3.connect(DB)
    cursor = conn.cursor()
    cursor.execute("SELECT text, sender, timestamp FROM messages WHERE client_id=? ORDER BY timestamp", (client_id,))
    msgs = cursor.fetchall()
    conn.close()
    return jsonify(msgs)

# Отправить сообщение клиенту (через бота)
@app.route("/api/send_message", methods=["POST"])
def send_message():
    data = request.json
    client_id = data["client_id"]
    text = data["text"]
    # Сохраняем в базу
    conn = sqlite3.connect(DB)
    cursor = conn.cursor()
    cursor.execute("INSERT INTO messages (client_id, text, sender, timestamp) VALUES (?, ?, ?, ?)",
                   (client_id, text, "admin", datetime.now()))
    conn.commit()
    conn.close()
    # TODO: отправка через Telegram Bot API
    return jsonify({"status": "ok"})

# Новый клиент / новое сообщение (от бота)
@app.route("/api/new_message", methods=["POST"])
def new_message():
    data = request.json
    client_id = data["client_id"]
    username = data.get("username")
    text = data["text"]
    # Добавляем клиента, если новый
    conn = sqlite3.connect(DB)
    cursor = conn.cursor()
    cursor.execute("INSERT OR IGNORE INTO clients (id, username, status) VALUES (?, ?, ?)",
                   (client_id, username, "ожидает"))
    # Сохраняем сообщение
    cursor.execute("INSERT INTO messages (client_id, text, sender, timestamp) VALUES (?, ?, ?, ?)",
                   (client_id, text, "client", datetime.now()))
    conn.commit()
    conn.close()
    return jsonify({"status": "ok"})

if __name__ == "__main__":
    app.run(debug=True)