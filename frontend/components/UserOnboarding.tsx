"use client";

import { FormEvent, useState } from "react";

export interface UserDetails {
  name: string;
  phone: string;
}

interface UserOnboardingProps {
  onComplete: (data: UserDetails | null) => void;
}

export default function UserOnboarding({ onComplete }: UserOnboardingProps) {
  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    onComplete({ name: name.trim(), phone: phone.trim() });
  }

  return (
    <section className="page-shell content-section">
      <form className="panel" onSubmit={submit}>
        <p className="eyebrow">مرحباً بك</p>
        <h2>لنبدأ بالبحث عن ألبومك</h2>
        <p>أدخل اسمك ورقم هاتفك للمتابعة. لا تُرسل هذه البيانات إلى الخادم.</p>
        <div className="form-row">
          <label className="field">
            الاسم
            <input className="input" autoComplete="name" value={name} onChange={(event) => setName(event.target.value)} required />
          </label>
          <label className="field">
            رقم الهاتف
            <input className="input" autoComplete="tel" inputMode="tel" value={phone} onChange={(event) => setPhone(event.target.value)} required />
          </label>
        </div>
        <button className="button button-primary" type="submit" style={{ marginTop: 18 }}>
          متابعة
        </button>
        <button className="text-link" onClick={() => onComplete(null)} type="button" style={{ marginInlineStart: 16, border: 0, background: "transparent", cursor: "pointer" }}>
          تخطي
        </button>
      </form>
    </section>
  );
}
