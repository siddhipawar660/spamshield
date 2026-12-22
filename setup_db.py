"""Creates the tables. Run once:  py setup_db.py"""
import os, psycopg2
from dotenv import load_dotenv
load_dotenv()
url = os.getenv("DATABASE_URL")
print("Connecting to:", url)
conn = psycopg2.connect(url)
with conn, conn.cursor() as cur:
    cur.execute(open("schema.sql", encoding="utf-8").read())
    cur.execute("select table_name from information_schema.tables where table_schema='public'")
    print("DONE. Tables:", cur.fetchall())
conn.close()
