"use client";

import { FormEvent, useState } from "react";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface SelfieSearchProps {
  albumCode: string;
  onMatches: (ids: string[] | null) => void;
}

export default function SelfieSearch({ albumCode, onMatches }: SelfieSearchProps) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function search(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const file = (form.elements.namedItem("selfie") as HTMLInputElement).files?.[0];
    if (!file) return;
    setBusy(true);
    setError("");
    const data = new FormData();
    data.append("selfie", file);
    try {
      const response = await fetch(
        `${API_BASE}/api/albums/${encodeURIComponent(albumCode)}/search-selfie`,
        { method: "POST", body: data },
      );
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail || "تعذر البحث عن الصور");
      onMatches(result.matched_ids);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "تعذر الاتصال بالخادم");
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="panel" onSubmit={search}>
      <h2>ابحث عن صورك بالسيلفي</h2>
      <p>اختر صورة واضحة لوجهك. تُستخدم الصورة لمطابقة صور هذا الألبوم فقط.</p>
      <div className="form-row">
        <label className="field">
          صورة البحث
          <input className="input" accept="image/jpeg,image/png,image/webp" name="selfie" required type="file" />
        </label>
        <button className="button button-primary" disabled={busy} type="submit">
          {busy ? "جارٍ البحث…" : "ابحث عن صوري"}
        </button>
        <button className="button button-outline" onClick={() => { onMatches(null); setError(""); }} type="button">
          عرض الكل
        </button>
      </div>
      {error && <div className="notice notice-error" role="alert">{error}</div>}
    </form>
  );
}
