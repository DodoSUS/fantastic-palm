import telebot
import json
import os

bot = telebot.TeleBot('8393472737:AAHoK6_1GYLrZrC4NuoQKVFzDVzuvbRjGvY')
DATA_FILE = 'books_dat.json'


def load_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return {'users': {}, 'books': []}
    return {'users': {}, 'books': []}


def save_data(data):
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

@bot.message_handler(commands=['start'])
def start(message):
    data = load_data()
    user_id = str(message.from_user.id)

    if user_id in data['users']:
        show_menu(message)
    else:
        msg = bot.send_message(
            message.chat.id,
            "📚 *Добро пожаловать в книгообмен Инженерного лицея!*\n\n"
            "Введи свои данные:\n"
            "*Имя Фамилия Класс*\n\n"
            "Пример: *Иван Иванов 9А*",
            parse_mode='Markdown'
        )
        bot.register_next_step_handler(msg, process_name)


def process_name(message):
    try:
        parts = message.text.split()
        if len(parts) < 3:
            bot.send_message(
                message.chat.id,
                "❌ Нужно ввести: *Имя Фамилия Класс*\n\nПопробуй снова /start",
                parse_mode='Markdown'
            )
            return
        user_data = {
            'name': parts[0],
            'surname': parts[1],
            'grade': ' '.join(parts[2:])
        }

        msg = bot.send_message(
            message.chat.id,
            "📱 Теперь введи свой *username в Telegram* (без @):\n\n"
            "Пример: *ivan_ivanov*\n\n"
            "Это нужно чтобы другие ученики могли с тобой связаться",
            parse_mode='Markdown'
        )
        bot.register_next_step_handler(msg, process_username, user_data)

    except Exception as e:
        bot.send_message(message.chat.id, "❌ Ошибка! Попробуй снова /start")


def process_username(message, user_data):
    try:
        username = message.text.strip()

        if not username or ' ' in username:
            bot.send_message(
                message.chat.id,
                "❌ Username не должен содержать пробелы!\n\n"
                "Введи еще раз (только буквы, цифры и нижние подчеркивания):",
                parse_mode='Markdown'
            )
            bot.register_next_step_handler(message, process_username, user_data)
            return

        if not username.startswith('@'):
            username = '@' + username

        data = load_data()
        user_id = str(message.from_user.id)

        data['users'][user_id] = {
            'name': user_data['name'],
            'surname': user_data['surname'],
            'grade': user_data['grade'],
            'username': username
        }
        save_data(data)

        bot.send_message(
            message.chat.id,
            f"✅ *Регистрация завершена!*\n\n"
            f"👤 *Имя:* {user_data['name']} {user_data['surname']}\n"
            f"🏫 *Класс:* {user_data['grade']}\n"
            f"📱 *Username:* {username}",
            parse_mode='Markdown'
        )
        show_menu(message)

    except Exception as e:
        bot.send_message(message.chat.id, "❌ Ошибка! Попробуй снова /start")


def show_menu(message):
    from telebot import types
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    btn1 = types.KeyboardButton('📖 Добавить книгу')
    btn2 = types.KeyboardButton('🔍 Посмотреть книги')
    btn3 = types.KeyboardButton('👤 Мои книги')
    btn4 = types.KeyboardButton('❌ Удалить книгу')
    markup.add(btn1, btn2, btn3, btn4)

    bot.send_message(message.chat.id, "📚 *Главное меню*", reply_markup=markup, parse_mode='Markdown')

@bot.message_handler(func=lambda message: message.text == '📖 Добавить книгу')
def add_book(message):
    data = load_data()
    user_id = str(message.from_user.id)

    if user_id not in data['users']:
        bot.send_message(message.chat.id, "❌ Сначала зарегистрируйся через /start")
        return

    msg = bot.send_message(message.chat.id, "📸 Пришли *фотографию книги*", parse_mode='Markdown')
    bot.register_next_step_handler(msg, get_book_photo)


def get_book_photo(message):
    if message.photo:
        photo_id = message.photo[-1].file_id
        msg = bot.send_message(
            message.chat.id,
            "📖 Теперь опиши книгу:\n\n"
            "*Формат:*\n"
            "Название книги\n"
            "Автор\n"
            "Краткое описание",
            parse_mode='Markdown'
        )
        bot.register_next_step_handler(msg, get_book_description, photo_id)
    else:
        bot.send_message(message.chat.id, "❌ Нужно отправить фотографию!")
        show_menu(message)


def get_book_description(message, photo_id):
    try:
        data = load_data()
        user_id = str(message.from_user.id)
        user = data['users'][user_id]

        book = {
            'owner_id': user_id,
            'owner_name': f"{user['name']} {user['surname']}",
            'owner_grade': user['grade'],
            'owner_username': user['username'],
            'photo_id': photo_id,
            'description': message.text,
            'book_id': len(data['books']) + 1
        }

        data['books'].append(book)
        save_data(data)

        bot.send_message(message.chat.id, "✅ *Книга успешно добавлена!*", parse_mode='Markdown')
        show_menu(message)

    except Exception as e:
        bot.send_message(message.chat.id, "❌ Ошибка при добавлении книги!")
        show_menu(message)

@bot.message_handler(func=lambda message: message.text == '🔍 Посмотреть книги')
def show_books(message):
    data = load_data()
    if not data['books']:
        bot.send_message(message.chat.id, "📚 Пока нет доступных книг.")
        return

    show_book(message, 0)


