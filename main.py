from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import Command, CommandObject
from aiogram.filters.callback_data import CallbackQueryFilter
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, BotCommand
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.exceptions import TelegramNetworkError
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage

import json
from datetime import date, timedelta, datetime
import asyncio
from typing import List

from DataBase_Pars import DataBasePars
from DataBase_Users import DataBaseUsers


with open("config.json", "r", encoding="utf-8") as file:
    passwords = file.read()
    API_TOKEN = json.loads(passwords)[0]["TOKEN_API"]
    passwords = json.loads(passwords)[0]["passwords"]

bot = Bot(API_TOKEN, timeout=30)
dp = Dispatcher(storage=MemoryStorage())
db_pars = DataBasePars("database.db")
db_users = DataBaseUsers("database.db")

with open("tree_group.json", "r", encoding="utf-8") as file:
    tree_group = file.read()
    tree_group = json.loads(tree_group)

# подготовка картежа со всеми группами для функции обработчика этих групп при изменении кабинета
all_facultets = tuple([facultet for facultet, cuors in tree_group.items()])

all_cours = ()

# подготовка картежа со всеми группами для функции обработчика этих групп при изменении кабинета
all_groups = []
for facultet, cours in tree_group.items():
    for name_cours, group in cours.items():
        all_cours += name_cours,
        all_groups += group
all_groups = tuple(all_groups)
all_cours = tuple(set(all_cours))

#создание келбек_дата для регистрации студента (чтоб эти келбеки отлечались от тех что находятся в выборе группы для изменения кабинета)
reg_char = " - "
all_facultets_reg = tuple(map(lambda x: reg_char + x + reg_char, all_facultets))
all_cours_reg = tuple(map(lambda x: reg_char + x + reg_char, all_cours))
all_groups_reg = tuple(map(lambda x: reg_char + x + reg_char, all_groups))

#создание келбек_дата для добовления пары (чтоб эти келбеки отлечались от тех что находятся в выборе группы для изменения кабинета)
add_par_char = " = "
all_facultets_add_par = tuple(map(lambda x: add_par_char + x + add_par_char, all_facultets))

password_teacher = passwords["password_teacher"]
password_admin = passwords["password_admin"]
password_testing = passwords["password_testing"]

class Passwords(StatesGroup):
    passwordTeacher = State()
    passwordAdmin = State()
    passwordTesting = State()

class InputNewCabinet(StatesGroup):
    cabinet = State()
    para_id = State()

class TreeGroup(StatesGroup):
    facultet = State()
    cours = State()
    group = State()

class AddPar(StatesGroup):
    name_par = State()
    date_start = State()
    date_finish = State()
    day_week = State()
    time = State()
    facultet = State()
    group = State()

def arrayInArray(arr1: list, arr2: list) -> bool:
    for i in arr1:
        if not i in arr2:
            return False
    return True

async def start_bot_with_retry():
    max_retries = 30
    for attempt in range(max_retries):
        try:
            print(f"Попытка запуска бота {attempt + 1}/{max_retries}")
            await dp.start_polling(bot)
            break
        except TelegramNetworkError as e:
            if attempt == max_retries - 1:
                print(f"Не удалось запустить бота после {max_retries} попыток")
                raise e
            wait_time = attempt
            print(f"Ошибка сети. Повтор через {wait_time} секунд...")
            await asyncio.sleep(wait_time)

async def create_schedule(pars):
    def calculate_time(time):
        min, sec = map(int, time.split("."))
        return (min*60) + sec

    sort_week = {
        "1": [],
        "2": [],
        "3": [],
        "4": [],
        "5": [],
        "6": [],
        "7": []
    }

    for par in pars:
        sort_week[str(par["day_week"])].append(par)

    for key, items in sort_week.items():
        for i in range(len(items)):
            sort_week[key][i].setdefault("time_start", calculate_time(sort_week[key][i]["time"].split("-")[0]))

    for key, items in sort_week.items():
        for i in range(len(items)):
            sort_week[key] = sorted(sort_week[key], key=lambda y: y["time_start"])

    return sort_week

def clearArr(arr: List) -> List:
    new_arr = []
    bad_item = [""]
    for i in arr:
        if not i in bad_item:
            new_arr.append(i)
    return new_arr

