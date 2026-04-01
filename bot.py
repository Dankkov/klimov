# -*- coding: utf-8 -*-
import logging
import os
from collections import defaultdict
from html import escape
from typing import Any, Dict, MutableMapping, Optional

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ParseMode
from telegram.error import BadRequest, Forbidden, TelegramError
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
)

try:
    from telegram.ext import AIORateLimiter
except ImportError:  # совместимость со старыми версиями python-telegram-bot
    AIORateLimiter = None

# ==================== ЛОГИРОВАНИЕ ====================
logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# ==================== КОНСТАНТЫ И НАСТРОЙКИ ====================
# Рекомендуется хранить токен в переменной окружения TELEGRAM_BOT_TOKEN.
# Если переменная не задана, бот не запустится.
TOKEN = "8580699177:AAH7jnfgjqq23UWr6hHomwwUf42dbyMfqzQ"
# Типы профессий
PROF_TYPES = {
    "Ч-П": "Человек – Природа",
    "Ч-Т": "Человек – Техника",
    "Ч-Ч": "Человек – Человек",
    "Ч-З": "Человек – Знаковая система",
    "Ч-Х": "Человек – Художественный образ",
}

PROF_DESCRIPTIONS = {
    "Ч-П": "К этому типу относятся профессии, связанные с животными и растениями, сельским хозяйством, природоохранной деятельностью, ветеринарией, микробиологией и т.д.",
    "Ч-Т": "Профессии этого типа связаны с созданием, обслуживанием и эксплуатацией технических устройств, ремонтом оборудования, управлением механизмами.",
    "Ч-Ч": "Профессии, ориентированные на работу с людьми: обучение, воспитание, обслуживание, управление, лечение, консультирование.",
    "Ч-З": "Работа с цифрами, формулами, таблицами, чертежами, схемами, текстами, иностранными языками, программирование.",
    "Ч-Х": "Творческие профессии, связанные с искусством, музыкой, литературой, дизайном, актёрским мастерством.",
}

PROF_EXAMPLES = {
    "Ч-П": ["ветеринар", "агроном", "эколог", "биолог", "лесничий"],
    "Ч-Т": ["инженер", "механик", "электрик", "техник", "оператор станков"],
    "Ч-Ч": ["учитель", "врач", "психолог", "менеджер", "социальный работник"],
    "Ч-З": ["программист", "бухгалтер", "аналитик", "экономист", "переводчик"],
    "Ч-Х": ["дизайнер", "музыкант", "актёр", "художник", "фотограф"],
}

