"""Небольшая самостоятельная история двух этажей. Состояние хранится в Hero.quest."""

from .data import CHESTS


def stage(hero):
    return hero.quest.get(str(hero.floor), 0)


def set_stage(hero, value):
    hero.quest[str(hero.floor)] = value


def advance(hero):
    """Цели засчитываются и тогда, когда игрок выполнил их заранее."""
    current = stage(hero)
    if current == 6 and any(
        f"{hero.floor}:{i}" in hero.opened for i in range(len(CHESTS))
    ):
        set_stage(hero, 7)
    elif current == 8 and hero.floor in hero.minis:
        set_stage(hero, 9)
    elif current == 10 and hero.floor in hero.cleared:
        set_stage(hero, 11)
    return stage(hero) != current


def status(hero):
    current = stage(hero)
    if 1 <= current <= 3:
        return f"Зачистка: {current - 1} / 3"
    return {
        0: "Поговорите с Каем",
        4: "Награда у Кая",
        5: "Узнайте о руинах у Кая",
        6: "Откройте сундук в руинах",
        7: "Вернитесь с находкой",
        8: "Одолейте мини-босса",
        9: "Доложите Каю",
        10: "Победите стража этажа",
        11: "Вернитесь к Каю",
        12: "Путь искателя завершён",
    }.get(current, "Поговорите с Каем")


def dialogue(session):
    hero = session.hero
    advance(hero)
    current = stage(hero)
    if current == 0:
        set_stage(hero, 1)
        return (
            "Путь к верхнему этажу закрыт печатью стража. Сначала помоги "
            "поселению: одолей трёх чудовищ на тропах."
        )
    if 1 <= current <= 3:
        return f"Побеждено: {current - 1} из 3. Не вступай в бой сразу со всей стаей."
    if current == 4:
        set_stage(hero, 5)
        hero.gain(75 if hero.floor == 1 else 120, 40)
        hero.potions += 2
        session.notify("Награда: опыт, 40 золота, 2 зелья.")
        return "Спасибо! Возьми награду. Если готов исследовать руины, поговори со мной ещё раз."
    if current == 5:
        set_stage(hero, 6)
        advance(hero)
        return "В старых сундуках сохранились сведения о печати. Найди один из них и возвращайся."
    if current == 6:
        return "Осмотри сундуки на карте. Мне нужна любая находка из руин."
    if current == 7:
        set_stage(hero, 8)
        hero.gain(45 if hero.floor == 1 else 65, 20)
        hero.potions += 1
        advance(hero)
        return (
            "Запись указывает на хранителя троп. Одолей мини-босса, "
            "чтобы проверить свою готовность к стражу. Награда за находку получена."
        )
    if current == 8:
        return "Мини-босс отмечен на карте. Изучи ритм его атак и не трать энергию впустую."
    if current == 9:
        set_stage(hero, 10)
        hero.gain(55 if hero.floor == 1 else 80, 25)
        hero.potions += 1
        advance(hero)
        return "Ты готов к испытанию. Вход в зал стража — у дальних руин. Победа откроет печать."
    if current == 10:
        return "Страж ждёт в отдельном зале. Подготовь экипировку и запас зелий."
    if current == 11:
        set_stage(hero, 12)
        hero.gain(70 if hero.floor == 1 else 100, 50)
        return "Печать снята! Спасибо, искатель. Награда: опыт и 50 золота."
    return "Путь искателя на этом этаже завершён. Ты можешь продолжить исследования."
