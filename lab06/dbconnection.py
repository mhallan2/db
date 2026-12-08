import psycopg2


class DbConnection:
    def __init__(self, config):
        self.conn = psycopg2.connect(
            dbname=config.dbname,
            user=config.user,
            password=config.password,
            host=config.host,
            port=config.port,
            connect_timeout=5,
        )

    def close(self):
        self.conn.close()

    def test(self):
        conn = self.conn
        with conn, conn.cursor() as cur:
            cur.execute("SELECT 1")
            return cur.fetchone()[0] == 1
