import re
from datetime import date
from decimal import Decimal, InvalidOperation

import psycopg2
from psycopg2 import errors

from dbconnection import DbConnection
from project_config import ProjectConfig
from tables.exhibit_table import ExhibitTable
from tables.passport_table import PassportTable


def text(prompt, maximum, required=False):
    while True:
        value = input(prompt).strip()
        if required and not value:
            print("Поле обязательно. Повторите ввод.")
        elif len(value) > maximum:
            print(f"Не более {maximum} символов. Повторите ввод.")
        elif "\x00" in value:
            print("Нулевой символ недопустим. Повторите ввод.")
        else:
            return value if value else None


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


def read_count():
    while True:
        value = input("Количество предметов (пусто — не указано): ").strip()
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


def read_mass():
    while True:
        value = (
            input("Масса в кг (до двух знаков после запятой): ")
            .strip()
            .replace(",", ".")
        )
        if not re.fullmatch(r"[0-9]{1,8}(?:\.[0-9]{1,2})?", value):
            print(
                "Введите положительное число с максимум 8 цифрами до запятой и 2 после неё."
            )
            continue
        try:
            number = Decimal(value)
        except InvalidOperation:
            print("Некорректная масса.")
            continue
        if number <= 0:
            print("Масса должна быть больше нуля.")
            continue
        return number


def read_code():
    while True:
        value = input("Код паспорта (например, MP-0001): ").strip()
        if re.fullmatch(r"MP-[0-9]{4}", value):
            return value
        print("Код должен состоять из MP- и четырёх цифр.")


def exhibit_values():
    return (
        text("Название экспоната: ", 80, required=True),
        text("Коллекция (пусто — не указано): ", 80),
        read_date("Дата поступления ГГГГ-ММ-ДД (пусто — не указано): "),
        read_count(),
    )


def display(value):
    return "—" if value is None else str(value)


def choose(rows, label):
    if not rows:
        print("Список пуст.")
        return None
    while True:
        value = input(f"Номер {label} (0 — отмена): ").strip()
        if not re.fullmatch(r"[0-9]{1,9}", value):
            print("Введите номер строки из списка.")
            continue
        number = int(value)
        if number == 0:
            return None
        if number > len(rows):
            print("Такого номера в списке нет.")
            continue
        return rows[number - 1]


def show_exhibits(rows):
    print("\nЭкспонаты:")
    if not rows:
        print("  Список пуст.")
    for i, row in enumerate(rows, 1):
        _, title, collection, acquired, count = row
        print(
            f"{i}. {title} | коллекция: {display(collection)} | "
            f"поступление: {display(acquired)} | предметов: {display(count)}"
        )


def show_passports(rows):
    if not rows:
        print("Паспорт отсутствует.")
    for i, (_, code, issued, keeper, mass) in enumerate(rows, 1):
        print(
            f"{i}. {code} | оформлен: {display(issued)} | "
            f"хранитель: {display(keeper)} | масса: {mass} кг"
        )


def report_database_error(exc):
    if isinstance(exc, errors.UniqueViolation):
        print(
            "Паспорт для этого экспоната уже существует или нарушена уникальность записи."
        )
    elif isinstance(exc, errors.ForeignKeyViolation):
        print(
            "Связанный экспонат отсутствует либо запись используется другими данными."
        )
    elif isinstance(exc, errors.CheckViolation):
        print("Данные нарушают ограничение таблицы: проверьте код паспорта и массу.")
    elif isinstance(exc, errors.NotNullViolation):
        print("Не заполнено обязательное поле.")
    elif isinstance(exc, errors.StringDataRightTruncation):
        print("Текст превышает допустимую длину поля.")
    elif isinstance(exc, errors.NumericValueOutOfRange):
        print("Число не помещается в поле базы данных.")
    elif isinstance(exc, errors.UndefinedTable):
        print(
            "Таблицы ещё не созданы. Выполните SQL-файл варианта или инициализируйте таблицы через меню."
        )
    elif isinstance(exc, errors.InsufficientPrivilege):
        print("У пользователя PostgreSQL недостаточно прав для этой операции.")
    elif isinstance(exc, psycopg2.OperationalError):
        print("Соединение с PostgreSQL потеряно или сервер недоступен.")
    else:
        print(
            "Операция с базой не выполнена. Проверьте структуру таблиц и права пользователя."
        )


