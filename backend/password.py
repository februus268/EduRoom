"""Reset a local account without putting the password in shell history."""
from getpass import getpass
from sys import argv

from .database import connect, digest


def reset(username):
    password = getpass("Mật khẩu mới (12–128 ký tự): ")
    if not 12 <= len(password) <= 128 or password != getpass("Nhập lại: "):
        raise SystemExit("Mật khẩu không hợp lệ hoặc không khớp.")
    with connect() as db:
        result = db.execute(
            "UPDATE users SET password=%s WHERE username=%s RETURNING id",
            (digest(password), username),
        ).fetchone()
        if result is None:
            raise SystemExit("Không tìm thấy tài khoản.")
        db.execute("DELETE FROM sessions WHERE uid=%s", (result["id"],))


if __name__ == "__main__":
    reset(argv[1])