# Вопросы и варианты ответов с привязкой к типам (полные тексты)
QUESTIONS = [
    {
        "id": 1,
        "text": "Предположим, что после соответствующего обучения Вы сможете выполнить любую работу. Но если бы Вам пришлось выбирать только из двух возможностей, что бы Вы предпочли?",
        "options": [
            {"text": "Ухаживать за животными", "type": "Ч-П"},
            {"text": "Обслуживать машины, приборы (следить, регулировать)", "type": "Ч-Т"},
        ],
    },
    {
        "id": 2,
        "text": "Предположим, что после соответствующего обучения Вы сможете выполнить любую работу. Но если бы Вам пришлось выбирать только из двух возможностей, что бы Вы предпочли?",
        "options": [
            {"text": "Помогать больным", "type": "Ч-Ч"},
            {"text": "Составлять таблицы, схемы, программы для вычислительных машин", "type": "Ч-З"},
        ],
    },
    {
        "id": 3,
        "text": "Предположим, что после соответствующего обучения Вы сможете выполнить любую работу. Но если бы Вам пришлось выбирать только из двух возможностей, что бы Вы предпочли?",
        "options": [
            {"text": "Следить за качеством книжных иллюстраций, плакатов, художественных открыток, обложек", "type": "Ч-Х"},
            {"text": "Следить за состоянием, развитием растений", "type": "Ч-П"},
        ],
    },
    {
        "id": 4,
        "text": "Предположим, что после соответствующего обучения Вы сможете выполнить любую работу. Но если бы Вам пришлось выбирать только из двух возможностей, что бы Вы предпочли?",
        "options": [
            {"text": "Обрабатывать материалы (дерево, ткань, металл, пластмассу и т.п.)", "type": "Ч-Т"},
            {"text": "Доводить товары до потребителя, рекламировать, продавать", "type": "Ч-Ч"},
        ],
    },
    {
        "id": 5,
        "text": "Предположим, что после соответствующего обучения Вы сможете выполнить любую работу. Но если бы Вам пришлось выбирать только из двух возможностей, что бы Вы предпочли?",
        "options": [
            {"text": "Обсуждать научно-популярные книги, статьи", "type": "Ч-З"},
            {"text": "Обсуждать художественные книги (или пьесы, концерты)", "type": "Ч-Х"},
        ],
    },
    {
        "id": 6,
        "text": "Предположим, что после соответствующего обучения Вы сможете выполнить любую работу. Но если бы Вам пришлось выбирать только из двух возможностей, что бы Вы предпочли?",
        "options": [
            {"text": "Выращивать молодняк (животных какой-либо породы)", "type": "Ч-П"},
            {"text": "Тренировать товарищей (или младших) в выполнении каких-либо действий (трудовых, учебных, спортивных)", "type": "Ч-Ч"},
        ],
    },
    {
        "id": 7,
        "text": "Предположим, что после соответствующего обучения Вы сможете выполнить любую работу. Но если бы Вам пришлось выбирать только из двух возможностей, что бы Вы предпочли?",
        "options": [
            {"text": "Копировать рисунки, изображения (или настраивать музыкальные инструменты)", "type": "Ч-Х"},
            {"text": "Управлять каким-либо грузовым (подъемным или транспортным) средством – подъемным краном, трактором, тепловозом и др.", "type": "Ч-Т"},
        ],
    },
    {
        "id": 8,
        "text": "Предположим, что после соответствующего обучения Вы сможете выполнить любую работу. Но если бы Вам пришлось выбирать только из двух возможностей, что бы Вы предпочли?",
        "options": [
            {"text": "Сообщать, разъяснять людям нужные им сведения (в справочном бюро, на экскурсии и т.д.)", "type": "Ч-Ч"},
            {"text": "Оформлять выставки, витрины (или участвовать в подготовке пьес, концертов)", "type": "Ч-Х"},
        ],
    },
    {
        "id": 9,
        "text": "Предположим, что после соответствующего обучения Вы сможете выполнить любую работу. Но если бы Вам пришлось выбирать только из двух возможностей, что бы Вы предпочли?",
        "options": [
            {"text": "Ремонтировать вещи, изделия (одежду, технику), жилище", "type": "Ч-Т"},
            {"text": "Искать и исправлять ошибки в текстах, таблицах, рисунках", "type": "Ч-З"},
        ],
    },
    {
        "id": 10,
        "text": "Предположим, что после соответствующего обучения Вы сможете выполнить любую работу. Но если бы Вам пришлось выбирать только из двух возможностей, что бы Вы предпочли?",
        "options": [
            {"text": "Лечить животных", "type": "Ч-П"},
            {"text": "Выполнять вычисления, расчеты", "type": "Ч-З"},
        ],
    },
    {
        "id": 11,
        "text": "Предположим, что после соответствующего обучения Вы сможете выполнить любую работу. Но если бы Вам пришлось выбирать только из двух возможностей, что бы Вы предпочли?",
        "options": [
            {"text": "Выводить новые сорта растений", "type": "Ч-П"},
            {"text": "Конструировать, проектировать новые виды промышленных изделий (машины, одежду, дома, продукты питания и т.п.)", "type": "Ч-Т"},
        ],
    },
    {
        "id": 12,
        "text": "Предположим, что после соответствующего обучения Вы сможете выполнить любую работу. Но если бы Вам пришлось выбирать только из двух возможностей, что бы Вы предпочли?",
        "options": [
            {"text": "Разбирать споры, ссоры между людьми, убеждать, разъяснять, наказывать, поощрять", "type": "Ч-Ч"},
            {"text": "Разбираться в чертежах, схемах, таблицах (проверять, уточнять, приводить в порядок)", "type": "Ч-З"},
        ],
    },
    {
        "id": 13,
        "text": "Предположим, что после соответствующего обучения Вы сможете выполнить любую работу. Но если бы Вам пришлось выбирать только из двух возможностей, что бы Вы предпочли?",
        "options": [
            {"text": "Наблюдать, изучать работу кружков художественной самодеятельности", "type": "Ч-Х"},
            {"text": "Наблюдать, изучать жизнь микробов", "type": "Ч-П"},
        ],
    },
    {
        "id": 14,
        "text": "Предположим, что после соответствующего обучения Вы сможете выполнить любую работу. Но если бы Вам пришлось выбирать только из двух возможностей, что бы Вы предпочли?",
        "options": [
            {"text": "Обслуживать, налаживать медицинские приборы, аппараты", "type": "Ч-Т"},
            {"text": "Оказывать людям медицинскую помощь при ранениях, ушибах, ожогах и т.п.", "type": "Ч-Ч"},
        ],
    },
    {
        "id": 15,
        "text": "Предположим, что после соответствующего обучения Вы сможете выполнить любую работу. Но если бы Вам пришлось выбирать только из двух возможностей, что бы Вы предпочли?",
        "options": [
            {"text": "Художественно описывать, изображать события (наблюдаемые и представляемые)", "type": "Ч-Х"},
            {"text": "Составлять точные описания-отчеты о наблюдаемых явлениях, событиях, измеряемых объектах и др.", "type": "Ч-З"},
        ],
    },
    {
        "id": 16,
        "text": "Предположим, что после соответствующего обучения Вы сможете выполнить любую работу. Но если бы Вам пришлось выбирать только из двух возможностей, что бы Вы предпочли?",
        "options": [
            {"text": "Делать лабораторные анализы в больнице", "type": "Ч-З"},
            {"text": "Принимать, осматривать больных, беседовать с ними, назначать лечение", "type": "Ч-Ч"},
        ],
    },
    {
        "id": 17,
        "text": "Предположим, что после соответствующего обучения Вы сможете выполнить любую работу. Но если бы Вам пришлось выбирать только из двух возможностей, что бы Вы предпочли?",
        "options": [
            {"text": "Красить или расписывать стены помещений, поверхность изделий", "type": "Ч-Х"},
            {"text": "Осуществлять монтаж или сборку машин, приборов", "type": "Ч-Т"},
        ],
    },
    {
        "id": 18,
        "text": "Предположим, что после соответствующего обучения Вы сможете выполнить любую работу. Но если бы Вам пришлось выбирать только из двух возможностей, что бы Вы предпочли?",
        "options": [
            {"text": "Организовать культпоходы сверстников или младших в театры, музеи, экскурсии, туристические походы и т.п.", "type": "Ч-Ч"},
            {"text": "Играть на сцене, принимать участие в концертах", "type": "Ч-Х"},
        ],
    },
    {
        "id": 19,
        "text": "Предположим, что после соответствующего обучения Вы сможете выполнить любую работу. Но если бы Вам пришлось выбирать только из двух возможностей, что бы Вы предпочли?",
        "options": [
            {"text": "Изготовлять по чертежам детали, изделия (машины, одежду), строить здания", "type": "Ч-Т"},
            {"text": "Заниматься черчением, копировать чертежи, карты", "type": "Ч-З"},
        ],
    },
    {
        "id": 20,
        "text": "Предположим, что после соответствующего обучения Вы сможете выполнить любую работу. Но если бы Вам пришлось выбирать только из двух возможностей, что бы Вы предпочли?",
        "options": [
            {"text": "Вести борьбу с болезнями растений, с вредителями леса, сада", "type": "Ч-П"},
            {"text": "Набирать текст на компьютере, печатать", "type": "Ч-З"},
        ],
    },
]