def show_book(message, index):
    from telebot import types
    data = load_data()
    books = data['books']

    if index >= len(books):
        bot.send_message(message.chat.id, "📚 Это все доступные книги!")
        return

    book = books[index]

    markup = types.InlineKeyboardMarkup()
    contact_btn = types.InlineKeyboardButton(
        f'💬 Написать {book["owner_name"]}',
        url=f'https://t.me/{book["owner_username"][1:]}'
    )
    markup.add(contact_btn)

    nav_buttons = []
    if index > 0:
        nav_buttons.append(types.InlineKeyboardButton('⬅️ Назад', callback_data=f'prev_{index}'))
    if index < len(books) - 1:
        nav_buttons.append(types.InlineKeyboardButton('Вперед ➡️', callback_data=f'next_{index}'))

    if nav_buttons:
        markup.add(*nav_buttons)

    caption = f"📖 *Книга {index + 1} из {len(books)}*\n\n{book['description']}\n\n👤 *Владелец:* {book['owner_name']}\n🏫 *Класс:* {book['owner_grade']}\n💬 *Связь:* {book['owner_username']}"

    bot.send_photo(
        message.chat.id,
        book['photo_id'],
        caption=caption,
        reply_markup=markup,
        parse_mode='Markdown'
    )


@bot.message_handler(func=lambda message: message.text == '👤 Мои книги')
def my_books(message):
    data = load_data()
    user_id = str(message.from_user.id)
    user_books = [b for b in data['books'] if b['owner_id'] == user_id]

    if not user_books:
        bot.send_message(message.chat.id, "📚 У тебя пока нет добавленных книг.")
        return

    bot.send_message(message.chat.id, f"📚 *Твои книги ({len(user_books)} шт.):*", parse_mode='Markdown')
    for i, book in enumerate(user_books, 1):
        caption = f"*Книга {i}:*\n{book['description']}"
        bot.send_photo(message.chat.id, book['photo_id'], caption=caption, parse_mode='Markdown')

@bot.message_handler(func=lambda message: message.text == '❌ Удалить книгу')
def delete_books_menu(message):
    data = load_data()
    user_id = str(message.from_user.id)
    user_books = [b for b in data['books'] if b['owner_id'] == user_id]

    if not user_books:
        bot.send_message(message.chat.id, "❌ У тебя нет книг для удаления")
        return

    show_my_book_for_deletion(message, user_books, 0)


def show_my_book_for_deletion(message, user_books, index):
    from telebot import types

    if index >= len(user_books):
        bot.send_message(message.chat.id, "✅ Это все твои книги!")
        show_menu(message)
        return

    book = user_books[index]

    markup = types.InlineKeyboardMarkup()

    delete_btn = types.InlineKeyboardButton('🗑️ УДАЛИТЬ эту книгу', callback_data=f'delete_{book["book_id"]}')
    markup.add(delete_btn)

    nav_buttons = []
    if index > 0:
        nav_buttons.append(types.InlineKeyboardButton('⬅️ Назад', callback_data=f'del_prev_{index}'))
    if index < len(user_books) - 1:
        nav_buttons.append(types.InlineKeyboardButton('Вперед ➡️', callback_data=f'del_next_{index}'))

    if nav_buttons:
        markup.add(*nav_buttons)

    caption = f"📖 *Твоя книга {index + 1} из {len(user_books)}*\n\n{book['description']}\n\n⚠️ Нажми 'УДАЛИТЬ' чтобы убрать книгу из обмена"

    bot.send_photo(message.chat.id, book['photo_id'], caption=caption, reply_markup=markup, parse_mode='Markdown')

def delete_book(book_id, user_id):
    data = load_data()

    for book in data['books']:
        if book['book_id'] == book_id and book['owner_id'] == user_id:
            data['books'] = [book for book in data['books'] if book['book_id'] != book_id]
            save_data(data)
            return True
    return False


@bot.callback_query_handler(func=lambda call: True)
def handle_callback(call):
    if call.data.startswith('prev_') or call.data.startswith('next_'):
        index = int(call.data.split('_')[1])
        new_index = index - 1 if call.data.startswith('prev_') else index + 1
        bot.delete_message(call.message.chat.id, call.message.message_id)
        show_book(call.message, new_index)

    elif call.data.startswith('del_prev_') or call.data.startswith('del_next_'):
        index = int(call.data.split('_')[2])
        new_index = index - 1 if call.data.startswith('del_prev_') else index + 1

        data = load_data()
        user_id = str(call.from_user.id)
        user_books = [b for b in data['books'] if b['owner_id'] == user_id]

        bot.delete_message(call.message.chat.id, call.message.message_id)
        show_my_book_for_deletion(call.message, user_books, new_index)

    elif call.data.startswith('delete_'):
        book_id = int(call.data.split('_')[1])
        user_id = str(call.from_user.id)

        if delete_book(book_id, user_id):
            bot.answer_callback_query(call.id, "✅ Книга удалена!")
            bot.delete_message(call.message.chat.id, call.message.message_id)

            data = load_data()
            user_books = [b for b in data['books'] if b['owner_id'] == user_id]

            if user_books:
                show_my_book_for_deletion(call.message, user_books, 0)
            else:
                bot.send_message(call.message.chat.id, "✅ Все книги удалены!")
                show_menu(call.message)
        else:
            bot.answer_callback_query(call.id, "❌ Ошибка удаления!")


print("Бот книгообмена запущен")
bot.infinity_polling()