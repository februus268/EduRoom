"use client";
import { useEffect, useState } from "react";
import {
  CalendarDays,
  Plus,
  ChevronLeft,
  ChevronRight,
  Check,
  Printer,
  Download,
  Sun,
  Sunset,
  SlidersHorizontal,
} from "lucide-react";
import { Sidebar, Toolbar, pages, Compact } from "./navigation";
import { Overview, Options, Footer } from "./overview";
import {
  Login,
  Modal,
  Field,
  AccountFields,
  RoomFields,
  labels,
  dateText,
  shift,
  weekday,
  days,
  periods,
} from "./ui";

const times = [
  "07:00",
  "07:50",
  "08:55",
  "09:45",
  "10:35",
  "13:00",
  "13:50",
  "14:55",
  "15:45",
  "16:35",
];
async function api(path, body) {
  const res = await fetch(
    "/api/" + path,
    body
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json", "X-EduRoom": "1" },
          body: JSON.stringify(body),
        }
      : { cache: "no-store" },
  );
  const value = await res.json().catch(() => null);
  if (!res.ok)
    throw Object.assign(
      new Error(
        typeof value?.detail === "string"
          ? value.detail
          : "Vui lòng kiểm tra thông tin đã nhập.",
      ),
      { status: res.status },
    );
  return value;
}

