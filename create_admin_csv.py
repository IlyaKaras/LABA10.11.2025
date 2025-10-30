import csv
from passlib.hash import bcrypt

# Захэшировать пароль
hashed_password = bcrypt.hash("admin123")

# Создать файл users.csv с заголовками и одной строкой
with open("users.csv", "w", newline="", encoding="utf-8") as file:
    writer = csv.writer(file)
    writer.writerow(["user", "password", "avatar", "role"])
    writer.writerow(["admin", hashed_password, "", "admin"])

print("Файл users.csv создан с пользователем admin.")
