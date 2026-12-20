"""Local catalogue retrieval and deterministic, clearly labelled offline examples."""
import re
from sqlalchemy import select
from models import Course
from privacy import PRIVATE

ALIASES = {
    "anime-sakuga": "аниме аниме-анимация сакуга сакугаға анимация анимацияны анимеға sakuga",
    "ai-filmmaking": "кино фильм режиссура filmmaking",
    "ai-video": "видео генерация промпт промпты промптинг",
    "character-design": "персонаж персонажей кейіпкер дизайн",
    "digital-art": "рисовать рисунок сурет салу живопись",
    "godot-game": "годот игра игры ойын ойындар gdscript",
    "video-editing": "монтаж cinematography оператор",
    "web-development": "сайт веб сайты веб-разработка html css javascript",
    "ai-ml": "ии жі нейросеть интеллект обучение модель машинное машиналық",
    "cybersecurity": "кибербезопасность защита қауіпсіздік киберқауіпсіздік",
    "machine-learning": "python датасет",
    "backend-fastapi": "программирование код бағдарламалау питон python функция функции function",
    "databases-postgresql": "базы запрос sql дерекқор",
    "modern-frontend": "реакт компоненты frontend",
}
SKIP = set("the a for explain my me with from i an on and of is how to this course plan please in design "
           "a about small example examples first simple session sessions make minute minutes using want have learn learning give beginner recommend хочу мне по о как курс на и что это для с в мен маған оқу үйрену туралы".split())


def topics(db, query, lesson):
    words = set(re.findall(r"[\w+#]+", query.lower())) - SKIP
    candidates = []
    for row in db.scalars(select(Course).order_by(Course.id).limit(1000)):
        if PRIVATE.search(row.title+" "+row.description+" "+row.id):
            continue
        terms = set(re.findall(r"[\w+#]+", (row.title+" "+ALIASES.get(row.id, "")).lower()))
        score = 6*len(words & terms) + len(words & set(re.findall(r"\w+", row.description.lower())))
        if lesson and lesson.course_id == row.id:
            score += 10000
        if score:
            candidates.append((score, dict(id=row.id, title=row.title, level=row.level,
                                           description=row.description[:280])))
    return [c for _, c in sorted(candidates, key=lambda pair: -pair[0])[:3]]


def mock_answer(question, language, records):
    q = question.lower()
    if language == "auto":
        language = "kk" if re.search("[әғқңөұүһі]|сәлем|қазақ", q) else "ru" if re.search("[а-яё]", q) else "en"

    def t(en, ru, kk):
        return {"en": en, "ru": ru, "kk": kk}[language]

    courses = records["courses"]
    focus = records.get("lesson")
    lead = courses[0]["title"] if courses else t("Study session", "Учебная сессия", "Оқу сабағы")
    if focus:
        lead = focus["title"]
    answer = ["## " + lead]
    if focus:
        answer.append(t("Lesson notes", "Материал урока", "Сабақ жазбалары") + ": " + focus["notes"])
    if re.search(r"python|питон|функци|function|код|бағдарлама", q):
        answer += [t("A function names a reusable calculation. Here the argument is a list and the return value is its mean.",
                     "Функция задаёт вычисление, которое можно повторять. Аргумент здесь — список, результат — среднее значение.",
                     "Функция есептеуді қайта қолдануға мүмкіндік береді. Аргумент — тізім, нәтиже — орташа мән."),
                   "```python\ndef mean(values):\n    if not values:\n        return None\n    return sum(values) / len(values)\n\nprint(mean([2, 4, 6]))  # 4.0\n```",
                   t("What happens for an empty list?", "Что вернёт функция для пустого списка?", "Бос тізім үшін қандай нәтиже шығады?")]
    elif courses and courses[0]["id"] == "anime-sakuga":
        answer.append(t("Timing controls how long a movement lasts. Spacing controls the distance between drawings. Keep the frame rate fixed and cluster poses at the top of a jump to suggest weight.",
                        "Тайминг задаёт длительность движения. Расстояние между позами определяет скорость. Сблизь позы у вершины прыжка при той же частоте кадров, чтобы показать замедление.",
                        "Тайминг қимылдың ұзақтығын анықтайды. Позалардың арасы жылдамдыққа әсер етеді. Секіру баяу көрінуі үшін ең жоғарғы нүктедегі позаларды жақындат."))
    elif courses and not focus:
        answer.append(t("Start with this catalog objective", "Начни с этой цели курса", "Курстың мына мақсатынан баста") +
                      " — " + courses[0]["description"])
    elif not focus:
        answer.append(t("Which topic and goal should we work on? Try Python functions, Godot or animation.",
                        "Какую тему и цель разберём? Например, функции Python, Godot или анимацию.",
                        "Қай тақырыпты талдаймыз? Мысалы, Python функциялары, Godot немесе анимация."))
    if re.search("plan|план|жоспар|roadmap", q):
        m = re.search(r"(\d{1,3})\s*(?:min|мин)", q)
        minutes = min(180, max(5, int(m[1]))) if m else 30
        answer.append(t("**Three sessions**", "**Три занятия**", "**Үш сабақ**") +
                      f" · {minutes} " + t("min each", "мин каждое", "минуттан") + "\n" +
                      t("1. Learn one idea and write an example.\n2. Make a small project without notes.\n3. Test one edge case and explain the result.",
                        "1. Разбери одну идею и запиши пример.\n2. Собери мини-проект без подсказок.\n3. Проверь крайний случай и объясни результат.",
                        "1. Бір ұғымды зерттеп, мысал жаз.\n2. Көмексіз шағын жоба жаса.\n3. Шеткі жағдайды тексеріп, нәтижені түсіндір."))
    if courses:
        answer.append(t("**Explore next**", "**Курсы по теме**", "**Тақырыпқа сай курстар**") + "\n" +
                      "\n".join(f"- [{c['title']}](/courses/{c['id']})" for c in courses))
    return "\n\n".join(answer)
