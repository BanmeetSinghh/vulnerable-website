import sqlite3

conn = sqlite3.connect("shop.db")
c = conn.cursor()

c.execute("""
CREATE TABLE IF NOT EXISTS reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER NOT NULL,
    username TEXT NOT NULL,
    comment TEXT NOT NULL
)
""")

conn.commit()
conn.close()
print("Reviews table ready")