async def set_commandsBot(bot: Bot):
    commands = [
        BotCommand(command="start", description="Начать работу с ботом"),
        BotCommand(command="add", description="Добавить пару")
    ]
    await bot.set_my_commands(commands)

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    builder = InlineKeyboardBuilder()
    builder.button(text="Я студент", callback_data="student_register")
    builder.button(text="Я учитель", callback_data="teacher_register")
    builder.button(text="Я администратор", callback_data="admin_register")
    builder.adjust(1)
    kb = builder.as_markup()
    await message.answer("""Выберете как хотите зарегистрироваться:""",
                         reply_markup=kb
                         )



@dp.callback_query(F.data.startswith("student_register"))
async def cmd_register_student(callback: types.CallbackQuery):
    await callback.answer()
    user_id = callback.from_user.id
    chat_id = callback.message.chat.id
    if await db_users.get_data_id(user_id) != []:
        await bot.send_message(
            chat_id=chat_id,
            text="Вы уже зарегистрированны."
        )
        return
    inline_keyboard = []

    for facultet, item in tree_group.items():
        inline_keyboard.append([InlineKeyboardButton(text=f"{reg_char}{facultet}{reg_char}", callback_data=f"{reg_char}{facultet}{reg_char}")])
    kb = InlineKeyboardMarkup(inline_keyboard=inline_keyboard)

    await bot.send_message(
        chat_id=chat_id,
        text=f"Ваш факультет:",
        reply_markup=kb
    )


@dp.callback_query(F.data.startswith(all_facultets_reg))
async def reg_facultet_set_cab(callback: types.CallbackQuery, state: FSMContext):
    facultet = clearArr(callback.data.split(f"{reg_char}"))[0]
    await state.update_data(facultet=facultet)
    user_id = callback.from_user.id
    message_id = callback.message.message_id

    inline_keyboard=[]
    for cours, group in tree_group[facultet].items():
        inline_keyboard.append([InlineKeyboardButton(text=f"{reg_char}{cours}{reg_char}", callback_data=f"{reg_char}{cours}{reg_char}")])
    kb = InlineKeyboardMarkup(inline_keyboard=inline_keyboard)

    await callback.answer("")
    await bot.edit_message_text(
        chat_id=user_id,
        message_id=message_id,
        text="Ваш курс: ",
        reply_markup=kb)


@dp.callback_query(F.data.startswith(all_cours_reg))
async def reg_cours_set_cab(callback: types.CallbackQuery, state: FSMContext):
    cours = clearArr(callback.data.split(f"{reg_char}"))[0]
    data = await state.get_data()
    facultet = data["facultet"]
    user_id = callback.from_user.id
    message_id = callback.message.message_id

    inline_keyboard=[]

    for group in tree_group[facultet][cours]:
        inline_keyboard.append([InlineKeyboardButton(text=f"{reg_char}{group}{reg_char}", callback_data=f"{reg_char}{group}{reg_char}")])
    kb = InlineKeyboardMarkup(inline_keyboard=inline_keyboard)

    await callback.answer("")
    await bot.edit_message_text(
        chat_id=user_id,
        message_id=message_id,
        text="Ваша группа: ",
        reply_markup=kb)

