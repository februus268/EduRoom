import { useEffect, useState } from "react";
import {
  ArrowRight,
  ChevronDown,
  CalendarCheck,
  Clock3,
  DoorOpen,
} from "lucide-react";
import { labels, periods, shift, weekday, dateText } from "./ui";

export function Options({ label, value, onChange, options }) {
  return (
    <label className="options">
      <select
        aria-label={label}
        value={value}
        onChange={(e) => onChange(e.target.value)}
      >
        {Object.entries(options).map(([key, text]) => (
          <option key={key} value={key}>
            {text}
          </option>
        ))}
      </select>
      <ChevronDown />
    </label>
  );
}

export function Footer({ onClick, updated }) {
  const [now, setNow] = useState(Date.now);
  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), 30000);
    return () => clearInterval(timer);
  }, []);
  const min = Math.floor((now - updated) / 60000);
  return (
    <footer className="line widget-footer">
      <button onClick={onClick}>
        Xem thêm <ArrowRight />
      </button>
      <time dateTime={new Date(updated).toISOString()}>
        {min < 1
          ? "Vừa cập nhật"
          : min < 60
            ? `Cập nhật ${min} phút trước`
            : "Cập nhật " +
              new Date(updated).toLocaleTimeString("vi-VN", {
                hour: "2-digit",
                minute: "2-digit",
              })}
      </time>
    </footer>
  );
}

function Trend({ values, previous }) {
  const max = Math.max(1, ...values, ...(previous || []));
  const line = (data) =>
    data
      .map((n, i) =>
        [(i * 300) / (data.length - 1), 72 - (65 * n) / max].join(","),
      )
      .join(" ");
  return (
    <svg
      className="trend"
      viewBox="0 0 300 76"
      preserveAspectRatio="none"
      aria-hidden="true"
    >
      <defs>
        <linearGradient id="wash" x1="0" x2="0" y1="0" y2="1">
          <stop stopColor="currentColor" stopOpacity=".13" />
          <stop offset="1" stopColor="currentColor" stopOpacity="0" />
        </linearGradient>
      </defs>
      <polygon fill="url(#wash)" points={`0,72 ${line(values)} 300,72`} />
      {previous && (
        <polyline
          stroke="#94A3B8"
          strokeDasharray="4 4"
          points={line(previous)}
        />
      )}
      <polyline stroke="currentColor" points={line(values)} />
    </svg>
  );
}

function Chart({ groups, previous, stacked = false }) {
  const [hover, setHover] = useState(null);
  const totals = groups.map((g) => g.items.length);
  const max = Math.max(1, ...totals);
  const focus = groups[hover];
  return (
    <div className="plot">
      <div className="chart" onMouseLeave={() => setHover(null)}>
        {!stacked && <Trend values={totals} previous={previous} />}
        {groups.map(({ label, items }, i) => {
          const pending = items.filter((b) => b.status === "pending").length;
          const description = stacked
            ? `${pending} chờ duyệt / ${items.length} tiết`
            : `${items.length} tiết`;
          const hint = label + " · " + description;
          return (
            <div
              key={label}
              className="sample"
              tabIndex={0}
              aria-label={hint}
              onFocus={() => setHover(i)}
              onBlur={() => setHover(null)}
              onMouseEnter={() => setHover(i)}
            >
              {stacked && (
                <div className="stack">
                  {["pending", "reserved", "confirmed"].map((status) => (
                    <i
                      key={status}
                      className={status}
                      style={{
                        height:
                          (100 *
                            items.filter((b) => b.status === status).length) /
                            max +
                          "%",
                      }}
                    />
                  ))}
                </div>
              )}
              {focus && hover === i && <span className="hint">{hint}</span>}
            </div>
          );
        })}
      </div>
      <div className="line axis">
        <span>{groups[0].label}</span>
        <span>{groups.at(-1).label}</span>
      </div>
    </div>
  );
}

function group(bookings, day, weekly) {
  const monday = shift(day, -weekday(day));
  return weekly
    ? Array.from({ length: 6 }, (_, i) => {
        const date = shift(monday, i);
        return {
          label: dateText(date).slice(0, 5),
          items: bookings.filter((b) => b.day === date),
        };
      })
    : periods.map((p) => ({
        label: "Tiết " + p,
        items: bookings.filter((b) => b.day === day && b.period === p),
      }));
}

export function Overview({
  day,
  rooms,
  active,
  updated,
  weekly,
  compare,
  previous,
  view,
}) {
  const groups = group(active, day, weekly);
  const data = groups.flatMap((g) => g.items);
  const past =
    Array.isArray(previous) &&
    group(
      previous.filter((b) => b.status !== "cancelled"),
      shift(day, -7),
      weekly,
    );
  const prior = past && past.flatMap((g) => g.items);
  const statusCounts = ["available", "maintenance", "disabled"].map(
    (status) => ({
      status,
      n: rooms.filter((r) => r.status === status).length,
    }),
  );
  const counts = (items, index) =>
    index === 0
      ? items.length
      : items.filter((b) => b.status === "pending").length;
  return (
    <section className="metrics" aria-label="Thống kê">
      {["Tiết đã đăng ký", "Tiết chờ duyệt"].map((title, i) => {
        const total = counts(data, i);
        const before = prior && counts(prior, i);
        return (
          <article key={title}>
            <h3>
              <span className={i === 0 ? "registered" : "waiting"}>
                {i === 0 ? <CalendarCheck /> : <Clock3 />}
              </span>
              {title}
            </h3>
            <div className="figure">
              <strong>{total}</strong>
              {compare && prior && (
                <span>
                  {total !== before && (
                    <b>
                      {total > before ? "+" : ""}
                      {total - before}
                    </b>
                  )}
                  {weekly ? "Tuần trước" : "Cùng kỳ tuần trước"} · {before}
                </span>
              )}
              {compare && !prior && (
                <span>
                  {previous === null ? "Đang tải…" : "Không có dữ liệu so sánh"}
                </span>
              )}
            </div>
            <Chart
              groups={groups}
              stacked={i === 1}
              previous={past ? past.map((g) => g.items.length) : null}
            />
            <Footer updated={updated} onClick={() => view(i)} />
          </article>
        );
      })}
      <article>
        <h3>
          <span className="rooms">
            <DoorOpen />
          </span>
          Tổng số phòng
        </h3>
        <div className="figure">
          <strong>{rooms.length}</strong>
          <span>Hiện tại</span>
        </div>
        <div className="inventory">
          <div className="meter">
            {statusCounts.map(
              ({ status, n }) =>
                n > 0 && (
                  <i key={status} className={status} style={{ flex: n }} />
                ),
            )}
          </div>
          {statusCounts.map(({ status, n }) => (
            <div key={status}>
              <i className={status} />
              {labels[status]}
              <b>{n}</b>
            </div>
          ))}
        </div>
        <Footer updated={updated} onClick={() => view(2)} />
      </article>
    </section>
  );
}
