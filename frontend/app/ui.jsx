import {
  GraduationCap,
  UserRound,
  LockKeyhole,
  ArrowRight,
  Eye,
  EyeOff,
  X,
} from "lucide-react";
import { useState, useRef, useEffect } from "react";

export const roles = {
  teacher: "Giáo viên",
  academic_office: "Ban giáo vụ",
  admin: "Quản trị viên",
};
export const labels = {
  available: "Sẵn sàng",
  maintenance: "Bảo trì",
  disabled: "Ngưng sử dụng",
  confirmed: "Đã duyệt",
  pending: "Chờ duyệt",
  reserved: "Giữ chỗ",
  cancelled: "Đã hủy",
};
export const dateText = (d) => d.split("-").reverse().join("/");
export const shift = (d, n) =>
  new Date(Date.parse(d) + n * 86400000).toISOString().slice(0, 10);
export const weekday = (d) => (new Date(d).getUTCDay() + 6) % 7;
export const days = [
  "Thứ Hai",
  "Thứ Ba",
  "Thứ Tư",
  "Thứ Năm",
  "Thứ Sáu",
  "Thứ Bảy",
  "Chủ nhật",
];
export const periods = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10];
export function Brand() {
  return (
    <strong className="brand">
      <img src="/eduroom.svg" alt="" width="28" height="28" />
      EduRoom
    </strong>
  );
}
function LoginBrand() {
  return (
    <strong className="brand">
      <GraduationCap />
      EduRoom
    </strong>
  );
}
export function Login({ school, submit, error, busy }) {
  const [show, set] = useState(false);
  return (
    <main className="login">
      <section className="cover">
        <LoginBrand />
        <div>
          <h1>Quản lý phòng học</h1>
          <p>{school}</p>
        </div>
        <img alt="" src="/school.svg" />
      </section>
      <form onSubmit={submit}>
        <LoginBrand />
        <h2>Đăng nhập</h2>
        <p>Sử dụng tài khoản do nhà trường cấp.</p>
        <label>
          Tên đăng nhập
          <div className="entry">
            <UserRound />
            <input
              name="username"
              placeholder="Nhập tên đăng nhập"
              required
              autoComplete="username"
            />
          </div>
        </label>
        <label>
          Mật khẩu
          <div className="entry">
            <LockKeyhole />
            <input
              type={show ? "text" : "password"}
              name="password"
              placeholder="Nhập mật khẩu"
              required
              autoComplete="current-password"
            />
            <button
              type="button"
              aria-label="Hiện hoặc ẩn mật khẩu"
              onClick={() => set(!show)}
            >
              {show ? <EyeOff /> : <Eye />}
            </button>
          </div>
        </label>
        {error && <div role="alert">{error}</div>}
        <button className="btn btn-primary" disabled={busy}>
          Đăng nhập <ArrowRight />
        </button>
        <small>Quên mật khẩu? Liên hệ quản trị viên của trường.</small>
      </form>
    </main>
  );
}
export function Modal({ title, close, children }) {
  const ref = useRef();
  useEffect(() => {
    ref.current.showModal();
  }, []);
  return (
    <dialog ref={ref} onCancel={close}>
      <div className="line">
        <h3>{title}</h3>
        <button aria-label="Đóng" onClick={close}>
          <X />
        </button>
      </div>
      {children}
    </dialog>
  );
}
export function Field({ name, label, type = "text", ...props }) {
  return (
    <label>
      {label}
      <input
        className="form-control"
        name={name}
        required
        type={type}
        maxLength={100}
        {...props}
      />
    </label>
  );
}
export function AccountFields() {
  return (
    <>
      <Field name="name" label="Họ và tên" />
      <Field name="username" label="Tên đăng nhập" />
      <Field
        name="password"
        label="Mật khẩu (ít nhất 12 ký tự)"
        type="password"
        minLength={12}
      />
      <label>
        Vai trò
        <select className="form-select" name="role">
          {Object.entries(roles).map(([r, name]) => (
            <option key={r} value={r}>
              {name}
            </option>
          ))}
        </select>
      </label>
    </>
  );
}
export function RoomFields() {
  return (
    <>
      <Field name="name" label="Tên phòng" />
      <div className="pair">
        <Field name="building" label="Dãy nhà" />
        <Field name="floor" label="Tầng" type="number" min={0} />
      </div>
      <Field name="capacity" label="Sức chứa" type="number" min={1} />
      <Field name="equipment" label="Thiết bị" required={false} />
      <Field name="description" label="Ghi chú" required={false} />
    </>
  );
}