export default function Home() {
  const [config, setConfig] = useState(null),
    [state, setState] = useState(null),
    [page, setPage] = useState(0),
    [day, setDay] = useState(""),
    [pm, setPm] = useState(false),
    [modal, setModal] = useState(""),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false),
    [menu, setMenu] = useState(false),
    [query, setQuery] = useState(""),
    [room, setRoom] = useState(""),
    [selected, setSelected] = useState([]),
    [logs, setLogs] = useState([]),
    [detail, setDetail] = useState(null),
    [message, setMessage] = useState(""),
    [filter, setFilter] = useState("");
  const [compact, setCompact] = useState(false);
  const [summary, setSummary] = useState(true);
  const [period, setPeriod] = useState("day");
  const [compare, setCompare] = useState("yes");
  const [previous, setPrevious] = useState(null);
  const [updated, setUpdated] = useState(Date.now);
  const weekly = period === "week";
  useEffect(() => {
    setCompact(localStorage.getItem("edu-compact") === "true");
    setSummary(localStorage.getItem("edu-summary") !== "false");
  }, []);
  function toggle() {
    localStorage.setItem("edu-compact", String(!compact));
    setCompact(!compact);
  }
  useEffect(() => {
    if (!state || page !== 0 || !summary || compare === "no") return;
    let current = true;
    setPrevious(null);
    api("state?day=" + shift(day, -7))
      .then((data) => {
        if (current) setPrevious(data.bookings);
      })
      .catch(() => {
        if (current) setPrevious(false);
      });
    return () => {
      current = false;
    };
  }, [state, day, page, summary, compare]);
  function fail(e) {
    if (e.status === 401) {
      setState(null);
      setModal("");
      setPage(0);
    }
    setError(
      e.status ? e.message : "Không thể kết nối máy chủ. Vui lòng thử lại.",
    );
  }
  useEffect(() => {
    api("config")
      .then(async (c) => {
        setDay(c.today);
        try {
          setState(await api("state?day=" + c.today));
          setUpdated(Date.now());
        } catch (e) {
          if (e.status !== 401) fail(e);
        }
        setConfig(c);
      })
      .catch(fail);
  }, []);
  useEffect(() => {
    if (!message) return;
    const timer = setTimeout(() => setMessage(""), 3500);
    return () => clearTimeout(timer);
  }, [message]);
  async function load(d) {
    const data = await api("state?day=" + d);
    setState(data);
    setUpdated(Date.now());
    setDay(d);
  }
  async function changeDay(d) {
    if (!d || busy) return;
    setBusy(true);
    setError("");
    try {
      await load(d);
    } catch (e) {
      fail(e);
    } finally {
      setBusy(false);
    }
  }
  function open(name) {
    setModal(name);
    setError("");
    setMenu(false);
  }
  async function save(path, body = {}, d = day) {
    setError("");
    setBusy(true);
    try {
      await api(path, body);
      if (path === "logout") {
        location.reload();
        return;
      }
      open("");
      await load(d);
      if (path !== "login")
        setMessage(
          path === "bookings" ? "Đăng ký phòng thành công." : "Đã cập nhật.",
        );
    } catch (e) {
      fail(e);
    } finally {
      setBusy(false);
    }
  }
  function form(path) {
    return (e) => {
      e.preventDefault();
      const values = Object.fromEntries(new FormData(e.currentTarget));
      if (path === "bookings") values.periods = selected;
      save(path, values);
    };
  }
  if (!config) return <center>{error || "Đang tải EduRoom…"}</center>;
  if (!state)
    return (
      <Login
        school={config.school}
        busy={busy}
        submit={form("login")}
        error={error}
      />
    );
  const { user, rooms, bookings, notices } = state;
  const staff = user.role !== "teacher",
    unread = notices.filter((n) => !n.seen).length;
  const monday = shift(day, -weekday(day)),
    week = days.slice(0, 6).map((_, i) => shift(monday, i));
  const active = bookings.filter((b) => b.status !== "cancelled"),
    daily = active.filter((b) => b.day === day);
  const name = (id) => rooms.find((r) => r.id === id)?.name;
  const slot = (id, p) => daily.find((b) => b.room === id && b.period === p);
  const filtered = rooms.filter((r) =>
    [r.name, r.equipment, r.building]
      .join(" ")
      .toLocaleLowerCase()
      .includes(query.toLocaleLowerCase()),
  );
  const shown = bookings.filter(
    (b) =>
      (page !== 2 || b.teacher === user.id) && (!filter || b.status === filter),
  );
  const weekPage = [1, 2, 5].includes(page);
  const canBook = day >= config.today && weekday(day) !== 6;
  function navigate(i) {
    setMenu(false);
    setError("");
    setQuery("");
    setFilter("");
    setPage(i);
    if (i === 6) api("log").then(setLogs).catch(fail);
  }
  function book(id, p) {
    if (!rooms.length) {
      if (staff) open("Thêm phòng");
      else setError("Chưa có phòng học. Vui lòng liên hệ ban giáo vụ.");
      return;
    }
    setRoom(
      String(id || rooms.find((r) => r.status === "available")?.id || ""),
    );
    setSelected(p ? [p] : []);
    open("Đặt phòng");
  }
  function inspect(b) {
    setDetail(b);
    open("Chi tiết lịch");
  }
  function modify(s) {
    if (s !== "cancelled" || confirm("Hủy lịch đã chọn?"))
      save("bookings/" + detail.id + "/" + s);
  }
  function table(list) {
    return (
      <div className="overflow-auto">
        <table className="table align-middle">
          <thead>
            <tr>
              {[
                "Ngày",
                "Tiết",
                "Phòng",
                "Lớp",
                "Môn học",
                "Giáo viên",
                "Trạng thái",
              ].map((t) => (
                <th key={t}>{t}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {list.map((b) => (
              <tr key={b.id} onClick={() => inspect(b)}>
                <td>{dateText(b.day)}</td>
                <td>{b.period}</td>
                <td>
                  <button>{name(b.room)}</button>
                </td>
                <td>{b.class_name}</td>
                <td>{b.subject}</td>
                <td>{b.name}</td>
                <td>
                  <span className={b.status + " pill"}>{labels[b.status]}</span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {!list.length && (
          <p className="empty">Chưa có lịch phù hợp trong tuần này.</p>
        )}
      </div>
    );
  }
  const addRoom = staff && (page === 3 || !rooms.length);
  const dateStep = weekPage || (page === 0 && summary && weekly) ? 7 : 1;
  function view(index) {
    navigate(index === 2 ? 3 : index === 1 && staff ? 5 : 1);
    if (index === 1) setFilter("pending");
  }
  return (
    <div className={compact ? "app compact" : "app"}>
      {menu && (
        <button
          className="shade"
          aria-label="Đóng menu"
          onClick={() => setMenu(false)}
        />
      )}
      <Sidebar
        {...{ menu, user, page, navigate, open, unread }}
        school={config.school}
        logout={() => save("logout")}
      />
      <div className="workspace">
        <Toolbar
          {...{ query, busy, unread, book, compact, toggle }}
          onMenu={() => setMenu(true)}
          search={(value) => {
            if (page !== 3) navigate(3);
            setQuery(value);
          }}
          refresh={() => {
            changeDay(day);
            if (page === 6) api("log").then(setLogs).catch(fail);
          }}
          notices={() => navigate(4)}
        />
        <main className="content">
          <h1>{pages[page][0]}</h1>
          <div
            className={
              page === 0 && summary
                ? "line controls overview-controls"
                : "line controls"
            }
          >
            <div className="tools">
              {(page === 0 || weekPage) && (
                <div className="datebox">
                  <button
                    aria-label="Trước"
                    disabled={busy}
                    onClick={() => changeDay(shift(day, -dateStep))}
                  >
                    <ChevronLeft />
                  </button>
                  <label>
                    <CalendarDays />
                    {weekPage
                      ? dateText(monday).slice(0, 5) + " – " + dateText(week[5])
                      : dateText(day)}
                    <input
                      type="date"
                      aria-label="Chọn ngày"
                      value={day}
                      onChange={(e) => changeDay(e.target.value)}
                    />
                  </label>
                  <button
                    aria-label="Sau"
                    disabled={busy}
                    onClick={() => changeDay(shift(day, dateStep))}
                  >
                    <ChevronRight />
                  </button>
                </div>
              )}
              {page === 0 && summary && (
                <>
                  <Options
                    label="So sánh"
                    value={compare}
                    onChange={setCompare}
                    options={{ yes: "So với tuần trước", no: "Không so sánh" }}
                  />
                  <Options
                    label="Thống kê theo"
                    value={period}
                    onChange={setPeriod}
                    options={{ day: "Theo ngày", week: "Theo tuần" }}
                  />
                </>
              )}
              {weekPage && (
                <Options
                  label="Trạng thái"
                  value={filter}
                  onChange={setFilter}
                  options={Object.fromEntries(
                    ["", "confirmed", "pending", "reserved", "cancelled"].map(
                      (k) => [k, labels[k] || "Tất cả trạng thái"],
                    ),
                  )}
                />
              )}
              {page === 3 && <small>{filtered.length} phòng học</small>}
              {page === 4 && <small>{unread} thông báo chưa đọc</small>}
              {page === 6 && <small>Hoạt động gần nhất</small>}
            </div>
            <div className="tools actions">
              {page === 0 && (
                <button onClick={() => open("Cài đặt hiển thị")}>
                  <SlidersHorizontal />
                  Tùy chỉnh
                </button>
              )}
              {weekPage && (
                <>
                  {staff && (
                    <a href={"/api/excel?day=" + day}>
                      <Download /> Excel cả tuần
                    </a>
                  )}
                  <button onClick={() => window.print()}>
                    <Printer /> In / PDF
                  </button>
                </>
              )}
              {(page <= 3 || page === 5) && (
                <button
                  className="primary-action"
                  onClick={() => (addRoom ? open("Thêm phòng") : book())}
                >
                  <Plus />
                  {addRoom ? "Thêm phòng" : "Đặt phòng"}
                </button>
              )}
              {page === 4 && (
                <button disabled={busy || !unread} onClick={() => save("read")}>
                  <Check /> Đánh dấu đã đọc
                </button>
              )}
            </div>
          </div>
          {error && !modal && <div role="alert">{error}</div>}
          {message && <div role="status">{message}</div>}
          {page === 0 && (
            <>
              {summary && (
                <Overview
                  {...{ day, rooms, active, updated, weekly, view }}
                  compare={compare === "yes"}
                  previous={compare === "yes" ? previous : null}
                />
              )}
              <section className="card">
                <div className="line panel">
                  <h2>
                    Lịch sử dụng phòng
                    {summary && weekly && <small>{dateText(day)}</small>}
                  </h2>
                  <div className="segments">
                    {[Sun, Sunset].map((Icon, i) => (
                      <button
                        key={i}
                        aria-pressed={pm === !!i}
                        className={pm === !!i ? "chosen" : ""}
                        onClick={() => setPm(!!i)}
                      >
                        <Icon />
                        {i ? "Chiều" : "Sáng"}
                      </button>
                    ))}
                  </div>
                </div>
                <div className="overflow-auto">
                  <div className="grid">
                    <div className="head">Phòng học</div>
                    {periods.slice(pm ? 5 : 0, pm ? 10 : 5).map((p) => (
                      <div className="head" key={p}>
                        Tiết {p}
                        <small>{times[p - 1]}</small>
                      </div>
                    ))}
                    {rooms.map((r) => (
                      <div className="gridrow" key={r.id}>
                        <div className="room">
                          {r.name}
                          <small>
                            {r.building} · Tầng {r.floor} · {r.capacity} chỗ
                          </small>
                        </div>
                        {periods.slice(pm ? 5 : 0, pm ? 10 : 5).map((p) => {
                          const b = slot(r.id, p);
                          return (
                            <div key={p}>
                              <button
                                className={"slot " + (b?.status || r.status)}
                                disabled={
                                  !b && (r.status !== "available" || !canBook)
                                }
                                onClick={() => (b ? inspect(b) : book(r.id, p))}
                                aria-label={r.name + " tiết " + p}
                              >
                                {b ? (
                                  <>
                                    {b.class_name}
                                    <small>{b.subject}</small>
                                  </>
                                ) : r.status === "available" ? (
                                  <Plus />
                                ) : (
                                  labels[r.status]
                                )}
                              </button>
                            </div>
                          );
                        })}
                      </div>
                    ))}
                  </div>
                </div>
                {!rooms.length && (
                  <p className="empty">
                    {staff ? (
                      <button onClick={() => open("Thêm phòng")}>
                        + Thêm phòng học đầu tiên
                      </button>
                    ) : (
                      "Chưa có phòng học."
                    )}
                  </p>
                )}
                <div className="legend">
                  {["confirmed", "pending", "reserved", "maintenance"].map(
                    (s) => (
                      <span key={s}>
                        <i className={s} />
                        {labels[s]}
                      </span>
                    ),
                  )}
                </div>
                <Footer updated={updated} onClick={() => navigate(1)} />
              </section>
            </>
          )}
          {weekPage && <section className="card">{table(shown)}</section>}
          {page === 3 && (
            <>
              <div className="directory">
                {filtered.map((r) => (
                  <section className="card panel" key={r.id}>
                    <h3>{r.name}</h3>
                    <p>
                      {r.building} · Tầng {r.floor} · {r.capacity} chỗ
                    </p>
                    <p>
                      {r.equipment} {r.description}
                    </p>
                    <div className="line">
                      {staff ? (
                        <select
                          disabled={busy}
                          className="form-select"
                          value={r.status}
                          onChange={(e) =>
                            save("rooms/" + r.id + "/" + e.target.value)
                          }
                        >
                          {["available", "maintenance", "disabled"].map((s) => (
                            <option key={s} value={s}>
                              {labels[s]}
                            </option>
                          ))}
                        </select>
                      ) : (
                        labels[r.status]
                      )}
                      <button
                        disabled={r.status !== "available"}
                        onClick={() => book(r.id)}
                      >
                        Đặt phòng
                      </button>
                    </div>
                  </section>
                ))}
              </div>
              {!filtered.length && <p>Chưa có phòng phù hợp.</p>}
            </>
          )}
          {[4, 6].includes(page) && (
            <section className="card">
              {(page === 4 ? notices : logs).map((n) => (
                <div key={n.id} className="event">
                  {page === 6 ? <strong>{n.name} · </strong> : !n.seen && <i />}
                  {n.message}
                  <small>
                    {new Date(n.created).toLocaleString("vi-VN", {
                      timeZone: "Asia/Ho_Chi_Minh",
                    })}
                  </small>
                </div>
              ))}
              {!(page === 4 ? notices : logs).length && (
                <p className="empty">Chưa có hoạt động.</p>
              )}
            </section>
          )}
        </main>
      </div>
      {modal && (
        <Modal title={modal} close={() => open("")}>
          {error && <div role="alert">{error}</div>}
          {modal === "Cài đặt hiển thị" ? (
            <div className="preferences">
              <p>Áp dụng cho trình duyệt này.</p>
              <Compact value={compact} toggle={toggle} />
              <button
                type="button"
                role="switch"
                aria-checked={summary}
                onClick={() => {
                  setSummary(!summary);
                  localStorage.setItem("edu-summary", String(!summary));
                }}
              >
                <i />
                Hiện thống kê trên trang tổng quan
              </button>
            </div>
          ) : modal === "Chi tiết lịch" ? (
            <>
              <h4>{name(detail.room)}</h4>
              <p>
                {dateText(detail.day)} · Tiết {detail.period} ·{" "}
                {labels[detail.status]}
              </p>
              <p>
                {detail.subject} · {detail.class_name} · {detail.student_count}{" "}
                học sinh
              </p>
              <p>{detail.name}</p>
              <p>{detail.note}</p>
              {detail.status !== "cancelled" && (
                <div className="tools">
                  {staff && detail.status !== "confirmed" && (
                    <button
                      disabled={busy}
                      className="btn btn-primary"
                      onClick={() => modify("confirmed")}
                    >
                      Duyệt
                    </button>
                  )}
                  {staff && detail.status === "pending" && (
                    <button disabled={busy} onClick={() => modify("reserved")}>
                      Giữ chỗ
                    </button>
                  )}
                  {(staff || detail.teacher === user.id) && (
                    <button
                      disabled={busy}
                      className="text-danger"
                      onClick={() => modify("cancelled")}
                    >
                      Hủy lịch
                    </button>
                  )}
                </div>
              )}
            </>
          ) : (
            <form
              onSubmit={form(
                modal === "Đặt phòng"
                  ? "bookings"
                  : modal === "Thêm phòng"
                    ? "rooms"
                    : "users",
              )}
            >
              {modal === "Thêm phòng" ? (
                <RoomFields />
              ) : modal === "Tạo tài khoản" ? (
                <AccountFields />
              ) : (
                <>
                  <Field
                    name="day"
                    type="date"
                    label="Ngày dạy"
                    min={config.today}
                    value={day}
                    onChange={(e) => {
                      setSelected([]);
                      changeDay(e.target.value);
                    }}
                  />
                  {!canBook && (
                    <small>
                      Vui lòng chọn từ thứ Hai đến thứ Bảy, từ hôm nay trở đi.
                    </small>
                  )}
                  <label>
                    Phòng học
                    <select
                      className="form-select"
                      required
                      name="room"
                      value={room}
                      onChange={(e) => {
                        setSelected([]);
                        setRoom(e.target.value);
                      }}
                    >
                      <option value="">Chọn phòng</option>
                      {rooms
                        .filter((r) => r.status === "available")
                        .map((r) => (
                          <option value={r.id} key={r.id}>
                            {r.name} · {r.capacity} chỗ
                          </option>
                        ))}
                    </select>
                  </label>
                  <label>Tiết học · Sáng 1–5, chiều 6–10</label>
                  <div className="periods">
                    {periods.map((p) => (
                      <button
                        type="button"
                        key={p}
                        disabled={busy || !canBook || !room || !!slot(+room, p)}
                        className={selected.includes(p) ? "active" : ""}
                        onClick={() =>
                          setSelected(
                            selected.includes(p)
                              ? selected.filter((v) => v !== p)
                              : [...selected, p],
                          )
                        }
                      >
                        {p}
                      </button>
                    ))}
                  </div>
                  <div className="pair">
                    <Field label="Lớp" name="class_name" placeholder="10A1" />
                    <Field
                      label="Sĩ số"
                      name="student_count"
                      type="number"
                      min={1}
                      max={rooms.find((r) => r.id === +room)?.capacity}
                    />
                  </div>
                  <Field label="Môn học / Mục đích" name="subject" />
                  <Field label="Ghi chú" name="note" required={false} />
                </>
              )}
              <button
                className="btn btn-primary"
                disabled={
                  busy ||
                  (modal === "Đặt phòng" && (!canBook || !selected.length))
                }
              >
                {modal === "Đặt phòng" && config.approval && !staff
                  ? "Gửi duyệt"
                  : modal}
              </button>
            </form>
          )}
        </Modal>
      )}
    </div>
  );
}
