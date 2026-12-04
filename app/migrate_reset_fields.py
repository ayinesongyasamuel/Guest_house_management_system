import sqlite3
 
conn = sqlite3.connect("guesthouse.db")
cur = conn.cursor()
 
for col, col_type in [
    ("email", "VARCHAR(120)"),
    ("phone", "VARCHAR(32)"),
    ("reset_token", "VARCHAR(10)"),
    ("reset_token_expires_at", "DATETIME"),
]:
    try:
        cur.execute(f"ALTER TABLE users ADD COLUMN {col} {col_type}")
        print(f"Added {col}")
    except sqlite3.OperationalError as e:
        print(f"Skipped {col}: {e}")
 
conn.commit()
conn.close()
