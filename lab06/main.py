import re
from datetime import date
from decimal import Decimal

import psycopg2
from psycopg2 import errors

from dbconnection import DbConnection
from project_config import ProjectConfig
from tables.exhibit_table import ExhibitTable
from tables.passport_table import PassportTable


def read_text(prompt, maximum, required=False):
    while True:
        value = input(prompt).strip()

        if required and not value:
            print("Поле обязательно. Повторите ввод.")
        elif len(value) > maximum:
            print(f"Допустимо не более {maximum} символов. Повторите ввод.")
        elif "\x00" in value:
            print("Нулевой символ недопустим. Повторите ввод.")
        else:
            return value or None


def read_date(prompt):
    while True:
        value = input(prompt).strip()

        if not value:
            return None

        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
            print("Введите дату в формате ГГГГ-ММ-ДД или оставьте поле пустым.")
            continue

        try:
            return date.fromisoformat(value)
        except ValueError:
            print("Такой даты не существует. Повторите ввод.")


def read_count(prompt):
    while True:
        value = input(prompt).strip()

        if not value:
            return None

        if not re.fullmatch(r"[0-9]{1,10}", value):
            print("Введите целое неотрицательное число до 2147483647.")
            continue

        number = int(value)

        if number > 2147483647:
            print("Число слишком большое: максимум 2147483647.")
            continue

        return number


def read_mass(prompt):
    while True:
        value = input(prompt).strip().replace(",", ".")

        if not re.fullmatch(r"[0-9]{1,8}(?:\.[0-9]{1,2})?", value):
            print(
                "Введите положительное число: не более 8 цифр до запятой и 2 после неё."
            )
            continue

        number = Decimal(value)

        if number <= 0:
            print("Масса должна быть больше нуля.")
            continue

        return number


def read_code(prompt):
    while True:
        value = input(prompt).strip()

        if re.fullmatch(r"MP-[0-9]{4}", value):
            return value

        print("Код должен состоять из MP- и четырёх цифр, например MP-0001.")


def read_exhibit_values():
    return (
        read_text("Название экспоната: ", 80, required=True),
        read_text("Коллекция (пусто — не указано): ", 80),
        read_date("Дата поступления ГГГГ-ММ-ДД (пусто — не указано): "),
        read_count("Количество предметов (пусто — не указано): "),
    )


def read_passport_values():
    return (
        read_code("Код паспорта (например, MP-0001): "),
        read_date("Дата оформления ГГГГ-ММ-ДД (пусто — не указано): "),
        read_text("Хранитель (пусто — не указано): ", 80),
        read_mass("Масса в кг (до двух знаков после запятой): "),
    )


def display(value):
    return "—" if value is None else str(value)


def choose(rows, label):
    if not rows:
        print("Список пуст.")
        return None

    while True:
        value = input(f"Номер {label} (0 — отмена): ").strip()

        if not value.isascii() or not value.isdecimal():
            print("Введите номер строки из списка.")
            continue

        number = int(value)

        if number == 0:
            return None

        if number > len(rows):
            print("Такого номера в списке нет.")
            continue

        return rows[number - 1]  # Возвращается объект Exhibit или Passport


def report_database_error(exc):
    if isinstance(exc, errors.UniqueViolation):
        print("У этого экспоната уже есть паспорт.")
    elif isinstance(exc, errors.ForeignKeyViolation):
        print("Связанный экспонат отсутствует или запись используется другими данными.")
    elif isinstance(exc, errors.CheckViolation):
        print("Проверьте код паспорта и массу: данные нарушают ограничение таблицы.")
    elif isinstance(exc, errors.NotNullViolation):
        print("Не заполнено обязательное поле.")
    elif isinstance(exc, errors.StringDataRightTruncation):
        print("Текст превышает допустимую длину поля.")
    elif isinstance(exc, errors.NumericValueOutOfRange):
        print("Число не помещается в поле базы данных.")
    elif isinstance(exc, errors.UndefinedTable):
        print("Таблицы ещё не созданы. Создайте их через SQL-файл или меню.")
    elif isinstance(exc, errors.InsufficientPrivilege):
        print("У пользователя PostgreSQL недостаточно прав для этой операции.")
    elif isinstance(exc, psycopg2.OperationalError):
        print("Соединение с PostgreSQL потеряно или сервер недоступен.")
    else:
        print("Операция с базой не выполнена. Проверьте структуру таблиц и права.")


# Отображение экспонатов и паспортов, а также обработка действий пользователя в меню.


def show_passports(rows):
    if not rows:
        print("Паспорт отсутствует.")

    for number, passport in enumerate(rows, 1):
        print(
            f"{number}. {passport.code} | "
            f"оформлен: {display(passport.issued_on)} | "
            f"хранитель: {display(passport.keeper)} | "
            f"масса: {passport.mass_kg} кг"
        )


def passport_menu(passports, selected_exhibit):
    while True:
        rows = passports.all_by_exhibit_id(selected_exhibit.id)
        print(f"\nПаспорт экспоната: {selected_exhibit.title}")
        show_passports(rows)
        print("1 — добавить; 2 — удалить; 0 — назад")

        action = input("> ").strip()
        if action == "0":
            return

        handle_passport_action(action, passports, selected_exhibit.id, rows)


