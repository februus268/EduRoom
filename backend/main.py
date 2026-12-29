import os
import secrets
from contextlib import asynccontextmanager
from datetime import date, timedelta
from io import BytesIO
from pathlib import Path
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.staticfiles import StaticFiles
from openpyxl import Workbook
from psycopg.errors import UniqueViolation
from pydantic import BaseModel, Field, StringConstraints

from .database import APPROVAL, SCHOOL, connect, digest, initialize, today


@asynccontextmanager
async def lifespan(app):
    initialize()
    yield


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None)


@app.middleware("http")
async def protect(request: Request, call_next):
    if request.method == "POST" and request.headers.get("x-eduroom") != "1":
        return Response(status_code=403)
    response = await call_next(request)
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


def database():
    try:
        with connect() as db:
            yield db
    except UniqueViolation:
        raise HTTPException(409, "Trùng lịch, tên phòng hoặc tài khoản. Vui lòng kiểm tra lại.")


DB = Annotated[object, Depends(database, scope="function")]
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


def current(request: Request, db: DB):
    user = db.execute("""SELECT id,name,role,username FROM users JOIN sessions ON uid=id
                         WHERE token=%s AND expires>now()""", (request.cookies.get("session"),)).fetchone()
    if not user:
        raise HTTPException(401, "Vui lòng đăng nhập.")
    return user


User = Annotated[dict, Depends(current, scope="function")]


def staff(user: User):
    if user["role"] == "teacher":
        raise HTTPException(403, "Chỉ dành cho giáo vụ và quản trị viên.")
    return user


Staff = Annotated[dict, Depends(staff, scope="function")]


def log(db, user, message, recipient=None):
    db.execute("INSERT INTO events(actor,recipient,message) VALUES (%s,%s,%s)",
               (user["id"], recipient, message))


class Login(BaseModel):
    username: Text
    password: str = Field(min_length=1, max_length=128)


class Account(Login):
    name: Text
    role: Literal["admin","academic_office","teacher"]
    password: str = Field(min_length=12, max_length=128)


@app.get("/api/config")
def config():
    return dict(school=SCHOOL, today=today(), approval=APPROVAL)


@app.post("/api/login")
def login(data: Login, response: Response, db: DB):
    row = db.execute("SELECT id,password FROM users WHERE username=%s", (data.username,)).fetchone()
    stored = row["password"] if row else "dummy:"
    if not secrets.compare_digest(digest(data.password, stored.split(":")[0]), stored):
        raise HTTPException(401, "Tên đăng nhập hoặc mật khẩu không đúng.")
    token = secrets.token_urlsafe(32)
    db.execute("DELETE FROM sessions WHERE expires<=now()")
    db.execute("INSERT INTO sessions VALUES (%s,%s,now()+interval '12 hours')", (token,row["id"]))
    response.set_cookie("session",token,httponly=True,samesite="strict",max_age=43200,
                        secure=os.getenv("COOKIE_SECURE","").lower()=="true")


@app.post("/api/logout")
def logout(request: Request, response: Response, db: DB):
    db.execute("DELETE FROM sessions WHERE token=%s",(request.cookies.get("session"),))
    response.delete_cookie("session")


@app.post("/api/users")
def add_user(data: Account, user: Staff, db: DB):
    if user["role"] != "admin":
        raise HTTPException(403, "Cần quyền quản trị viên.")
    db.execute("INSERT INTO users(username,name,role,password) VALUES (%s,%s,%s,%s)",
               (data.username,data.name,data.role,digest(data.password)))
    log(db,user,"Tạo tài khoản " + data.username)


def week(day):
    monday = day - timedelta(days=day.weekday())
    return monday, monday + timedelta(days=6)


@app.get("/api/state")
def state(day: date, user: User, db: DB):
    rooms = db.execute("SELECT * FROM rooms ORDER BY id").fetchall()
    bookings = db.execute("""SELECT b.*, u.name FROM bookings b JOIN users u ON teacher=u.id
        WHERE day BETWEEN %s AND %s ORDER BY day,period,room""",week(day)).fetchall()
    if user["role"] == "teacher":
        for booking in bookings:
            if booking["teacher"] != user["id"]:
                booking.pop("note")
    notices = db.execute("SELECT * FROM events WHERE recipient=%s ORDER BY id DESC LIMIT 50",(user["id"],)).fetchall()
    return dict(user=user, rooms=rooms, bookings=bookings, notices=notices)


@app.get("/api/log")
def history(user: Staff, db: DB):
    return db.execute("""SELECT e.*,u.name FROM events e LEFT JOIN users u ON actor=u.id
                         ORDER BY e.id DESC LIMIT 200""").fetchall()