QUESTIONS_BY_ID = {question["id"]: question for question in QUESTIONS}
TOTAL_QUESTIONS = len(QUESTIONS)

# Состояния беседы
GENDER, TESTING = range(2)

# ==================== ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ====================

def ensure_user_state(context: ContextTypes.DEFAULT_TYPE) -> MutableMapping[str, Any]:
    """Безопасно инициализирует состояние пользователя."""
    answers = context.user_data.get("answers")
    if not isinstance(answers, dict):
        context.user_data["answers"] = {}

    current_question = context.user_data.get("current_question")
    if not isinstance(current_question, int):
        context.user_data["current_question"] = 0

    context.user_data.setdefault("gender", None)
    return context.user_data


def clamp_question_index(question_id: int) -> int:
    """Ограничивает индекс вопроса допустимым диапазоном."""
    return max(0, min(question_id, TOTAL_QUESTIONS - 1))


def answered_count(user_answers: Dict[int, Optional[int]]) -> int:
    """Подсчитывает количество отвеченных вопросов."""
    return sum(1 for value in user_answers.values() if value is not None)


def is_test_completed(user_answers: Dict[int, Optional[int]]) -> bool:
    return answered_count(user_answers) >= TOTAL_QUESTIONS


def get_question_markup(question_id: int, user_answers: Dict[int, Optional[int]]) -> InlineKeyboardMarkup:
    """Создает клавиатуру для вопроса."""
    question_id = clamp_question_index(question_id)
    question = QUESTIONS[question_id]
    buttons = []

    selected_answer = user_answers.get(question["id"])
    for idx, _ in enumerate(question["options"]):
        emoji = "✅" if selected_answer == idx else "⚪"
        buttons.append(
            [
                InlineKeyboardButton(
                    f"{emoji} Вариант ответа {idx + 1}",
                    callback_data=f"answer_{question_id}_{idx}",
                )
            ]
        )

    nav_buttons = []
    if question_id > 0:
        nav_buttons.append(
            InlineKeyboardButton("◀ Назад", callback_data=f"nav_{question_id - 1}")
        )

    if question_id < TOTAL_QUESTIONS - 1:
        nav_buttons.append(
            InlineKeyboardButton("Вперед ▶", callback_data=f"nav_{question_id + 1}")
        )
    elif is_test_completed(user_answers):
        nav_buttons.append(
            InlineKeyboardButton("🏁 Завершить тест", callback_data="finish_test")
        )

    if nav_buttons:
        buttons.append(nav_buttons)

    return InlineKeyboardMarkup(buttons)


