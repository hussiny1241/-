"use client";

import Link from "next/link";
import Image from "next/image";

interface HeaderProps {
  isMenuOpen: boolean;
  setIsMenuOpen: (open: boolean) => void;
}

export default function Header({ isMenuOpen, setIsMenuOpen }: HeaderProps) {
  return (
    <header className="site-header">
      <div className="page-shell header-inner">
        <Link className="brand" href="/" onClick={() => setIsMenuOpen(false)}>
          <Image src="/logo.png" alt="شعار معامل تشرين" width={52} height={52} priority />
          <span>
            معامل تشرين
            <small>للتصوير الرقمي · فرع عدن</small>
          </span>
        </Link>
        <button
          aria-label={isMenuOpen ? "إغلاق القائمة" : "فتح القائمة"}
          aria-expanded={isMenuOpen}
          className="menu-toggle"
          onClick={() => setIsMenuOpen(!isMenuOpen)}
          type="button"
        >
          ☰
        </button>
        <nav className={`header-links${isMenuOpen ? " open" : ""}`}>
          <Link href="/" onClick={() => setIsMenuOpen(false)}>الرئيسية</Link>
          <Link href="/admin" onClick={() => setIsMenuOpen(false)}>لوحة المصور</Link>
        </nav>
      </div>
    </header>
  );
}
