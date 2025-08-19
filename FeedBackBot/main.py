import logging


from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.utils.keyboard import ReplyKeyboardBuilder
from config_data.config import BOT_TOKEN,ADMIN_ID, ADMIN_ID2


logger = logging.getLogger(__name__)
logging.basicConfig(
    level=logging.INFO,
    format='%(filename)s:%(lineno)d #%(levelname)-8s '
               '[%(asctime)s] - %(name)s - %(message)s')
logger.info('Starting bot')



bot = Bot(BOT_TOKEN)
dp = Dispatcher()


# Состояния FSM
class Form(StatesGroup):
    name = State()
    phone = State()
    call_time = State()
    direction = State()



# Варианты времени для выбора
TIME_OPTIONS = [
    ["9:00-12:00", "12:00-15:00"],
    ["15:00-18:00", "18:00-21:00"],
    ["Любое время"]
]
DIRECTION = [
    ["Обслуживание юридических лиц"],
    ["Физические лица"],
    ["Банкротство"]
]

ADMIN_IDS = [ADMIN_ID, ADMIN_ID2]



@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    user_id = message.from_user.id
    if user_id in ADMIN_IDS:
        await message.answer(
            text='Добро пожаловать! Вы являетесь администратором бота.\n'
                 'Здесь вы будете получать заявки от пользователей\n\n'
                 'Функции бота:\n'
                 '/newapplication - новая заявка',
            reply_markup=types.ReplyKeyboardRemove())
    else:
        await message.answer(
            "Добро пожаловать! Этот бот поможет нам получить вашу заявку.\n\n"
            'Для того чтобы оставить заявку нажмите: /newapplication\n',
            reply_markup=types.ReplyKeyboardRemove()
    )

@dp.message(Command('newapplication'))
async def process_newapp(message: types.Message, state: FSMContext):
    await state.set_state(Form.name)
    await message.answer(text='Открываем процесс оформления новой заявки... 📁')
    await asyncio.sleep(1)
    await message.answer(
             'Пожалуйста введите ваше имя:',
        reply_markup=types.ReplyKeyboardRemove()
    )



@dp.message(Form.name)
async def process_name(message: types.Message, state: FSMContext):
    await state.update_data(name=message.text)

    builderdirection = ReplyKeyboardBuilder()
    for row in DIRECTION:
        builderdirection.row(*[types.KeyboardButton(text=item) for item in row])

    await state.set_state(Form.direction)
    await message.answer(
        text='Какое направление вас интересует?',
        reply_markup=builderdirection.as_markup(resize_keyboard=True))


@dp.message(Form.direction)
async def process_direction(message: types.Message, state: FSMContext):
    direction = message.text
    await state.update_data(direction=direction)

    builder = ReplyKeyboardBuilder()
    builder.add(types.KeyboardButton(
        text="📱 Отправить номер телефона",
        request_contact=True
    ))

    await state.set_state(Form.phone)
    await message.answer(
        "Спасибо! Теперь отправьте ваш номер телефона:",
        reply_markup=builder.as_markup(resize_keyboard=True, one_time_keyboard=True)
    )


@dp.message(Form.phone, F.contact | F.text)
async def process_phone(message: types.Message, state: FSMContext):
    phone = message.contact.phone_number if message.contact else message.text
    await state.update_data(phone=phone)

    builderphone = ReplyKeyboardBuilder()
    for row in TIME_OPTIONS:
        builderphone.row(*[types.KeyboardButton(text=item) for item in row])

    await state.set_state(Form.call_time)
    await message.answer(
        "Выберите удобное время для звонка:",
        reply_markup=builderphone.as_markup(resize_keyboard=True)
    )



@dp.message(Form.call_time)
async def process_time(message: types.Message, state: FSMContext):
    user_data = await state.get_data()



    admin_message = (
        "📞 Новая заявка на обратный звонок:\n\n"
        f"👤 Имя: {user_data['name']}\n"
        f"📝Направление: {user_data['direction']}\n"
        f"📱 Телефон: {user_data['phone']}\n"
        f"⏰ Удобное время: {message.text}\n\n"
        f"🆔 ID пользователя: {message.from_user.id}"
    )

    for admin_id in ADMIN_IDS:
        if admin_id:
            await bot.send_message(admin_id, admin_message)

    await message.answer(
        "✅ Спасибо! Мы перезвоним вам в указанное время.\n"
        "Если хотите оставить еще одну заявку, нажмите /newapplication",
        reply_markup=types.ReplyKeyboardRemove()
    )
    await state.clear()


async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    import asyncio

    asyncio.run(main())