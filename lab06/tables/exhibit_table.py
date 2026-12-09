from dataclasses import dataclass
from datetime import date

from dbtable import DbTable


@dataclass(frozen=True)
class Exhibit:
    id: int
    title: str
    collection_name: str | None
    acquired_on: date | None
    piece_count: int | None


class ExhibitTable(DbTable):
    table = "exhibit"
    ddl = """CREATE TABLE exhibit (
    id SERIAL PRIMARY KEY,
    title VARCHAR(80) NOT NULL,
    collection_name VARCHAR(80),
    acquired_on DATE,
    piece_count INTEGER
)"""

    def all(self):
        with self.dbconn.conn.cursor() as cur:
            cur.execute(
                "SELECT id, title, collection_name, acquired_on, piece_count FROM exhibit ORDER BY id"
            )
            return [Exhibit(*row) for row in cur.fetchall()]

    def insert_one(self, title, collection_name, acquired_on, piece_count):
        conn = self.dbconn.conn
        with conn, conn.cursor() as cur:
            cur.execute(
                "INSERT INTO exhibit (title, collection_name, acquired_on, piece_count) "
                "VALUES (%s, %s, %s, %s) RETURNING id",
                (title, collection_name, acquired_on, piece_count),
            )
            return cur.fetchone()[0]

    def update_one(self, exhibit_id, title, collection_name, acquired_on, piece_count):
        conn = self.dbconn.conn
        with conn, conn.cursor() as cur:
            cur.execute(
                "UPDATE exhibit SET title=%s, collection_name=%s, acquired_on=%s, "
                "piece_count=%s WHERE id=%s",
                (title, collection_name, acquired_on, piece_count, exhibit_id),
            )
            return cur.rowcount == 1

    def delete_with_passport(self, exhibit_id):
        conn = self.dbconn.conn
        with conn, conn.cursor() as cur:
            cur.execute("DELETE FROM passport WHERE exhibit_id=%s", (exhibit_id,))
            cur.execute("DELETE FROM exhibit WHERE id=%s", (exhibit_id,))
            return cur.rowcount == 1
