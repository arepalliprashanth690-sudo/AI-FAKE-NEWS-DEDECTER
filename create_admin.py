import argparse
import getpass

from app import get_db, init_db
from werkzeug.security import generate_password_hash


def create_admin(name, email, password):
    init_db()
    connection = get_db()
    existing = connection.execute("SELECT id FROM users WHERE email=?", (email.lower(),)).fetchone()
    if existing:
        connection.execute("UPDATE users SET is_admin=1 WHERE id=?", (existing["id"],))
    else:
        connection.execute(
            "INSERT INTO users(full_name,email,password_hash,is_admin) VALUES(?,?,?,1)",
            (name, email.lower(), generate_password_hash(password)),
        )
    connection.commit()
    connection.close()
    print("Administrator account ready.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", default="Project Admin")
    parser.add_argument("--email")
    args = parser.parse_args()
    email = args.email or input("Admin email: ").strip()
    password = getpass.getpass("Admin password (8+ characters): ")
    if len(password) < 8:
        raise SystemExit("Password must contain at least 8 characters.")
    create_admin(args.name, email, password)
