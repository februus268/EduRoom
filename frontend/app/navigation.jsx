import { useState, useEffect, useRef } from "react";
import {
  LayoutDashboard,
  CalendarDays,
  CalendarCheck,
  DoorOpen,
  Bell,
  Users,
  History,
  Menu,
  Plus,
  LogOut,
  BookOpen,
  Search,
  ChevronDown,
  Settings2,
  RefreshCw,
  School,
} from "lucide-react";
import { Brand, roles } from "./ui";

export const pages = [
  ["Tổng quan", LayoutDashboard],
  ["Lịch tuần", CalendarDays],
  ["Lịch của tôi", CalendarCheck],
  ["Phòng học", DoorOpen],
  ["Thông báo", Bell],
  ["Quản lý lịch", BookOpen],
  ["Nhật ký", History],
];

export function Sidebar({
  menu,
  user,
  school,
  page,
  navigate,
  open,
  unread,
  logout,
}) {
  const [expanded, setExpanded] = useState(true);
  function link(i) {
    const [title, Icon] = pages[i];
    return (
      <button
        key={i}
        aria-current={page === i ? "page" : undefined}
        onClick={() => navigate(i)}
      >
        <Icon />
        {title}
        {i === 4 && unread > 0 && <b>{unread}</b>}
      </button>
    );
  }
  return (
    <aside className={menu ? "visibleMenu" : ""}>
      <Brand />
      <div className="school">
        <School />
        {school}
      </div>
      <nav aria-label="Điều hướng chính">
        {[0, 1, 2, 3, 4].map(link)}
        {user.role !== "teacher" && (
          <>
            <button
              className="group-toggle"
              aria-expanded={expanded}
              onClick={() => setExpanded(!expanded)}
            >
              Quản trị <ChevronDown />
            </button>
            {expanded && (
              <>
                {link(5)}
                {link(6)}
                {user.role === "admin" && (
                  <button onClick={() => open("Tạo tài khoản")}>
                    <Users />
                    Tạo tài khoản
                  </button>
                )}
              </>
            )}
          </>
        )}
      </nav>
      <button className="settings" onClick={() => open("Cài đặt hiển thị")}>
        <Settings2 />
        Cài đặt hiển thị
      </button>
      <div className="account">
        <span className="avatar">
          {user.name
            .split(" ")
            .map((s) => s[0])
            .join("")
            .slice(-2)
            .toUpperCase()}
        </span>
        <div>
          {user.name}
          <small>{roles[user.role]}</small>
        </div>
        <button aria-label="Đăng xuất" title="Đăng xuất" onClick={logout}>
          <LogOut />
        </button>
      </div>
    </aside>
  );
}

export function Compact({ value, toggle }) {
  return (
    <button type="button" role="switch" aria-checked={value} onClick={toggle}>
      <i />
      Thu gọn
    </button>
  );
}

export function Toolbar({
  onMenu,
  search,
  query,
  refresh,
  busy,
  notices,
  unread,
  book,
  compact,
  toggle,
}) {
  const input = useRef(null);
  useEffect(() => {
    function shortcut(e) {
      if (
        (e.metaKey || e.ctrlKey) &&
        e.key.toLowerCase() === "k" &&
        !document.querySelector("dialog[open]")
      ) {
        e.preventDefault();
        input.current.focus();
      }
    }
    window.addEventListener("keydown", shortcut);
    return () => window.removeEventListener("keydown", shortcut);
  }, []);
  return (
    <header>
      <button className="mobile" aria-label="Menu" onClick={onMenu}>
        <Menu />
      </button>
      <label className="search">
        <Search />
        <input
          ref={input}
          type="search"
          aria-label="Tìm phòng, dãy nhà, thiết bị"
          placeholder="Tìm phòng, thiết bị"
          value={query}
          onChange={(e) => search(e.target.value)}
        />
        <kbd>Ctrl K</kbd>
      </label>
      <Compact value={compact} toggle={toggle} />
      <button
        className="refresh"
        disabled={busy}
        title="Làm mới"
        aria-label="Làm mới"
        onClick={refresh}
      >
        <RefreshCw />
      </button>
      <button
        className="bell"
        title="Thông báo"
        aria-label="Thông báo"
        onClick={notices}
      >
        <Bell />
        {unread > 0 && <i />}
      </button>
      <button
        className="create"
        title="Đặt phòng"
        aria-label="Đặt phòng nhanh"
        onClick={() => book()}
      >
        <Plus />
      </button>
    </header>
  );
}
