import sqlite3

conn = sqlite3.connect("shop.db")
c = conn.cursor()

c.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    role TEXT DEFAULT 'user'
)
""")

c.execute("INSERT OR IGNORE INTO users (username, password, role) VALUES ('admin', 'admin123', 'admin')")
c.execute("INSERT OR IGNORE INTO users (username, password, role) VALUES ('test', 'test123', 'user')")

conn.commit()
conn.close()
print("Users table ready")