@app.post("/api/read")
def read(user: User, db: DB):
    db.execute("UPDATE events SET seen=true WHERE recipient=%s",(user["id"],))


class Room(BaseModel):
    name: Text
    building: Text
    floor: int = Field(ge=0)
    capacity: int = Field(gt=0)
    equipment: str = Field(default="",max_length=255)
    description: str = Field(default="",max_length=500)


@app.post("/api/rooms")
def add_room(data: Room, user: Staff, db: DB):
    db.execute("""INSERT INTO rooms(name,building,floor,capacity,equipment,description)
        VALUES (%(name)s,%(building)s,%(floor)s,%(capacity)s,%(equipment)s,%(description)s)""",data.model_dump())
    log(db,user,"Thêm " + data.name)


@app.post("/api/rooms/{room}/{status}")
def update_room(room:int, status:Literal["maintenance","available","disabled"], user:Staff, db:DB):
    row=db.execute("UPDATE rooms SET status=%s WHERE id=%s RETURNING name",(status,room)).fetchone()
    if not row:
        raise HTTPException(404,"Không tìm thấy phòng.")
    log(db,user,f"{row['name']} → {status}")


class Booking(BaseModel):
    day: date
    room: int
    periods: list[Annotated[int,Field(ge=1,le=10)]] = Field(min_length=1,max_length=10)
    subject: Text
    class_name: Text
    student_count: int = Field(gt=0)
    note: str = Field(default="", max_length=500)


@app.post("/api/bookings")
def book(data: Booking, user: User, db: DB):
    if data.day < today() or data.day.weekday()==6:
        raise HTTPException(422,"Chọn từ thứ Hai đến thứ Bảy, từ hôm nay trở đi.")
    room=db.execute("SELECT * FROM rooms WHERE id=%s FOR SHARE",(data.room,)).fetchone()
    if not room or room["status"]!="available" or data.student_count>room["capacity"]:
        raise HTTPException(422,"Phòng không khả dụng hoặc không đủ chỗ.")
    status="pending" if APPROVAL and user["role"]=="teacher" else "confirmed"
    periods=sorted(set(data.periods))
    for period in periods:
        db.execute("""INSERT INTO bookings(teacher,room,day,period,subject,class_name,student_count,note,status)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (user["id"],data.room,data.day,period,data.subject,data.class_name,data.student_count,data.note,status))
    log(db,user,f"Đăng ký {room['name']} · {data.day:%d/%m/%Y} · tiết {', '.join(map(str,periods))} · {data.class_name}",user["id"])


@app.post("/api/bookings/{bid}/{status}")
def change(bid:int,status:Literal["confirmed","cancelled","reserved"],user:User,db:DB):
    b=db.execute("""SELECT b.*,r.name FROM bookings b JOIN rooms r ON room=r.id
                    WHERE b.id=%s FOR UPDATE OF b""",(bid,)).fetchone()
    if not b or b["status"]=="cancelled":
        raise HTTPException(409,"Lịch không còn hiệu lực.")
    if user["role"]=="teacher" and (user["id"]!=b["teacher"] or status!="cancelled"):
        raise HTTPException(403,"Bạn chỉ có thể hủy lịch của mình.")
    db.execute("UPDATE bookings SET status=%s WHERE id=%s",(status,bid))
    label={"confirmed":"Đã duyệt","cancelled":"Đã hủy","reserved":"Giữ chỗ"}[status]
    log(db,user,f"{label} · {b['name']} · {b['day']:%d/%m/%Y} · tiết {b['period']}",b["teacher"])


@app.get("/api/excel")
def export(day:date,user:Staff,db:DB):
    workbook=Workbook()
    sheet=workbook.active
    sheet.append(["Ngày","Tiết","Phòng","Giáo viên","Lớp","Môn","Sĩ số","Trạng thái"])
    for row in db.execute("""SELECT day,period,r.name AS room_name,u.name,class_name,subject,student_count,b.status
          FROM bookings b JOIN rooms r ON room=r.id JOIN users u ON teacher=u.id
          WHERE day BETWEEN %s AND %s ORDER BY day,period""",week(day)):
        sheet.append(list(row.values()))
        for cell in sheet[sheet.max_row]:
            if cell.data_type=="f":
                cell.data_type="s"
    buffer=BytesIO()
    workbook.save(buffer)
    return Response(buffer.getvalue(),media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition":"attachment; filename=EduRoom.xlsx"})


out=Path(__file__).resolve().parents[1]/"frontend/out"
if out.exists():
    app.mount("/",StaticFiles(directory=out,html=True))
