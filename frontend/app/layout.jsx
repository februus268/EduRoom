import "@coreui/coreui/dist/css/coreui.min.css";
import "@fontsource/be-vietnam-pro/400.css";
import "@fontsource/be-vietnam-pro/500.css";
import "@fontsource/be-vietnam-pro/600.css";
import "@fontsource/be-vietnam-pro/700.css";
import "./style.css";
import "./login.css";
export const metadata = {
  title: "EduRoom | Quản lý phòng học",
  icons: {
    icon: [
      { url: "/favicon.ico", sizes: "16x16 32x32 48x48 64x64" },
      { url: "/eduroom.svg", type: "image/svg+xml", sizes: "any" },
    ],
  },
};
export default function Layout({ children }) {
  return (
    <html lang="vi">
      <body>{children}</body>
    </html>
  );
}
