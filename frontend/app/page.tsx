"use client";

import Link from "next/link";
import { FormEvent, useState } from "react";

import Header from "@/components/Header";
import IntroScreen from "@/components/IntroScreen";
import UserOnboarding, { UserDetails } from "@/components/UserOnboarding";

type Stage = "intro" | "onboarding" | "home";

export default function HomePage() {
  const [stage, setStage] = useState<Stage>("intro");
  const [isMenuOpen, setIsMenuOpen] = useState(false);
  const [user, setUser] = useState<UserDetails | null>(null);
  const [albumCode, setAlbumCode] = useState("");

  function enterHome(details: UserDetails | null) {
    setUser(details);
    setStage("home");
  }

  function openAlbum(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (albumCode.trim()) {
      window.location.assign(`/e/${encodeURIComponent(albumCode.trim())}`);
    }
  }

  return (
    <main>
      {stage === "intro" && (
        <div className="page-shell" style={{ minHeight: "100vh", display: "grid", alignContent: "center" }}>
          <IntroScreen onFinish={() => setStage("onboarding")} />
        </div>
      )}
      {stage === "onboarding" && <UserOnboarding onComplete={enterHome} />}
      {stage === "home" && (
        <>
          <Header isMenuOpen={isMenuOpen} setIsMenuOpen={setIsMenuOpen} />
          <section className="page-shell content-section">
            {user && (
              <div className="notice">
                أهلاً بك يا <strong>{user.name}</strong> — {user.phone}
              </div>
            )}
            <form className="panel" onSubmit={openAlbum}>
              <p className="eyebrow">معرضك بانتظارك</p>
              <h1>الدخول إلى ألبوم الصور</h1>
              <p>أدخل رمز الألبوم الموجود على بطاقة الاستلام أو امسح رمز QR.</p>
              <div className="form-row">
                <label className="field">
                  رمز الألبوم
                  <input
                    className="input"
                    autoComplete="off"
                    onChange={(event) => setAlbumCode(event.target.value)}
                    placeholder="مثال: aden-event-01"
                    required
                    value={albumCode}
                  />
                </label>
                <button className="button button-primary" type="submit">فتح المعرض</button>
              </div>
              <hr className="divider" />
              <p>إدارة الألبومات ورفع الصور للمصورين</p>
              <Link className="text-link" href="/admin">فتح لوحة المصور ←</Link>
            </form>
          </section>
        </>
      )}
      <footer className="site-footer">© معامل تشرين للتصوير الرقمي · فرع عدن</footer>
    </main>
  );
}
