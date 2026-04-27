import psycopg2
import json
import csv
from connect import get_connection


# =============================================
# ПОИСК
# =============================================
def search_contacts():
    pattern = input("Введите имя, фамилию, email или телефон: ")
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT * FROM search_contacts(%s)", (pattern,))
        rows = cur.fetchall()
        if not rows:
            print("Ничего не найдено.")
        else:
            print(f"\n{'ID':<4} {'Имя':<15} {'Фамилия':<15} {'Email':<25} {'Группа':<10}")
            print("-" * 75)
            for row in rows:
                email = row[3] or '---'
                group = row[4] or '---'
                print(f"{row[0]:<4} {row[1]:<15} {row[2]:<15} {email:<25} {group:<10}")
    except Exception as e:
        print(f"Ошибка поиска: {e}")
    finally:
        cur.close()
        conn.close()


# =============================================
# ФИЛЬТР ПО ГРУППЕ
# =============================================
def filter_by_group():
    print("\nДоступные группы: Family, Work, Friend, Other")
    group = input("Введите группу: ")
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("""
            SELECT pb.id, pb.first_name, pb.last_name, pb.email, g.name
            FROM phonebook pb
            LEFT JOIN groups g ON g.id = pb.group_id
            WHERE g.name ILIKE %s
            ORDER BY pb.first_name
        """, (group,))
        rows = cur.fetchall()
        if not rows:
            print("Контакты не найдены в этой группе.")
        else:
            print(f"\n{'ID':<4} {'Имя':<15} {'Фамилия':<15} {'Email':<25} {'Группа':<10}")
            print("-" * 75)
            for row in rows:
                email = row[3] or '---'
                grp   = row[4] or '---'
                print(f"{row[0]:<4} {row[1]:<15} {row[2]:<15} {email:<25} {grp:<10}")
    except Exception as e:
        print(f"Ошибка: {e}")
    finally:
        cur.close()
        conn.close()


# =============================================
# ПОИСК ПО EMAIL
# =============================================
def search_by_email():
    email = input("Введите часть email (например gmail): ")
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("""
            SELECT pb.id, pb.first_name, pb.last_name, pb.email, g.name
            FROM phonebook pb
            LEFT JOIN groups g ON g.id = pb.group_id
            WHERE pb.email ILIKE %s
            ORDER BY pb.first_name
        """, (f"%{email}%",))
        rows = cur.fetchall()
        if not rows:
            print("Ничего не найдено.")
        else:
            print(f"\n{'ID':<4} {'Имя':<15} {'Фамилия':<15} {'Email':<25} {'Группа':<10}")
            print("-" * 75)
            for row in rows:
                e = row[3] or '---'
                g = row[4] or '---'
                print(f"{row[0]:<4} {row[1]:<15} {row[2]:<15} {e:<25} {g:<10}")
    except Exception as e:
        print(f"Ошибка: {e}")
    finally:
        cur.close()
        conn.close()