def passport_menu(passports, selected):
    exhibit_id, title = selected[0], selected[1]
    while True:
        print(f"\nПаспорта экспоната: {title}")
        rows = passports.all_by_exhibit_id(exhibit_id)
        show_passports(rows)
        print("1 — добавить паспорт; 2 — удалить паспорт; 0 — назад")
        action = input("> ").strip()
        if action == "0":
            return
        if action == "1":
            if rows:
                print("У экспоната уже есть паспорт. Сначала удалите существующий.")
                continue
            code = read_code()
            issued = read_date("Дата оформления ГГГГ-ММ-ДД (пусто — не указано): ")
            keeper = text("Хранитель (пусто — не указано): ", 80)
            mass = read_mass()
            passports.insert_one(exhibit_id, code, issued, keeper, mass)
            print("Паспорт добавлен.")
        elif action == "2":
            if choose(rows, "паспорта") is None:
                continue
            if input("Удалить паспорт? Введите да: ").strip().lower() == "да":
                print(
                    "Паспорт удалён."
                    if passports.delete_for_exhibit(exhibit_id)
                    else "Паспорт уже отсутствует."
                )
        else:
            print("Выберите пункт меню.")


def exhibit_menu(exhibits, passports):
    while True:
        rows = exhibits.all()
        show_exhibits(rows)
        print("\n1 — добавить; 2 — изменить; 3 — удалить; 4 — паспорта; 0 — назад")
        action = input("> ").strip()
        if action == "0":
            return
        if action == "1":
            exhibits.insert_one(*exhibit_values())
            print("Экспонат добавлен.")
        elif action in ("2", "3", "4"):
            selected = choose(rows, "экспоната")
            if selected is None:
                continue
            if action == "2":
                print("Введите новые значения всех полей:")
                success = exhibits.update_one(selected[0], *exhibit_values())
                print("Экспонат изменён." if success else "Экспонат уже отсутствует.")
            elif action == "3":
                print(
                    "При удалении экспоната будет удалён и его паспорт, если он есть."
                )
                if input("Подтвердите удаление: введите да: ").strip().lower() == "да":
                    success = exhibits.delete_with_passport(selected[0])
                    print(
                        "Экспонат удалён." if success else "Экспонат уже отсутствует."
                    )
            else:
                passport_menu(passports, selected)
        else:
            print("Выберите пункт меню.")


def reset_tables(connection, exhibits, passports):
    print("ВНИМАНИЕ: данные таблиц exhibit и passport будут удалены.")
    if input("Для подтверждения введите УДАЛИТЬ: ").strip() != "УДАЛИТЬ":
        print("Операция отменена.")
        return
    # Вся операция выполняется в одной транзакции: при ошибке всё откатится.
    conn = connection.conn
    with conn, conn.cursor() as cur:
        cur.execute("DROP TABLE IF EXISTS passport")
        cur.execute("DROP TABLE IF EXISTS exhibit")
        cur.execute(exhibits.ddl)
        cur.execute(passports.ddl)
    print("Таблицы созданы заново и пока пусты.")


def main():
    try:
        config = ProjectConfig()
        connection = DbConnection(config)
    except (OSError, ValueError, KeyError) as exc:
        print(f"Не удалось прочитать настройки: {exc}")
        return
    except psycopg2.Error as exc:
        report_database_error(exc)
        print("Проверьте host, port, dbname, user и пароль в config.yaml.")
        return

    exhibits = ExhibitTable(connection)
    passports = PassportTable(connection)
    try:
        while True:
            print(
                "\n1 — экспонаты; 2 — сброс и создание таблиц; "
                "3 — SQL создания таблиц; 4 — проверка соединения; 0 — выход"
            )
            action = input("> ").strip()
            try:
                if action == "0":
                    break
                if action == "1":
                    exhibit_menu(exhibits, passports)
                elif action == "2":
                    reset_tables(connection, exhibits, passports)
                elif action == "3":
                    for table in (exhibits, passports):
                        print(
                            table.creation_sql()
                            or f"Таблица {table.table_name()} не найдена."
                        )
                elif action == "4":
                    print(
                        "Соединение работает."
                        if connection.test()
                        else "Соединение не проверено."
                    )
                else:
                    print("Выберите пункт меню.")
            except psycopg2.Error as exc:
                connection.conn.rollback()
                report_database_error(exc)
                if connection.conn.closed:
                    break
    except (EOFError, KeyboardInterrupt):
        print("\nРабота завершена.")
    finally:
        connection.close()


if __name__ == "__main__":
    main()
