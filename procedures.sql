-- =============================================
-- Процедура 1: Добавить телефон к контакту
-- =============================================
CREATE OR REPLACE PROCEDURE add_phone(
    p_name  VARCHAR,
    p_phone VARCHAR,
    p_type  VARCHAR DEFAULT 'mobile'
)
LANGUAGE plpgsql AS $$
DECLARE
    v_id INTEGER;
BEGIN
    IF p_type NOT IN ('home', 'work', 'mobile') THEN
        RAISE EXCEPTION 'Тип должен быть: home, work или mobile';
    END IF;

    SELECT id INTO v_id FROM phonebook WHERE first_name = p_name;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Контакт "%" не найден', p_name;
    END IF;

    INSERT INTO phones (contact_id, phone, type)
    VALUES (v_id, p_phone, p_type);

    RAISE NOTICE 'Телефон "%" добавлен к "%"', p_phone, p_name;
END;
$$;


-- =============================================
-- Процедура 2: Переместить контакт в группу
-- =============================================
CREATE OR REPLACE PROCEDURE move_to_group(
    p_name       VARCHAR,
    p_group_name VARCHAR
)
LANGUAGE plpgsql AS $$
DECLARE
    v_contact_id INTEGER;
    v_group_id   INTEGER;
BEGIN
    INSERT INTO groups (name)
    VALUES (p_group_name)
    ON CONFLICT (name) DO NOTHING;

    SELECT id INTO v_group_id FROM groups WHERE name = p_group_name;

    SELECT id INTO v_contact_id FROM phonebook WHERE first_name = p_name;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Контакт "%" не найден', p_name;
    END IF;

    UPDATE phonebook SET group_id = v_group_id WHERE id = v_contact_id;

    RAISE NOTICE 'Контакт "%" перемещён в группу "%"', p_name, p_group_name;
END;
$$;


-- =============================================
-- Функция: Поиск по имени, email, телефону
-- =============================================
CREATE OR REPLACE FUNCTION search_contacts(p_query TEXT)
RETURNS TABLE (
    id         INTEGER,
    first_name VARCHAR,
    last_name  VARCHAR,
    email      VARCHAR,
    group_name VARCHAR
)
LANGUAGE plpgsql AS $$
BEGIN
    RETURN QUERY
    SELECT
        pb.id,
        pb.first_name,
        pb.last_name,
        pb.email,
        g.name AS group_name
    FROM phonebook pb
    LEFT JOIN groups g ON g.id = pb.group_id
    LEFT JOIN phones p ON p.contact_id = pb.id
    WHERE
        pb.first_name ILIKE '%' || p_query || '%'
        OR pb.last_name  ILIKE '%' || p_query || '%'
        OR pb.email      ILIKE '%' || p_query || '%'
        OR p.phone       ILIKE '%' || p_query || '%'
    GROUP BY pb.id, pb.first_name, pb.last_name, pb.email, g.name
    ORDER BY pb.first_name;
END;
$$;