def get_question_text_with_options(question_id: int, user_answers: Dict[int, Optional[int]]) -> str:
    """Формирует текст вопроса с вариантами ответов."""
    question_id = clamp_question_index(question_id)
    question = QUESTIONS[question_id]

    progress = f"Вопрос {question_id + 1} из {TOTAL_QUESTIONS}"
    text_parts = [
        f"<b>{escape(progress)}</b>",
        "",
        escape(question["text"]),
        "",
    ]

    selected_answer = user_answers.get(question["id"])
    for idx, option in enumerate(question["options"]):
        emoji = "✅" if selected_answer == idx else "➡️"
        text_parts.append(
            f"{emoji} <b>Вариант {idx + 1}:</b> {escape(option['text'])}"
        )
        text_parts.append("")

    return "\n".join(text_parts).strip()


def calculate_results(user_answers: Dict[int, Optional[int]]) -> Dict[str, Any]:
    """Подсчитывает результаты теста."""
    scores: Dict[str, int] = defaultdict(int)

    for question_public_id, answer_idx in user_answers.items():
        if answer_idx is None:
            continue

        question = QUESTIONS_BY_ID.get(question_public_id)
        if question is None:
            continue

        if not 0 <= answer_idx < len(question["options"]):
            logger.warning(
                "Пропущен некорректный ответ: question_id=%s answer_idx=%s",
                question_public_id,
                answer_idx,
            )
            continue

        selected_type = question["options"][answer_idx]["type"]
        scores[selected_type] += 1

    sorted_scores = sorted(scores.items(), key=lambda item: item[1], reverse=True)

    levels = {}
    for prof_type, score in scores.items():
        if score >= 6:
            levels[prof_type] = "ярко выраженная склонность"
        elif score >= 4:
            levels[prof_type] = "устойчивая склонность"
        elif score >= 2:
            levels[prof_type] = "слабая выраженность"
        else:
            levels[prof_type] = "интерес практически отсутствует"

    return {
        "scores": dict(scores),
        "sorted_scores": sorted_scores,
        "levels": levels,
        "total_answered": answered_count(user_answers),
    }


