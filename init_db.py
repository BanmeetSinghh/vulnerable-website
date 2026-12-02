import sqlite3

conn = sqlite3.connect("shop.db")
c = conn.cursor()

c.execute("""
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    description TEXT,
    price REAL NOT NULL
)
""")

products = [
    ("Wireless Mouse", "Ergonomic 2.4GHz mouse", 599),
    ("Mechanical Keyboard", "Blue switch, RGB", 2499),
    ("USB-C Cable", "1 meter fast charging", 299),
    ("Laptop Stand", "Adjustable aluminium stand", 899),
    ("Headphones", "Over-ear, noise isolation", 1799),
]
c.executemany("INSERT INTO products (name, description, price) VALUES (?, ?, ?)", products)

conn.commit()
conn.close()
print("Database ready")