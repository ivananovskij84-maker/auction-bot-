import random
import telebot
from telebot import types

TOKEN = "9283456745:AAHrSBGKFL_KxfPZTdcUO-N8YqS5w4IZdpU"
bot = telebot.TeleBot(TOKEN)

users = {}

GIFS = {
    "welcome": "https://giphy.com",
    "bidding": "https://giphy.com",
    "win": "https://giphy.com",
    "lose": "https://giphy.com",
    "biz": "https://giphy.com"
}

RIVALS = ["Макс Перекуп", "Акула Бизнеса", "Барон", "Хитрый Лис"]

LOTS = [
    {"name": "📦 Коробки с хламом", "hint": "Пыльные ящики из старого гаража...", "val": 60},
    {"name": "🚲 Горный велосипед", "hint": "Видна рама под старым брезентом.", "val": 220},
    {"name": "💻 Партия ноутбуков", "hint": "Аккуратные заводские коробки!", "val": 650},
    {"name": "⌚ Сейф с часами Rolex", "hint": "Маленький бронированный сейф в углу!", "val": 1400},
    {"name": "💰 ЗОЛОТЫЕ СЛИТКИ", "hint": "Опечатанный инкассаторский контейнер!", "val": 3500}
]

def get_user(uid):
    if uid not in users:
        users[uid] = {"money": 500, "income": 0, "wins": 0, "luck": 1, "auc": None}
    return users[uid]

def main_kb():
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(
        types.InlineKeyboardButton("🔨 Начать аукцион ($100)", callback_data="start_auc"),
        types.InlineKeyboardButton("🏢 Бизнесы и Навыки", callback_data="shop"),
        types.InlineKeyboardButton("💰 Собрать прибыль", callback_data="collect"),
        types.InlineKeyboardButton("📊 Мой профиль", callback_data="profile")
    )
    return kb

def auc_kb(next_bid):
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(
        types.InlineKeyboardButton(f"✋ Перебить (${next_bid})", callback_data="raise_bid"),
        types.InlineKeyboardButton("🏳️ Пас (уйти)", callback_data="pass_bid")
    )
    return kb

@bot.message_handler(commands=["start"])
def cmd_start(m):
    u = get_user(m.from_user.id)
    bot.send_animation(
        m.chat.id, GIFS["welcome"],
        caption=f"🏛️ **Аукционные Войны!**\n\n💵 Капитал: **${u['money']}**\n📈 Прибыль с бизнесов: **+${u['income']}**\n\nНажимай кнопки ниже, чтобы участвовать в торгах!",
        parse_mode="Markdown", reply_markup=main_kb()
    )