def format_results(results: Dict[str, Any]) -> str:
    """Форматирует результаты для отправки пользователю."""
    sorted_scores = results["sorted_scores"]
    levels = results["levels"]

    if not sorted_scores:
        return "Вы не ответили ни на один вопрос."

    leading_type = sorted_scores[0]
    secondary_type = sorted_scores[1] if len(sorted_scores) > 1 else None

    lines = [
        "🎯 <b>Результаты теста Климова</b>",
        "",
        "📊 <b>Ваши баллы:</b>",
    ]

    for prof_type, score in sorted_scores:
        lines.append(
            f"• {escape(PROF_TYPES[prof_type])}: {score} баллов ({escape(levels[prof_type])})"
        )

    lines.extend(
        [
            "",
            f"🏆 <b>Ведущий тип:</b> {escape(PROF_TYPES[leading_type[0]])}",
            escape(PROF_DESCRIPTIONS[leading_type[0]]),
        ]
    )

    if secondary_type:
        lines.extend(
            [
                "",
                f"🥈 <b>Дополнительный тип:</b> {escape(PROF_TYPES[secondary_type[0]])}",
            ]
        )

    lines.extend(
        [
            "",
            f"💼 <b>Подходящие направления:</b> {escape(', '.join(PROF_EXAMPLES.get(leading_type[0], [])))}",
        ]
    )

    if secondary_type:
        lines.extend(
            [
                f"🧩 <b>Дополнительно могут подойти:</b> {escape(', '.join(PROF_EXAMPLES.get(secondary_type[0], [])))}",
            ]
        )

    lines.extend(
        [
            "",
            "🔍 <b>Интерпретация баллов:</b>",
            "• 6-8 баллов - ярко выраженная склонность",
            "• 4-5 баллов - устойчивая склонность",
            "• 2-3 балла - слабая выраженность",
            "• 0-1 балл - интерес практически отсутствует",
        ]
    )

    return "\n".join(lines)


async def safe_edit_or_send(
    update: Update,
    text: str,
    reply_markup: Optional[InlineKeyboardMarkup] = None,
) -> None:
    """Безопасно редактирует сообщение или отправляет новое."""
    query = update.callback_query
    parse_mode = ParseMode.HTML

    if query is not None:
        try:
            await query.edit_message_text(
                text=text,
                reply_markup=reply_markup,
                parse_mode=parse_mode,
            )
            return
        except BadRequest as exc:
            message_text = str(exc).lower()
            if "message is not modified" in message_text:
                return
            if "message to edit not found" in message_text:
                logger.warning("Сообщение для редактирования не найдено, отправляю новое")
            else:
                logger.warning("Не удалось отредактировать сообщение: %s", exc)
        except Forbidden as exc:
            logger.warning("Нет прав на редактирование/отправку сообщения: %s", exc)
        except TelegramError as exc:
            logger.exception("Ошибка Telegram API при редактировании сообщения: %s", exc)

        if query.message:
            await query.message.reply_text(
                text=text,
                reply_markup=reply_markup,
                parse_mode=parse_mode,
            )
            return

    if update.message is not None:
        await update.message.reply_text(
            text=text,
            reply_markup=reply_markup,
            parse_mode=parse_mode,
        )


