from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from dbtable import DbTable


@dataclass(frozen=True)
class Passport:
    id: int
    code: str
    issued_on: date | None
    keeper: str | None
    mass_kg: Decimal


class PassportTable(DbTable):
    table = "passport"
    ddl = """CREATE TABLE passport (
    id SERIAL PRIMARY KEY,
    exhibit_id INTEGER NOT NULL UNIQUE REFERENCES exhibit(id),
    code VARCHAR(16) NOT NULL CHECK (code ~ '^MP-[0-9]{4}$'),
    issued_on DATE,
    keeper VARCHAR(80),
    mass_kg NUMERIC(10, 2) NOT NULL CHECK (mass_kg > 0)
)"""

    def all_by_exhibit_id(self, exhibit_id: int) -> list[Passport]:
        with self.dbconn.conn.cursor() as cur:
            cur.execute(
                "SELECT id, code, issued_on, keeper, mass_kg "
                "FROM passport WHERE exhibit_id = %s ORDER BY id",
                (exhibit_id,),
            )
            return [Passport(*row) for row in cur.fetchall()]

    def insert_one(self, exhibit_id, code, issued_on, keeper, mass_kg):
        conn = self.dbconn.conn
        with conn, conn.cursor() as cur:
            cur.execute(
                "INSERT INTO passport (exhibit_id, code, issued_on, keeper, mass_kg) "
                "VALUES (%s, %s, %s, %s, %s)",
                (exhibit_id, code, issued_on, keeper, mass_kg),
            )

    def delete_for_exhibit(self, exhibit_id):
        conn = self.dbconn.conn
        with conn, conn.cursor() as cur:
            cur.execute("DELETE FROM passport WHERE exhibit_id=%s", (exhibit_id,))
            return cur.rowcount == 1
