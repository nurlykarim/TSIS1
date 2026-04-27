-- =============================================
-- 1. Удаляем старое (если было)
-- =============================================
DROP TABLE IF EXISTS phones CASCADE;
DROP TABLE IF EXISTS phonebook CASCADE;
DROP TABLE IF EXISTS groups CASCADE;

-- =============================================
-- 2. Таблица групп
-- =============================================
CREATE TABLE groups (
    id   SERIAL PRIMARY KEY,
    name VARCHAR(50) UNIQUE NOT NULL
);

INSERT INTO groups (name) VALUES
    ('Family'),
    ('Work'),
    ('Friend'),
    ('Other');

-- =============================================
-- 3. Основная таблица контактов
-- =============================================
CREATE TABLE phonebook (
    id         SERIAL PRIMARY KEY,
    first_name VARCHAR(50)  NOT NULL,
    last_name  VARCHAR(50),
    phone      VARCHAR(20),
    email      VARCHAR(100),
    birthday   DATE,
    group_id   INTEGER REFERENCES groups(id)
);

-- =============================================
-- 4. Таблица телефонов (много номеров на контакт)
-- =============================================
CREATE TABLE phones (
    id         SERIAL PRIMARY KEY,
    contact_id INTEGER NOT NULL REFERENCES phonebook(id) ON DELETE CASCADE,
    phone      VARCHAR(20) NOT NULL,
    type       VARCHAR(10) CHECK (type IN ('home', 'work', 'mobile'))
);