# ==================== ОСНОВНЫЕ ОБРАБОТЧИКИ ====================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Обработчик команды /start."""
    user = update.effective_user
    context.user_data.clear()
    state = ensure_user_state(context)
    state["answers"] = {}
    state["current_question"] = 0

    first_name = escape(user.first_name or "друг")
    welcome_text = (
        f"👋 Привет, {first_name}!\n\n"
        f"Добро пожаловать в <b>Тест Климова</b> - профессиональную ориентационную методику.\n\n"
        f"В тесте {TOTAL_QUESTIONS} парных вопросов. Выбирайте тот вариант, который вам больше подходит.\n"
        f"Вы можете вернуться к предыдущим вопросам в любое время.\n\n"
        f"Нажмите кнопку ниже, чтобы начать тест!"
    )

    keyboard = [[InlineKeyboardButton("✅ Начать тест", callback_data="start_test")]]
    await update.message.reply_text(
        welcome_text,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode=ParseMode.HTML,
    )
    return ConversationHandler.END


async def start_test_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Начало теста - выбор пола."""
    query = update.callback_query
    await query.answer()

    # Инициализируем состояние и для сценариев, когда пользователь нажал кнопку
    # по старому сообщению без нового /start.
    context.user_data.clear()
    state = ensure_user_state(context)
    state["answers"] = {}
    state["current_question"] = 0

    keyboard = [
        [
            InlineKeyboardButton("🙎‍♂️ Мужской", callback_data="gender_m"),
            InlineKeyboardButton("🙎‍♀️ Женский", callback_data="gender_f"),
        ]
    ]

    await safe_edit_or_send(
        update,
        "Чтобы начать тест, выбери свой пол.",
        InlineKeyboardMarkup(keyboard),
    )
    return GENDER


async def gender_selected(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Обработчик выбора пола."""
    query = update.callback_query
    await query.answer()

    state = ensure_user_state(context)
    state["gender"] = "male" if query.data == "gender_m" else "female"
    state.setdefault("answers", {})

    return await show_question(update, context, 0)


async def show_question(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    question_id: int,
) -> int:
    """Показывает вопрос пользователю."""
    state = ensure_user_state(context)
    state["current_question"] = clamp_question_index(question_id)
    answers = state.get("answers", {})

    question_text = get_question_text_with_options(state["current_question"], answers)
    reply_markup = get_question_markup(state["current_question"], answers)

    await safe_edit_or_send(update, question_text, reply_markup)
    return TESTING


