import sqlite3
import hashlib

# Path to your SQLite database
db_path = r'C:\Users\STUDENT\Desktop\lavisco-main\cks flask project two-three\app.db'

def hash_password(password):
    # Simple SHA256 hashing, you can replace with your hashing method
    return hashlib.sha256(password.encode('utf-8')).hexdigest()

def create_admin():
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    username = 'admin'
    password = 'admin123'
    hashed_password = hash_password(password)
    role = 'admin'

    # Check if admin user already exists
    cursor.execute("SELECT * FROM agents WHERE username = ?", (username,))
    if cursor.fetchone():
        print("Admin user already exists.")
    else:
        cursor.execute(
            "INSERT INTO agents (username, password, role) VALUES (?, ?, ?)",
            (username, hashed_password, role)
        )
        conn.commit()
        print("Admin user created successfully.")

    conn.close()

if __name__ == '__main__':
    create_admin()
