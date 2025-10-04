import sqlite3, os
DB_PATH = os.getenv("DB_PATH","./demo.db")

def init_db():
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("""CREATE TABLE IF NOT EXISTS resumes(id TEXT PRIMARY KEY, name TEXT, email TEXT, phone TEXT, text TEXT)""")
    con.commit(); con.close()

def insert_resume(r):
    con = sqlite3.connect(DB_PATH); cur = con.cursor()
    cur.execute("INSERT OR REPLACE INTO resumes(id,name,email,phone,text) VALUES(?,?,?,?,?)",
                (r["id"], r.get("name"), r.get("email"), r.get("phone"), r.get("raw_text")))
    con.commit(); con.close()