async def handle_answer(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Обработчик выбора ответа."""
    query = update.callback_query
    await query.answer()

    try:
        _, question_id_str, answer_idx_str = query.data.split("_", maxsplit=2)
        question_id = clamp_question_index(int(question_id_str))
        answer_idx = int(answer_idx_str)
    except (AttributeError, ValueError) as exc:
        logger.warning("Некорректный callback ответа: %s (%s)", getattr(query, "data", None), exc)
        await query.answer("Не удалось обработать ответ. Попробуйте ещё раз.", show_alert=True)
        return TESTING

    question = QUESTIONS[question_id]
    if not 0 <= answer_idx < len(question["options"]):
        logger.warning("Получен некорректный индекс ответа: %s", answer_idx)
        await query.answer("Некорректный вариант ответа.", show_alert=True)
        return TESTING

    state = ensure_user_state(context)
    answers = state.setdefault("answers", {})
    answers[question["id"]] = answer_idx
    state["current_question"] = question_id

    if is_test_completed(answers):
        return await finish_test(update, context)

    next_question_id = question_id + 1 if question_id < TOTAL_QUESTIONS - 1 else question_id
    return await show_question(update, context, next_question_id)


async def handle_navigation(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Обработчик навигации между вопросами."""
    query = update.callback_query
    await query.answer()

    try:
        _, question_id_str = query.data.split("_", maxsplit=1)
        question_id = clamp_question_index(int(question_id_str))
    except (AttributeError, ValueError) as exc:
        logger.warning("Некорректный callback навигации: %s (%s)", getattr(query, "data", None), exc)
        await query.answer("Не удалось открыть вопрос. Попробуйте ещё раз.", show_alert=True)
        return TESTING

    return await show_question(update, context, question_id)


async def finish_test(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Завершение теста и показ результатов."""
    query = update.callback_query
    await query.answer()

    state = ensure_user_state(context)
    user_answers = state.get("answers", {})
    current_question = state.get("current_question", 0)

    if not is_test_completed(user_answers):
        await query.answer(
            f"Нужно ответить на все {TOTAL_QUESTIONS} вопросов.",
            show_alert=True,
        )
        return await show_question(update, context, current_question)

    results = calculate_results(user_answers)
    result_text = format_results(results)
    await safe_edit_or_send(update, result_text)

    channel_message = (
        "☕ Для получения подробной информации переходите в телеграм-канал по кнопке ниже!\n\n"
        "🍪 Там вы сможете узнать, какое направление вам подходит, и получить список "
        "подходящих профессий и колледжей."
    )
    keyboard = [[InlineKeyboardButton("📎 Перейти в канал", url="https://t.me/ProffYrok")]]

    try:
        await context.bot.send_message(
            chat_id=query.message.chat_id,
            text=channel_message,
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
    except TelegramError as exc:
        logger.exception("Не удалось отправить сообщение с каналом: %s", exc)

    context.user_data.clear()
    return ConversationHandler.END


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Отмена теста."""
    if update.message is not None:
        await update.message.reply_text(
            "Тест отменён. Если захотите пройти его снова, нажмите /start"
        )
    context.user_data.clear()
    return ConversationHandler.END


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Глобальный обработчик ошибок."""
    logger.exception("Необработанная ошибка", exc_info=context.error)

    if isinstance(update, Update):
        try:
            if update.callback_query and update.callback_query.message:
                await update.callback_query.message.reply_text(
                    "Произошла временная ошибка. Попробуйте ещё раз или нажмите /start."
                )
            elif update.message:
                await update.message.reply_text(
                    "Произошла временная ошибка. Попробуйте ещё раз или нажмите /start."
                )
        except TelegramError:
            logger.exception("Не удалось отправить сообщение об ошибке пользователю")


# ==================== ГЛАВНАЯ ФУНКЦИЯ ====================

def main() -> None:
    """Запуск бота."""
    if not TOKEN:
        raise RuntimeError(
            "Не задан TELEGRAM_BOT_TOKEN. Установите токен в переменную окружения."
        )

    builder = (
        Application.builder()
        .token(TOKEN)
        .concurrent_updates(True)
        .connect_timeout(10)
        .read_timeout(20)
        .write_timeout(20)
        .pool_timeout(10)
    )

    if AIORateLimiter is not None:
        try:
            builder = builder.rate_limiter(AIORateLimiter())
            logger.info("AIORateLimiter включен")
        except RuntimeError as exc:
            logger.warning(
                "AIORateLimiter недоступен: %s. Продолжаю без него. "
                "Чтобы включить лимитер, установите python-telegram-bot с extras [rate-limiter].",
                exc,
            )

    application = builder.build()

    conv_handler = ConversationHandler(
        entry_points=[CallbackQueryHandler(start_test_callback, pattern=r"^start_test$")],
        states={
            GENDER: [
                CallbackQueryHandler(gender_selected, pattern=r"^gender_")
            ],
            TESTING: [
                CallbackQueryHandler(handle_answer, pattern=r"^answer_"),
                CallbackQueryHandler(handle_navigation, pattern=r"^nav_"),
                CallbackQueryHandler(finish_test, pattern=r"^finish_test$"),
            ],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
        name="klimov_test",
        persistent=False,
    )

    application.add_handler(CommandHandler("start", start))
    application.add_handler(conv_handler)
    application.add_error_handler(error_handler)

    logger.info("Бот запущен")
    application.run_polling(allowed_updates=Update.ALL_TYPES, drop_pending_updates=True)


if __name__ == "__main__":
    main()
