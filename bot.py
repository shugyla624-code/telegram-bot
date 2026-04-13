import telebot
from telebot import types
import requests

TOKEN = "8751175621:AAEKFg2krxNidJk_UEPgkOR0IW7Ne1UcB6w"
bot = telebot.TeleBot(TOKEN)

ADMIN_ID = 5168878694
WEB_APP_URL = "https://127.0.0.1:5000"  # сюда будет ссылка на сайт Web App

# Автоответы
auto_responses = {
    "Привет": "Привет! Чем могу помочь?",
    "Как работает бот?": "Бот соединяет тебя с админом и отвечает на стандартные вопросы.",
    "Жалоба": "Опишите проблему, и админ свяжется с вами.",
    "Отзыв": "Напишите ваш отзыв, он будет сохранен.",
    "Подписаться": "Нажми сюда, чтобы подписаться на канал: https://t.me/StiveCreator"
}

# Правила
rules_text = """
Добро пожаловать! Перед началом чата ознакомьтесь с правилами:
1. Не оскорблять админов.
2. Не флудить.
3. Следовать инструкциям.
"""

# Кнопка Web App
def web_app_markup():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add(types.KeyboardButton("Открыть чат с админом", web_app=types.WebAppInfo(url=WEB_APP_URL)))
    return markup

# /start
@bot.message_handler(commands=['start'])
def start_message(message):
    bot.send_message(message.chat.id, rules_text)
    bot.send_message(message.chat.id, "Выберите команду или откройте чат:", reply_markup=web_app_markup())

@bot.message_handler(commands=['adminlink'])
def send_admin_link(message):
    if message.from_user.id != ADMIN_ID:
        bot.send_message(message.chat.id, "Нет доступа.")
        return

    resp = requests.get("http://127.0.0.1:5000/generate_admin_link")
    link = resp.text

    bot.send_message(ADMIN_ID, f"Твоя временная ссылка:\n{link}\n(одноразовая!)")
    
# Сообщение от клиента
@bot.message_handler(func=lambda m: True)
def handle_client_message(message):
    text = message.text
    client_id = message.from_user.id
    username = message.from_user.username

    # Автоответ
    if text in auto_responses:
        bot.send_message(client_id, auto_responses[text])
    else:
        bot.send_message(client_id, "Админ скоро ответит. Опишите вашу проблему.")

    # Отправка на backend сайта
    requests.post("http://127.0.0.1:5000/api/new_message", json={
        "client_id": client_id,
        "username": username,
        "text": text
    })

# Команда для админа: список клиентов
@bot.message_handler(commands=['clients'])
def clients_list(message):
    if message.from_user.id != ADMIN_ID:
        bot.send_message(message.chat.id, "Нет доступа.")
        return

    # Получаем список клиентов
    resp = requests.get("http://127.0.0.1:5000/api/clients")
    clients = resp.json()
    text = "Список клиентов:\n"
    for c in clients:
        text += f"ID: {c['id']}, @{c['username']}, статус: {c['status']}\n"
    bot.send_message(message.chat.id, text)

# Команда для админа: написать клиенту напрямую
@bot.message_handler(commands=['msg'])
def send_client(message):
    if message.from_user.id != ADMIN_ID:
        bot.send_message(message.chat.id, "Нет доступа.")
        return

    try:
        _, client_id, *msg = message.text.split()
        msg_text = " ".join(msg)
        client_id = int(client_id)

        # Отправляем через Telegram
        bot.send_message(client_id, msg_text)

        # Сохраняем на backend
        requests.post("http://127.0.0.1:5000/api/send_message", json={
            "client_id": client_id,
            "text": msg_text
        })
    except Exception as e:
        bot.send_message(message.chat.id, f"Ошибка: {e}\nИспользуй /msg ID сообщение")

bot.infinity_polling()