@bot.callback_query_handler(func=lambda call: True)
def callbacks(call):
    u = get_user(call.from_user.id)
    cid = call.message.chat.id

    if call.data == "profile":
        bot.answer_callback_query(call.id)
        bot.send_message(cid, f"📊 **Профиль:**\n💵 Баланс: **${u['money']}**\n🏢 Доход: **+${u['income']}**\n🔍 Оценка: **Ур. {u['luck']}**\n🏆 Побед: **{u['wins']}**", parse_mode="Markdown", reply_markup=main_kb())

    elif call.data == "collect":
        if u["income"] <= 0:
            bot.answer_callback_query(call.id, "Сначала купи бизнес в магазине!", show_alert=True)
            return
        u["money"] += u["income"]
        bot.answer_callback_query(call.id, f"+${u['income']} собрано!")
        bot.send_message(cid, f"💵 Собрано **+${u['income']}**! Баланс: **${u['money']}**", parse_mode="Markdown", reply_markup=main_kb())

    elif call.data == "start_auc":
        if u["money"] < 100:
            bot.answer_callback_query(call.id, "Нужно минимум $100!", show_alert=True)
            return
        lot = random.choice(LOTS)
        rival = random.choice(RIVALS)
        u["auc"] = {"lot": lot, "bid": 150, "step": 50, "leader": rival}
        hint = lot["hint"]
        if u["luck"] >= 2:
            hint += f"\n🔍 *Оценка: ~${int(lot['val']*0.7)}–${int(lot['val']*1.3)}*"
        bot.answer_callback_query(call.id)
        bot.send_animation(cid, GIFS["bidding"], caption=f"🔨 **ТОРГИ ЗА ЗАКРЫТЫЙ ЛОТ!**\n\n👀 {hint}\n\n🔴 **{rival}** поставил **$150**!\nПеребьёшь ставку?", parse_mode="Markdown", reply_markup=auc_kb(200))

    elif call.data == "raise_bid":
        auc = u["auc"]
        if not auc:
            bot.answer_callback_query(call.id, "Торги уже закончены.")
            return
        my_bid = auc["bid"] + auc["step"]
        if u["money"] < my_bid:
            bot.answer_callback_query(call.id, "Не хватает денег!", show_alert=True)
            return
        auc["bid"] = my_bid
        bot.answer_callback_query(call.id, f"Ставка ${my_bid} принята!")
        if my_bid < auc["lot"]["val"] * 1.1 and random.random() < 0.65 and u["money"] >= my_bid + 50:
            rival = random.choice(RIVALS)
            auc["bid"] = my_bid + 50
            auc["leader"] = rival
            bot.edit_message_caption(chat_id=cid, message_id=call.message.message_id, caption=f"🔥 **ЖАРКИЕ ТОРГИ!**\n\nТы поставил **${my_bid}**, но **{rival}** перебил до **${auc['bid']}**!", parse_mode="Markdown", reply_markup=auc_kb(auc["bid"] + 50))
        else:
            lot = auc["lot"]
            u["money"] = u["money"] - my_bid + lot["val"]
            u["wins"] += 1
            profit = lot["val"] - my_bid
            u["auc"] = None
            bot.send_animation(cid, GIFS["win"] if profit >= 0 else GIFS["lose"], caption=f"🏆 **ЛОТ ТВОЙ!**\nВнутри: **{lot['name']}**\nКуплено за **${my_bid}** | Цена **${lot['val']}**\nИтог: **{'+' if profit>=0 else ''}${profit}**\nБаланс: **${u['money']}**", parse_mode="Markdown", reply_markup=main_kb())

    elif call.data == "pass_bid":
        auc = u["auc"]
        if not auc: return
        lot = auc["lot"]
        u["auc"] = None
        bot.answer_callback_query(call.id, "Ты спасовал.")
        bot.send_message(cid, f"🏳️ **Ты спасовал!** Внутри было: **{lot['name']}** (${lot['val']}).", parse_mode="Markdown", reply_markup=main_kb())

    elif call.data == "shop":
        bot.answer_callback_query(call.id)
        kb = types.InlineKeyboardMarkup(row_width=1)
        kb.add(
            types.InlineKeyboardButton("🏪 Ломбард (+$50 к сбору) — $250", callback_data="b1"),
            types.InlineKeyboardButton("🏎️ Автосалон (+$250 к сбору) — $1000", callback_data="b2"),
            types.InlineKeyboardButton("🔍 Оценщик (видит цену) — $300", callback_data="b3"),
            types.InlineKeyboardButton("🔙 В меню", callback_data="profile")
        )
        bot.send_animation(cid, GIFS["biz"], caption=f"🏢 **Магазин** (Баланс: **${u['money']}**)", parse_mode="Markdown", reply_markup=kb)

    elif call.data == "b1":
        if u["money"] >= 250: u["money"] -= 250; u["income"] += 50; bot.answer_callback_query(call.id, "Ломбард куплен!", show_alert=True)
        else: bot.answer_callback_query(call.id, "Нужно $250!", show_alert=True)
    elif call.data == "b2":
        if u["money"] >= 1000: u["money"] -= 1000; u["income"] += 250; bot.answer_callback_query(call.id, "Автосалон куплен!", show_alert=True)
        else: bot.answer_callback_query(call.id, "Нужно $1000!", show_alert=True)
    elif call.data == "b3":
        if u["money"] >= 300: u["money"] -= 300; u["luck"] += 1; bot.answer_callback_query(call.id, "Оценщик улучшен!", show_alert=True)
        else: bot.answer_callback_query(call.id, "Нужно $300!", show_alert=True)

if __name__ == "__main__":
    bot.infinity_polling()
                      