# =============================================
# ДОБАВИТЬ КОНТАКТ
# =============================================
def add_contact():
    first_name = input("Имя: ")
    last_name  = input("Фамилия: ")
    phone      = input("Телефон: ")
    email      = input("Email (Enter — пропустить): ") or None
    birthday   = input("День рождения (YYYY-MM-DD, Enter — пропустить): ") or None

    print("Группа: 1-Family  2-Work  3-Friend  4-Other")
    g = input("Выберите (Enter — пропустить): ")
    group_map = {"1": "Family", "2": "Work", "3": "Friend", "4": "Other"}
    group_name = group_map.get(g)

    conn = get_connection()
    cur = conn.cursor()
    try:
        # Получить group_id
        group_id = None
        if group_name:
            cur.execute("SELECT id FROM groups WHERE name=%s", (group_name,))
            row = cur.fetchone()
            if row:
                group_id = row[0]

        cur.execute("""
            INSERT INTO phonebook (first_name, last_name, phone, email, birthday, group_id)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (first_name, last_name, phone, email, birthday, group_id))
        conn.commit()
        print(f"Контакт {first_name} {last_name} добавлен!")
    except Exception as e:
        conn.rollback()
        print(f"Ошибка: {e}")
    finally:
        cur.close()
        conn.close()


# =============================================
# ДОБАВИТЬ ТЕЛЕФОН К КОНТАКТУ
# =============================================
def add_extra_phone():
    name   = input("Имя контакта: ")
    phone  = input("Новый телефон: ")
    p_type = input("Тип (home/work/mobile): ")
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("CALL add_phone(%s, %s, %s)", (name, phone, p_type))
        conn.commit()
        print(f"Номер добавлен для {name}.")
    except Exception as e:
        conn.rollback()
        print(f"Ошибка: {e}")
    finally:
        cur.close()
        conn.close()


# =============================================
# ПЕРЕМЕСТИТЬ В ГРУППУ
# =============================================
def move_to_group():
    name  = input("Имя контакта: ")
    group = input("Новая группа (Family/Work/Friend/Other): ")
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("CALL move_to_group(%s, %s)", (name, group))
        conn.commit()
        print(f"{name} перемещён в группу {group}.")
    except Exception as e:
        conn.rollback()
        print(f"Ошибка: {e}")
    finally:
        cur.close()
        conn.close()


# =============================================
# ПРОСМОТР ПО СТРАНИЦАМ
# =============================================
def paginated_view():
    print("\nСортировка: 1-По имени  2-По дню рождения  3-По дате добавления")
    s = input("Выберите (Enter = по имени): ")
    sort_map = {"1": "first_name", "2": "birthday", "3": "id"}
    sort_by = sort_map.get(s, "first_name")

    page      = 1
    page_size = 5
    conn = get_connection()
    try:
        while True:
            cur = conn.cursor()
            offset = (page - 1) * page_size
            cur.execute(f"""
                SELECT pb.id, pb.first_name, pb.last_name, pb.phone, pb.email, pb.birthday, g.name
                FROM phonebook pb
                LEFT JOIN groups g ON g.id = pb.group_id
                ORDER BY {sort_by}
                LIMIT %s OFFSET %s
            """, (page_size, offset))
            rows = cur.fetchall()
            cur.close()

            if not rows and page > 1:
                print("Больше страниц нет.")
                page -= 1
                continue

            print(f"\n--- Страница {page} ---")
            print(f"{'ID':<4} {'Имя':<12} {'Фамилия':<12} {'Телефон':<15} {'Email':<22} {'День рожд.':<12} {'Группа'}")
            print("-" * 90)
            for r in rows:
                print(f"{r[0]:<4} {r[1]:<12} {str(r[2] or ''):<12} {str(r[3] or ''):<15} {str(r[4] or ''):<22} {str(r[5] or ''):<12} {r[6] or ''}")

            cmd = input("\n[n]следующая  [p]предыдущая  [q]выход: ").lower()
            if   cmd == 'n': page += 1
            elif cmd == 'p': page = max(1, page - 1)
            elif cmd == 'q': break
    finally:
        conn.close()


# =============================================
# ЭКСПОРТ В JSON
# =============================================
def export_to_json():
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("""
            SELECT pb.id, pb.first_name, pb.last_name, pb.phone,
                   pb.email, pb.birthday::TEXT, g.name AS group_name
            FROM phonebook pb
            LEFT JOIN groups g ON g.id = pb.group_id
            ORDER BY pb.first_name
        """)
        contacts = []
        for r in cur.fetchall():
            cid = r[0]
            # Получить все телефоны контакта
            cur2 = conn.cursor()
            cur2.execute("SELECT phone, type FROM phones WHERE contact_id=%s", (cid,))
            phones = [{"phone": p[0], "type": p[1]} for p in cur2.fetchall()]
            cur2.close()

            contacts.append({
                "first_name":  r[1],
                "last_name":   r[2],
                "phone":       r[3],
                "email":       r[4],
                "birthday":    r[5],
                "group":       r[6],
                "extra_phones": phones
            })

        with open("contacts.json", "w", encoding="utf-8") as f:
            json.dump(contacts, f, indent=4, ensure_ascii=False)
        print("Экспорт завершён → contacts.json")
    except Exception as e:
        print(f"Ошибка: {e}")
    finally:
        cur.close()
        conn.close()


# =============================================
# ИМПОРТ ИЗ JSON
# =============================================
def import_from_json():
    filename = input("Имя JSON файла (Enter = contacts.json): ") or "contacts.json"
    try:
        with open(filename, "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        print(f"Файл {filename} не найден.")
        return

    conn = get_connection()
    cur = conn.cursor()
    added = skipped = overwritten = 0

    for contact in data:
        first_name = contact.get("first_name", "")
        last_name  = contact.get("last_name", "")
        phone      = contact.get("phone")
        email      = contact.get("email")
        birthday   = contact.get("birthday")
        group_name = contact.get("group")
        phones     = contact.get("extra_phones", [])

        # Найти group_id
        group_id = None
        if group_name:
            cur.execute("INSERT INTO groups(name) VALUES(%s) ON CONFLICT(name) DO NOTHING", (group_name,))
            cur.execute("SELECT id FROM groups WHERE name=%s", (group_name,))
            row = cur.fetchone()
            if row:
                group_id = row[0]

        # Проверить дубликат
        cur.execute("SELECT id FROM phonebook WHERE first_name=%s AND last_name=%s",
                    (first_name, last_name))
        existing = cur.fetchone()

        if existing:
            choice = input(f"Контакт {first_name} {last_name} уже есть. [s]пропустить / [o]перезаписать: ").lower()
            if choice == 'o':
                cid = existing[0]
                cur.execute("""
                    UPDATE phonebook SET phone=%s, email=%s, birthday=%s, group_id=%s
                    WHERE id=%s
                """, (phone, email, birthday, group_id, cid))
                cur.execute("DELETE FROM phones WHERE contact_id=%s", (cid,))
                for ph in phones:
                    cur.execute("INSERT INTO phones(contact_id,phone,type) VALUES(%s,%s,%s)",
                                (cid, ph.get("phone"), ph.get("type", "mobile")))
                overwritten += 1
            else:
                skipped += 1
        else:
            cur.execute("""
                INSERT INTO phonebook (first_name, last_name, phone, email, birthday, group_id)
                VALUES (%s,%s,%s,%s,%s,%s) RETURNING id
            """, (first_name, last_name, phone, email, birthday, group_id))
            cid = cur.fetchone()[0]
            for ph in phones:
                cur.execute("INSERT INTO phones(contact_id,phone,type) VALUES(%s,%s,%s)",
                            (cid, ph.get("phone"), ph.get("type", "mobile")))
            added += 1

    conn.commit()
    cur.close()
    conn.close()
    print(f"Импорт завершён: добавлено={added}, перезаписано={overwritten}, пропущено={skipped}")


# =============================================
# ИМПОРТ ИЗ CSV
# =============================================
def import_from_csv():
    filename = input("Имя CSV файла (Enter = contacts.csv): ") or "contacts.csv"
    try:
        with open(filename, newline='', encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)
    except FileNotFoundError:
        print(f"Файл {filename} не найден.")
        return

    conn = get_connection()
    cur = conn.cursor()
    added = skipped = 0

    for row in rows:
        first_name = row.get("first_name", "").strip()
        last_name  = row.get("last_name", "").strip()
        phone      = row.get("phone", "").strip() or None
        email      = row.get("email", "").strip() or None
        birthday   = row.get("birthday", "").strip() or None
        group_name = row.get("group", "").strip() or None
        phone_type = row.get("phone_type", "mobile").strip()

        if not first_name:
            continue

        group_id = None
        if group_name:
            cur.execute("INSERT INTO groups(name) VALUES(%s) ON CONFLICT(name) DO NOTHING", (group_name,))
            cur.execute("SELECT id FROM groups WHERE name=%s", (group_name,))
            r = cur.fetchone()
            if r:
                group_id = r[0]

        cur.execute("SELECT id FROM phonebook WHERE first_name=%s AND last_name=%s",
                    (first_name, last_name))
        existing = cur.fetchone()

        if existing:
            skipped += 1
        else:
            cur.execute("""
                INSERT INTO phonebook (first_name, last_name, phone, email, birthday, group_id)
                VALUES (%s,%s,%s,%s,%s,%s) RETURNING id
            """, (first_name, last_name, phone, email, birthday, group_id))
            cid = cur.fetchone()[0]
            if phone:
                cur.execute("INSERT INTO phones(contact_id,phone,type) VALUES(%s,%s,%s)",
                            (cid, phone, phone_type))
            added += 1

    conn.commit()
    cur.close()
    conn.close()
    print(f"CSV импорт завершён: добавлено={added}, пропущено={skipped}")


# =============================================
# ГЛАВНОЕ МЕНЮ
# =============================================
def main():
    while True:
        print("\n" + "=" * 40)
        print("       PHONEBOOK MENU")
        print("=" * 40)
        print("1.  Поиск (имя / email / телефон)")
        print("2.  Фильтр по группе")
        print("3.  Поиск по email")
        print("4.  Добавить контакт")
        print("5.  Добавить телефон к контакту")
        print("6.  Переместить контакт в группу")
        print("7.  Просмотр по страницам")
        print("8.  Экспорт в JSON")
        print("9.  Импорт из JSON")
        print("10. Импорт из CSV")
        print("0.  Выход")
        print("=" * 40)

        choice = input("Выбор: ").strip()

        if   choice == "1":  search_contacts()
        elif choice == "2":  filter_by_group()
        elif choice == "3":  search_by_email()
        elif choice == "4":  add_contact()
        elif choice == "5":  add_extra_phone()
        elif choice == "6":  move_to_group()
        elif choice == "7":  paginated_view()
        elif choice == "8":  export_to_json()
        elif choice == "9":  import_from_json()
        elif choice == "10": import_from_csv()
        elif choice == "0":
            print("Пока!")
            break
        else:
            print("Неверный выбор, попробуйте снова.")


if __name__ == "__main__":
    main()
