
from werkzeug.security import generate_password_hash
from db import get_db_connection

name = input("Admin name: ")
email = input("Admin email: ").strip().lower()
password = input("Admin password (minimum 8 characters): ")

if len(password) < 8:
    raise ValueError("Password must have at least 8 characters.")

connection = get_db_connection()
cursor = connection.cursor()

try:
    cursor.execute(
        """INSERT INTO `USER`
        (Name, Email, Password_Hash, Role)
        VALUES (%s, %s, %s, 'Admin')""",
        (name, email, generate_password_hash(password))
    )

    connection.commit()
    print("Administrator account created successfully!")

except Exception as error:
    connection.rollback()
    print("Error:", error)

finally:
    cursor.close()
    connection.close()
