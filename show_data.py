"""Prints users and history stored in PostgreSQL:  py show_data.py"""
import os, psycopg2
from dotenv import load_dotenv
load_dotenv()
conn = psycopg2.connect(os.getenv("DATABASE_URL"))
cur = conn.cursor()
print("\n--- USERS ---")
cur.execute("SELECT id, name, email, created_at FROM users ORDER BY id")
for r in cur.fetchall(): print(r)
print("\n--- HISTORY ---")
cur.execute("""SELECT p.id, u.name, p.msg_type, CASE WHEN p.is_spam THEN 'SPAM' ELSE 'SAFE' END,
               p.confidence, LEFT(p.message, 50), p.created_at
               FROM predictions p JOIN users u ON u.id = p.user_id ORDER BY p.id DESC""")
for r in cur.fetchall(): print(r)
conn.close()
