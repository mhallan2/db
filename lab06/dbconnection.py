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

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        self.close()

    def rollback_if_alive(self):
        if not self.conn.closed:
            self.conn.rollback()

    def close(self):
        self.conn.close()

    def test(self):
        try:
            with self.conn.cursor() as cur:
                cur.execute("SELECT 1")
                return cur.fetchone()[0] == 1
        except psycopg2.Error:
            return False
