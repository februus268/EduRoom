import os
from datetime import timedelta
from uuid import uuid4

from fastapi.testclient import TestClient

from .database import APPROVAL, connect, today
from .main import app


def test_booking(monkeypatch):
    # Isolate all test data, including bootstrap accounts.
    schema = "test_" + uuid4().hex
    with connect() as db:
        db.execute(f"CREATE SCHEMA {schema}")
        db.commit()
        monkeypatch.setenv("PGOPTIONS", f"-c search_path={schema}")
        monkeypatch.setenv("ADMIN_PASSWORD", "test-password-123")
        monkeypatch.setenv("DEMO", "false")
        try:
            exercise()
        finally:
            db.execute(f"DROP SCHEMA {schema} CASCADE")


def exercise():
    headers={"X-EduRoom":"1"}
    day=today()+timedelta(days=7-today().weekday())
    with TestClient(app,headers=headers) as admin, TestClient(app,headers=headers) as teacher:
        login=dict(username="admin",password=os.environ["ADMIN_PASSWORD"])
        assert admin.get(f"/api/state?day={day}").status_code==401
        assert admin.post("/api/login",json=login).is_success
        assert admin.post("/api/rooms",json=dict(name="Tin",building="A",floor=1,capacity=40)).is_success
        login["username"]="gv"
        assert admin.post("/api/users",json=dict(**login,name="Giáo viên",role="teacher")).is_success
        assert teacher.post("/api/login",json=login).is_success
        assert teacher.get("/api/log").status_code==403
        data=dict(day=str(day),periods=[2],room=1,student_count=40,subject="Tin",class_name="10A")
        def book(**kwargs):
            return teacher.post("/api/bookings",json=data|kwargs).status_code
        assert book(student_count=41)==422
        assert book(periods=[11])==422
        assert book()==200
        assert book(periods=[1,2])==409
        assert book(periods=[1])==200
        assert teacher.post("/api/bookings/1/confirmed").status_code==403
        state = teacher.get(f"/api/state?day={day}").json()
        assert len(state["bookings"]) == 2
        assert state["bookings"][0]["status"] == ("pending" if APPROVAL else "confirmed")
        assert teacher.post("/api/rooms/1/maintenance").status_code == 403
        assert teacher.get(f"/api/excel?day={day}").status_code == 403
        assert admin.post("/api/bookings/1/reserved").is_success
        assert book() == 409
        assert admin.post("/api/bookings/1/confirmed").is_success
        assert teacher.post("/api/bookings/1/cancelled").is_success
        assert book()==200
        assert admin.post("/api/rooms/1/maintenance").is_success
        assert book(periods=[5])==422
        assert admin.get(f"/api/excel?day={day}").content.startswith(b"PK")
        assert teacher.post("/api/logout").is_success
        assert teacher.get(f"/api/state?day={day}").status_code==401
