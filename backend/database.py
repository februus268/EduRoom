import hashlib
import os
import secrets
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import psycopg
from psycopg.rows import dict_row

SCHOOL = os.getenv("SCHOOL_NAME", "Trường THPT Nguyễn Du")
APPROVAL = os.getenv("REQUIRE_APPROVAL", "false").lower() == "true"


def today():
    return datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).date()


def connect():
    return psycopg.connect(row_factory=dict_row)


def digest(password, salt=None):
    salt = salt or secrets.token_hex(16)
    key = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 600000)
    return salt + ":" + key.hex()


def initialize():
    with connect() as db:
        db.execute(Path(__file__).with_name("schema.sql").read_text())
        if db.execute("SELECT 1 FROM users LIMIT 1").fetchone():
            return
        password = os.environ["ADMIN_PASSWORD"]
        if not 12 <= len(password) <= 128:
            raise ValueError("ADMIN_PASSWORD phải có 12–128 ký tự")
        admin = db.execute(
            "INSERT INTO users(username,name,role,password) VALUES ('admin','Quản trị viên','admin',%s) RETURNING id",
            (digest(password),)
        ).fetchone()["id"]
        if os.getenv("DEMO", "").lower() == "true":
            seed(db, admin)


def seed(db, admin):
    for i, name in enumerate(["Tin học 01", "Tin học 02", "Vật lý", "Hóa học", "Sinh học", "Ngoại ngữ", "Đa năng", "Hội trường"]):
        room = db.execute(
            "INSERT INTO rooms(name,building,floor,capacity,equipment,status) VALUES (%s,%s,%s,%s,%s,%s) RETURNING id",
            ("Phòng " + name if i < 7 else name, "Dãy " + "AABBBBCC"[i], i % 3 + 1,
             45 if i < 7 else 200, "Máy chiếu, " + ("Máy tính" if i < 2 else "Loa"),
             "maintenance" if i == 6 else "available")
        ).fetchone()["id"]
        for offset in range(-6, 7):
            day = today() + timedelta(days=offset)
            if day.weekday() == 6 or i >= 6:
                continue
            for p in range(1, 11):
                if (p * 3 + i + offset) % 7 >= 2 + day.weekday() % 4:
                    continue
                db.execute(
                    """INSERT INTO bookings(teacher,room,day,period,subject,class_name,student_count,note,status)
                       VALUES (%s,%s,%s,%s,%s,%s,36,'Dữ liệu mẫu',%s)""",
                    (admin,room,day,p,["Tin học","Tin học","Vật lý","Hóa học","Sinh học","Tiếng Anh"][i],
                     f"{10+(p+i)%3}A{p%5+1}", "pending" if (p+i)%6 == 0 else "confirmed")
                )
