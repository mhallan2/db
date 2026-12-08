DROP TABLE IF EXISTS passport;
DROP TABLE IF EXISTS exhibit;

-- Вариант 7. Музейный учёт
CREATE TABLE exhibit (
    id SERIAL PRIMARY KEY,
    title VARCHAR(80) NOT NULL,
    collection_name VARCHAR(80),
    acquired_on DATE,
    piece_count INTEGER
);

CREATE TABLE passport (
    id SERIAL PRIMARY KEY,
    exhibit_id INTEGER NOT NULL UNIQUE REFERENCES exhibit(id),
    code VARCHAR(16) NOT NULL CHECK (code ~ '^MP-[0-9]{4}$'),
    issued_on DATE,
    keeper VARCHAR(80),
    mass_kg NUMERIC(10, 2) NOT NULL CHECK (mass_kg > 0)
);

insert into exhibit (title, collection_name, acquired_on, piece_count) values
('Ancient Vase', 'Greek Antiquities', '2020-05-15', 1),
('Medieval Sword', 'European Weapons', '2019-11-20', 1),
('Renaissance Painting', 'Italian Art', '2021-03-10', 1);

insert into passport (exhibit_id, code, issued_on, keeper, mass_kg) values
(1, 'MP-0001', '2020-05-15', 'John Doe', 2.50),
(2, 'MP-0002', '2019-11-20', 'Jane Smith', 1.80),
(3, 'MP-0003', '2021-03-10', 'Bob Johnson', 3.20);

select * from passport;
select * from exhibit;

SELECT current_database(), current_user, inet_server_port(), current_schema();
SELECT COUNT(*) FROM exhibit;


-- Вариант 7. Музейный учёт.
-- У каждого экспоната может быть одна учётная карточка с датой оформления и именем хранителя.
-- exhibit — экспонаты. Общие поля: название экспоната (title), название коллекции (collection_name), дата поступления (acquired_on).
-- passport — учётные паспорта. Общие поля: код (code), дата оформления (issued_on), хранитель (keeper).
-- Поле exhibit_id в таблице passport ссылается на exhibit.id. Значение exhibit_id обязательно и уникально, поэтому у каждой записи exhibit может быть только одна связанная запись passport.
-- В таблице exhibit поле piece_count — число предметов в комплекте. В таблице passport поле mass_kg — масса, кг. Значение mass_kg обязательно и должно быть больше нуля. Код состоит из префикса «MP-» и четырёх цифр, например MP-0001.
