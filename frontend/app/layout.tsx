import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "معامل تشرين | مشاركة الصور",
  description: "معرض صور معامل تشرين للتصوير الرقمي - فرع عدن",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="ar" dir="rtl">
      <body>{children}</body>
    </html>
  );
}