@dp.callback_query(F.data.startswith(all_groups_reg))
async def reg_group_set_cab(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    group = clearArr(callback.data.split(f"{reg_char}"))[0]
    data = await state.get_data()
    facultet = data["facultet"]
    user_id = callback.from_user.id
    chat_id = callback.message.chat.id
    if await db_users.get_data_id(user_id) != []:
        await bot.send_message(
            chat_id=chat_id,
            text="Вы уже зарегистрированны."
        )
        return
    await db_users.add_data(user_id, facultet, group, "student")
    await get_button(user_id)

@dp.callback_query(F.data.startswith("teacher_register"))
async def cmd_register_teacher(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    user_id = callback.from_user.id
    chat_id = callback.message.chat.id
    if await db_users.get_data_id(user_id) != []:
        await bot.send_message(
            chat_id=chat_id,
            text="Вы уже зарегистрированны."
        )
        return

    await bot.send_message(
        chat_id=chat_id,
        text="🔒 Введите пороль: "
    )
    await state.set_state(Passwords.passwordTeacher)


@dp.message(Passwords.passwordTeacher)
async def get_passwordTeacher(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    password = message.text
    if password != password_teacher:
        await message.answer("Вы ввели неверный пароль.\nПопроуйте снова: ")
        return

    await db_users.add_data(user_id, "None", "None", "teacher")
    await state.clear()
    await get_button(user_id)


@dp.callback_query(F.data.startswith("admin_register"))
async def cmd_register_admin(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    user_id = callback.from_user.id
    chat_id = callback.message.chat.id
    if await db_users.get_data_id(user_id) != []:
        await bot.send_message(
            chat_id=chat_id,
            text="Вы уже зарегистрированны."
        )
        return

    await bot.send_message(
        chat_id=chat_id,
        text="🔒 Введите пороль: "
    )
    await state.set_state(Passwords.passwordAdmin)


@dp.message(Passwords.passwordAdmin)
async def get_passwordAdmin(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    password = message.text
    if password != password_admin:
        await message.answer("Вы ввели неверный пароль.\nПопроуйте снова: ")
        return

    await db_users.add_data(user_id, "None", "None", "admin")
    await state.clear()
    await get_button(user_id)


@dp.message(Command("register_tester"))
async def cmd_register_testing(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    if await db_users.get_data_id(user_id) != []:
        await message.answer(text="Вы уже зарегистрированны.")
        return

    await message.answer(text="🔒 Введите пороль: ")
    await state.set_state(Passwords.passwordTesting)


@dp.message(Passwords.passwordTesting)
async def get_passwordTesting(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    password = message.text
    if password != password_testing:
        await message.answer("Вы ввели неверный пароль.\nПопроуйте снова: ")
        return

    await db_users.add_data(user_id, "None", "None", "testing")
    await state.clear()
    await get_button(user_id)


@dp.message(F.text.lower().replace("📚 ", "") == "добавить пару")
async def cmd_enter_add(message: types.Message):
    user_id = message.from_user.id
    user_status = await db_users.get_data_id(user_id)
    user_status = user_status[0]["status"]
    if user_status != "admin":
        await message.answer("У вас недостаточно прав для использования этой команды")
        return

    text = "Выберете спсоб которым хотите добавить пару: "
    builder = InlineKeyboardBuilder()
    builder.button(text="Поочередный ввод", callback_data="add_method_manyInput")
    builder.button(text="Exel файлом", callback_data="add_method_exel")
    builder.button(text="Одной командой", callback_data="add_method_cmd")
    builder.button(text="Помощь", callback_data="add_method_help")
    builder.adjust(1)
    kb = builder.as_markup()

    await message.answer(text, reply_markup=kb)


@dp.callback_query(F.data.startswith("add_method_manyInput"))
async def add_method_manyInput(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    chat_id = callback.message.chat.id
    text = """
    Начнем создание новой пары"""
    await bot.send_message(
        chat_id=chat_id,
        text=text
    )

    await bot.send_message(
        chat_id=chat_id,
        text="Введите название:"
    )
    await state.set_state(AddPar.name_par)

@dp.message(AddPar.name_par)
async def get_name_par(message: types.Message, state: FSMContext):
    await state.update_data(name_par=message.text)
    await message.answer("Формат ввода даты: 01.01.2025 (год полным числом)")
    await message.answer("Введите дату начала пары: ")
    await state.set_state(AddPar.date_start)

@dp.message(AddPar.date_start)
async def get_date_start(message: types.Message, state: FSMContext):
    result_startDateVerify = await DataBasePars.verify_date(message.text)
    if not (result_startDateVerify[0]):
        await message.answer(result_startDateVerify[1])
        await message.answer("Попробуйте снова: ")
        await state.set_state(AddPar.date_start)
        return

    await state.update_data(date_start=message.text)
    await message.answer("Введите дату конца пары: ")
    await state.set_state(AddPar.date_finish)

@dp.message(AddPar.date_finish)
async def get_date_finish(message: types.Message, state: FSMContext):
    result_finishDateVerify = await DataBasePars.verify_date(message.text)
    if not (result_finishDateVerify[0]):
        await message.answer(result_finishDateVerify[1])
        await message.answer("Попробуйте снова: ")
        await state.set_state(AddPar.date_finish)
        return

    await state.update_data(date_finish=message.text)
    builder = InlineKeyboardBuilder()
    builder.button(text="ПН", callback_data="get_day_week:monday")
    builder.button(text="ВТ", callback_data="get_day_week:tuesday")
    builder.button(text="СР", callback_data="get_day_week:wednesday")
    builder.button(text="ЧТ", callback_data="get_day_week:thursday")
    builder.button(text="ПТ", callback_data="get_day_week:friday")
    builder.button(text="СБ", callback_data="get_day_week:saturday")
    builder.adjust(2)
    kb = builder.as_markup()
    await message.answer("Выберете день недели: ", reply_markup=kb)
    await state.set_state(AddPar.day_week)

@dp.callback_query(F.data.startswith("get_day_week"))
async def get_day_week(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    chat_id = callback.message.chat.id
    day_week = callback.data.split(":")[1]
    translateDayWeek = {
        "monday": "1",
        "tuesday": "2",
        "wednesday": "3",
        "thursday": "4",
        "friday": "5",
        "saturday": "6"
    }
    day_week = translateDayWeek[day_week]

    await state.update_data(day_week=day_week)

    builder = InlineKeyboardBuilder()
    builder.button(text="8.30-10.00", callback_data="get_time:8.30-10.00")
    builder.button(text="10.10-11.40", callback_data="get_time:10.10-11.40")
    builder.button(text="11.50-13.20", callback_data="get_time:11.50-13.20")
    builder.button(text="13.30-15.00", callback_data="get_time:13.30-15.00")
    builder.button(text="15.10-16.40", callback_data="get_time:15.10-16.40")
    builder.button(text="16.50-18.20", callback_data="get_time:16.50-18.20")
    builder.adjust(1)
    kb = builder.as_markup()
    await bot.send_message(
        chat_id=chat_id,
        text="Выберете время пары: ",
        reply_markup=kb
    )
    await state.set_state(AddPar.time)


@dp.callback_query(F.data.startswith("get_time"))
async def get_time(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    chat_id = callback.message.chat.id
    time = callback.data.split(":")[1]

    await state.update_data(time=time)

    builder = InlineKeyboardBuilder()
    for facultet, item in tree_group.items():
        builder.button(
                    text=f"{add_par_char}{facultet}{add_par_char}",
                    callback_data=f"{add_par_char}{facultet}{add_par_char}:"
                    )

    builder.adjust(1)
    kb = builder.as_markup()
    await bot.send_message(
        chat_id=chat_id,
        text="Выберете факультет для которого создается пара: ",
        reply_markup=kb
    )
    await state.set_state(AddPar.facultet)


@dp.callback_query(F.data.startswith(all_facultets_add_par))
async def get_facultet(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    chat_id = callback.message.chat.id
    facultet = clearArr(callback.data.split(f"{add_par_char}"))[0]
    await state.update_data(facultet=facultet)

    await bot.send_message(
        chat_id=chat_id,
        text="Напишите группу для которой создается пара: "
    )
    await state.set_state(AddPar.group)

@dp.message(AddPar.group)
async def get_group(message: types.Message, state: FSMContext):
    data = await state.get_data()
    facultet = data["facultet"]

    # список всех групп в указаннов факультете
    all_groupInFacult = []
    for cours, group in tree_group[facultet].items():
        for g in group:
            all_groupInFacult.append(g)
    group = message.text.replace(" ", "")
    group = group.split(",")
    if not arrayInArray(group, all_groupInFacult):
        text_err = "Указанная группа не существует\n"
        await message.answer(text_err)
        await message.answer("Попробуйте снова: ")
        await state.set_state(AddPar.group)
        return

    await state.update_data(group=message.text)
    data = await state.get_data()
    name_para = data["name_par"]
    start_para = data["date_start"]
    finish_para = data["date_finish"]
    day_week = data["day_week"]
    time = data["time"]
    group = data["group"]

    result = await db_pars.add_data(name_para, start_para, finish_para, day_week, time, "???", facultet, group)
    await state.clear()
    if not result[0]:
        await message.answer(f"{result[1]}\nПопробуйте еще раз!")
        return

    await message.answer(f"✅ Была добавленна пара {name_para}!")



@dp.callback_query(F.data.startswith("add_method_exel"))
async def add_method_exel(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    chat_id = callback.message.chat.id
    text = "Метод пока не доступен..."
    await bot.send_message(
        chat_id=chat_id,
        text=text
    )


@dp.callback_query(F.data.startswith("add_method_cmd"))
async def add_method_help(callback: types.CallbackQuery):
    await callback.answer()
    chat_id = callback.message.chat.id
    text = (" - 📝Чтоб добавить новую пару введите команду: \n"
                         "'/add <название предмета>\n<дата начала>\n<дата конца>\n<день недели>\n<время>\n<факультет>\n<группа/группы(через запятую)>\n"
                         "\n"
                         " - 📝Пример использования: \n"
                         "/add История\n01.09.2025\n24.12.2025\n1\n11.50-13.20\nЛечебное дело\n101\n"
                         "\n"
                         " - 📝Пример использования с несколькоми группами: \n"
                         "/add История\n01.09.2025\n24.12.2025\n1\n11.50-13.20\nЛечебное дело\n101,102,103\n"
                         "\n"
                         "    1) Дату записывать через точку с полными годами (01.01.2025)\n\n"
                         "    2) День недели записывается числом (понедельник - 1, вторник - 2, и т. д.)\n\n"
                         "    3) Время записывается через тире, часы с минутами разделяются точками (8.30-10.00)\n")
    await bot.send_message(
        chat_id=chat_id,
        text=text
    )


@dp.callback_query(F.data.startswith("add_method_help"))
async def add_method_help(callback: types.CallbackQuery):
    await callback.answer()
    chat_id = callback.message.chat.id
    text = """
    <b>Подсказка по добавлению новых пар:</b>
        1) Метод добавления поочередного ввода - простой и понятный, но долгий. Неподходит для добавления большого объема пар.
        
        2) Метод добавления через Exel - нужно работать с таблицами exel (просто создать табличку по примеру). Подходит для добавления большого количества пар.
        
        3) Метод добовления пар одной командой - тяжело вводить вручную, долго, но можно автоматизировать.
    
Выбирайте метод который подходит вам больше и добавляйте новые пары."""
    await bot.send_message(
        chat_id=chat_id,
        text=text,
        parse_mode="HTML"
    )


@dp.message(Command("add"))
async def cmd_add(message: types.Message, command: CommandObject):
    user_id = message.from_user.id
    user_status = await db_users.get_data_id(user_id)
    user_status = user_status[0]["status"]
    if user_status != "admin":
        await message.answer("У вас недостаточно прав для использования этой команды")
        return

    if command.args is None:
        await message.answer("Вы не ввели данные для добовления пары. \n\nПример использования команды: \n"
                             "'/add История\n01.09.2025\n24.12.2025\n1\n11.50-13.20\nЛечебное дело\n101'")
    data = command.args.split("\n")
    if len(data) != 7:
        await message.answer("Вы ввели неправильное количество данных для добовления пары. \n\nПример использования команды: \n"
                             "'/add История\n01.09.2025\n24.12.2025\n1\n11.50-13.20\nЛечебное дело\n101'")
    name_para, start_para, finish_para, day_week, time, facultet, group = data[0], data[1], data[2], data[3], data[4], data[5], data[6]
    facultet = facultet.lower()
    result = await db_pars.add_data(name_para, start_para, finish_para, day_week, time, "???", facultet, group)
    if not result[0]:
        await message.answer(f"{result[1]}. Попробуйте еще раз!")
        return

    await message.answer(f"✅ Была добавленна пара {name_para}!")


@dp.message(F.text.lower().replace("📝 ", "") == "установить кабинет")
async def cmd_enter_set_cab(message: types.Message):
    user_id = message.from_user.id
    user_status = await db_users.get_data_id(user_id)
    user_status = user_status[0]["status"]
    if user_status == "student":
        await message.answer("У вас недостаточно прав для использования этой команды")
        return

    inline_keyboard=[]

    for facultet, item in tree_group.items():
        inline_keyboard.append([InlineKeyboardButton(text=f"{facultet}", callback_data=f"{facultet}")])
    kb = InlineKeyboardMarkup(inline_keyboard=inline_keyboard)

    await message.answer(f"Выберете в факультет в котором хотите поставить кабинет.", reply_markup=kb)


@dp.callback_query(F.data.startswith(all_facultets))
async def process_facultet_set_cab(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    facultet = callback.data
    await state.update_data(facultet=facultet)
    user_id = callback.from_user.id
    message_id = callback.message.message_id

    user_status = await db_users.get_data_id(user_id)
    user_status = user_status[0]["status"]
    if user_status == "student":
        await bot.send_message(chat_id=user_id, text="У вас недостаточно прав для использования этой команды")
        return

    inline_keyboard=[]

    for cours, group in tree_group[facultet].items():
        inline_keyboard.append([InlineKeyboardButton(text=f"{cours}", callback_data=f"{cours}")])
    kb = InlineKeyboardMarkup(inline_keyboard=inline_keyboard)

    await bot.edit_message_text(
        chat_id=user_id,
        message_id=message_id,
        text="Выберете курс в этом факультете, в котором хотите поставить кабинет.",
        reply_markup=kb
    )

@dp.callback_query(F.data.startswith(all_cours))
async def process_cours_set_cab(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    data = await state.get_data()
    facultet = data["facultet"]
    cours = callback.data
    await state.update_data(cours=cours)
    user_id = callback.from_user.id
    message_id = callback.message.message_id

    user_status = await db_users.get_data_id(user_id)
    try:
        user_status = user_status[0]["status"]
    except:
        user_id = "None"

    if user_status == "student":
        await bot.send_message(chat_id=user_id, text="У вас недостаточно прав для использования этой команды")
        return

    inline_keyboard=[]
    for group in tree_group[facultet][cours]:
        inline_keyboard.append([InlineKeyboardButton(text=f"{group}", callback_data=f"{group}")])
    kb = InlineKeyboardMarkup(inline_keyboard=inline_keyboard)

    await bot.edit_message_text(
        chat_id=user_id,
        message_id=message_id,
        text="Выберете группу в этом факультете, в которой хотите поставить кабинет.",
        reply_markup=kb)


@dp.callback_query(F.data.startswith(all_groups))
async def process_group_set_cab(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    group = callback.data
    data = await state.get_data()
    facultet = data["facultet"]
    user_id = callback.from_user.id


    user_status = await db_users.get_data_id(user_id)
    user_status = user_status[0]["status"]
    if user_status == "student":
        await bot.send_message(chat_id=user_id, text="У вас недостаточно прав для использования этой команды")
        return

    builder = InlineKeyboardBuilder()
    message_plan = "Выберете пару в которой хотите установить кабинет. \n\n"

    message_plan += "<b>📚 Пары сегодня: </b>\n\n"
    pars = await db_pars.show_today_pars(facultet, group)
    # сортирую пары по времени начала пары
    pars.sort(key=lambda x: int(x["time"].split("-")[0].split(".")[0]) + int(x["time"].split("-")[0].split(".")[1])*60 )
    pars = pars[::-1]
    for para in pars:
        id_para = para["id"]
        name_para = para["name_par"]
        time_para = para["time"]

        # message_plan += f"<code>{name_para} " + (" "*(18-len(name_para))) + f"| {time_para}</code>\n"
        builder.button(text=f"{name_para} - {time_para}", callback_data=f"choose_setCab:{id_para}")
    # message_plan += "<code>-</code>"*30 + "\n\n"

    builder.adjust(1)
    kb = builder.as_markup()
    await bot.send_message(
        chat_id=user_id,
        text=message_plan,
        parse_mode="HTML",
        reply_markup=kb
    )


@dp.callback_query(F.data.startswith("choose_setCab"))
async def get_cabinet(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    user_id = callback.from_user.id
    user_status = await db_users.get_data_id(user_id)
    user_status = user_status[0]["status"]
    if user_status == "student":
        await bot.send_message(chat_id=user_id, text="У вас недостаточно прав для использования этой команды")
        return
    para_id = callback.data.split(":")[1]
    await state.update_data(para_id=para_id)
    chat_id = callback.message.chat.id
    await bot.send_message(
        chat_id=chat_id,
        text="Введите номер кабинета: "
    )
    await state.set_state(InputNewCabinet.cabinet)


@dp.message(InputNewCabinet.cabinet)
async def cmd_set_cab(message: types.Message, state: FSMContext):
    para_id = (await state.get_data())["para_id"]
    cabinet = message.text
    await db_pars.update_cab(para_id, cabinet)

    await message.answer(f"✅ Выставлен кабинет: {cabinet}")
    await state.clear()

@dp.message(F.text.lower().replace("🗓 ", "") == "расписание на неделю")
async def cmd_show_pars_week(message: types.Message):
    user_id = message.from_user.id

    user_status = await db_users.get_data_id(user_id)
    user_status = user_status[0]["status"]
    if user_status != "student":
        await message.answer("Вы не являетес студентом, чтоб просмотреть свое расписание")
        return

    facultet = (await db_users.get_data_id(user_id))[0]["facultet"]
    group = (await db_users.get_data_id(user_id))[0]["name_group"]

    days_week = {
        "1": "<b>➡️ Пн ⬅️</b>\n",
        "2": "<b>➡️ Вт ⬅️</b>\n",
        "3": "<b>➡️ Ср ⬅️</b>\n",
        "4": "<b>➡️ Чт ⬅️</b>\n",
        "5": "<b>➡️ Пт ⬅️</b>\n",
        "6": "<b>➡️ Сб ⬅️</b>\n",
        "7": "<b>➡️ Вс ⬅️</b>\n"
    }

    text_message = "🗓 <b>Расписание на эту неделю: </b>\n\n"

    data = await db_pars.show_week_pars(facultet, group)

    week_schedule = await create_schedule(data)

    for key, item in week_schedule.items():
        text_message += days_week[key] + "\n"
        for par in item:
            name_par = par["name_par"]
            time_par = par["time"]
            cabinet = par["cabinet"]
            text_message += f"<code>{name_par}".upper()+f"\n{time_par}\n   ⤷ {cabinet} каб.</code>\n\n"
        text_message += "\n"

    await message.answer(text_message, parse_mode="HTML")


@dp.message(F.text.lower().replace("🗓 ", "") == "пары на сегодня")
async def cmd_show_pars_week(message: types.Message):
    user_id = message.from_user.id

    user_status = await db_users.get_data_id(user_id)
    user_status = user_status[0]["status"]
    if user_status != "student":
        await message.answer("Вы не являетес студентом, чтоб просмотреть свое расписание")
        return

    facultet = (await db_users.get_data_id(user_id))[0]["facultet"]
    group = (await db_users.get_data_id(user_id))[0]["name_group"]

    days_week = {
        "1": "Пн",
        "2": "Вт",
        "3": "Ср",
        "4": "Чт",
        "5": "Пт",
        "6": "Сб",
        "7": "Вс"
    }

    today_weekDay = datetime.now().weekday()+1

    text_message = "🗓 <b>Расписание на сегодня:</b> \n\n"

    data = await db_pars.show_week_pars(facultet, group)

    week_schedule = await create_schedule(data)

    for key, item in week_schedule.items():
        if int(key) != int(today_weekDay):
            continue
        for par in item:
            name_par = par["name_par"]
            time_par = par["time"]
            cabinet = par["cabinet"]
            text_message += f"<code>{name_par}" + (" "*(18-len(name_par))) + f"|  {time_par}\n    ⤷ {cabinet} каб.</code>\n\n"

    await message.answer(text_message, parse_mode="HTML")

@dp.message(F.text)
async def other_text(message: types.Message):
    await message.answer(f"Неизвестное сообщение: {message.text}")

async def get_button(user_id):
    status = (await db_users.get_data_id(user_id))[0]["status"]

    kb = []
    if status == "student":
        kb.append([types.KeyboardButton(text="🗓 Расписание на неделю")])
        kb.append([types.KeyboardButton(text="🗓 Пары на сегодня")])

    if status == "teacher":
        kb.append([types.KeyboardButton(text="📝 Установить кабинет")])

    if status == "admin":
        kb.append([types.KeyboardButton(text="📚 Добавить пару")])
        kb.append([types.KeyboardButton(text="📝 Установить кабинет")])

    if status == "testing":
        kb.append([types.KeyboardButton(text="🗓 Расписание на неделю"), types.KeyboardButton(text="🗓 Пары на сегодня")])
        kb.append([types.KeyboardButton(text="📚 Добавить пару"), types.KeyboardButton(text="📝 Установить кабинет")])

    keyboard = types.ReplyKeyboardMarkup(
        keyboard=kb,
        resize_keyboard=True
    )
    await bot.send_message(
        chat_id=user_id,
        text="✅ Вы успешно зарегистрировались!",
        reply_markup=keyboard
    )


async def main():
    await db_pars.create_db()
    await db_users.create_db()
    await set_commandsBot(bot)
    await start_bot_with_retry()

if __name__ == "__main__":
    asyncio.run(main())