def exhibit_menu(exhibits, passports):
    while True:
        rows = exhibits.all()
        show_exhibits(rows)
        print("\n1 — добавить; 2 — изменить; 3 — удалить; 4 — паспорта; 0 — назад")

        action = input("> ").strip()
        if action == "0":
            return

        handle_exhibit_action(action, exhibits, passports, rows)


def show_exhibits(rows):
    print("\nЭкспонаты:")
    if not rows:
        print("  Список пуст.")

    for number, exhibit in enumerate(rows, 1):
        print(
            f"{number}. {exhibit.title} | "
            f"коллекция: {display(exhibit.collection_name)} | "
            f"поступление: {display(exhibit.acquired_on)} | "
            f"предметов: {display(exhibit.piece_count)}"
        )


def handle_passport_action(action, passports, exhibit_id, rows):
    match action:
        case "1":
            if rows:
                print("У экспоната уже есть паспорт.")
                return

            passports.insert_one(exhibit_id, *read_passport_values())
            print("Паспорт добавлен.")

        case "2":
            if choose(rows, "паспорта") is None:
                return

            if input("Удалить паспорт? Введите да: ").strip().lower() != "да":
                print("Удаление отменено.")
                return

            deleted = passports.delete_for_exhibit(exhibit_id)
            print("Паспорт удалён." if deleted else "Паспорт уже отсутствует.")

        case _:
            print("Выберите пункт меню.")


def handle_exhibit_action(action, exhibits, passports, rows):
    match action:
        case "1":
            exhibits.insert_one(*read_exhibit_values())
            print("Экспонат добавлен.")

        case "2" | "3" | "4":
            selected = choose(rows, "экспоната")
            if selected is None:
                return

            match action:
                case "2":
                    print("Введите новые значения всех полей:")
                    updated = exhibits.update_one(selected.id, *read_exhibit_values())
                    print(
                        "Экспонат изменён." if updated else "Экспонат уже отсутствует."
                    )

                case "3":
                    print("При удалении экспоната будет удалён и его паспорт.")
                    answer = input("Подтвердите удаление: введите да: ")
                    if answer.strip().lower() != "да":
                        print("Удаление отменено.")
                        return

                    deleted = exhibits.delete_with_passport(selected.id)
                    print(
                        "Экспонат удалён." if deleted else "Экспонат уже отсутствует."
                    )

                case "4":
                    passport_menu(passports, selected)

        case _:
            print("Выберите пункт меню.")


# Сброс таблиц


def reset_tables(connection, exhibits, passports):
    print("ВНИМАНИЕ: данные таблиц exhibit и passport будут удалены.")

    confirmation = input("Для подтверждения введите УДАЛИТЬ: ").strip()

    if confirmation != "УДАЛИТЬ":
        print("Операция отменена.")
        return

    conn = connection.conn

    with conn, conn.cursor() as cur:
        cur.execute("DROP TABLE IF EXISTS passport")
        cur.execute("DROP TABLE IF EXISTS exhibit")
        cur.execute(exhibits.ddl)
        cur.execute(passports.ddl)

    print("Таблицы созданы заново и пока пусты.")


# Консольное меню для работы с таблицами exhibit и passport, а также проверки соединения с базой данных.


def read_action():
    try:
        return input("> ").strip()
    except EOFError:
        return None


def handle_action(action, connection, exhibits, passports):
    match action:
        case "1":
            exhibit_menu(exhibits, passports)

        case "2":
            reset_tables(connection, exhibits, passports)

        case "3":
            for table in (exhibits, passports):
                print(
                    table.creation_sql() or f"Таблица {table.table_name()} не найдена."
                )

        case "4":
            if connection.test():
                print("Соединение работает.")
            else:
                print("Соединение не проверено.")

        case _:
            print("Выберите пункт меню.")


MENU = (
    "\n1 — экспонаты; 2 — сброс и создание таблиц; "
    "3 — SQL создания таблиц; 4 — проверка соединения; 0 — выход"
)


def run_menu(connection, exhibits, passports) -> int:
    while True:
        print(MENU)
        action = read_action()

        if action in (None, "0"):
            return 0

        try:
            handle_action(
                action,
                connection,
                exhibits,
                passports,
            )
        except psycopg2.Error as exc:
            connection.rollback_if_alive()
            report_database_error(exc)

            if connection.conn.closed:
                return 1


def main() -> int:
    try:
        connection = DbConnection(ProjectConfig())
    except (OSError, ValueError, KeyError) as exc:
        print(f"Не удалось прочитать настройки: {exc}")
        return 1
    except psycopg2.Error as exc:
        report_database_error(exc)
        print("Проверьте host, port, dbname, user и пароль в config.yaml.")
        return 1

    with connection:
        exhibits = ExhibitTable(connection)
        passports = PassportTable(connection)

        try:
            return run_menu(connection, exhibits, passports)
        except (KeyboardInterrupt, EOFError):
            print("\nРабота завершена.")
            return 0


if __name__ == "__main__":
    main()
