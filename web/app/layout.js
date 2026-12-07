import "./globals.css";

export const metadata = {
  title: "Hỏi đáp Visa & Thuế Úc",
  description:
    "Hỏi bằng tiếng Việt hoặc tiếng Anh về visa, thuế, super và quyền lợi lao động ở Úc. " +
    "Trả lời từ trang chính phủ Úc, có trích nguồn.",
};

export const viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: "#f7f6f2" },
    { media: "(prefers-color-scheme: dark)", color: "#16181d" },
  ],
};

export default function RootLayout({ children }) {
  return (
    <html lang="vi">
      <body>{children}</body>
    </html>
  );
}
