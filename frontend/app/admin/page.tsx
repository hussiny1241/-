"use client";

import { FormEvent, useEffect, useState } from "react";
import Image from "next/image";

import Header from "@/components/Header";
import PhotoCard from "@/components/PhotoCard";

interface PhotoItem {
  id: string;
  photo_number: string;
  original_name: string;
  thumb: string;
  orig: string;
}

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export default function AdminPage() {
  const [token, setToken] = useState("");
  const [tokenInput, setTokenInput] = useState("");
  const [code, setCode] = useState("");
  const [title, setTitle] = useState("");
  const [photos, setPhotos] = useState<PhotoItem[]>([]);
  const [qrUrl, setQrUrl] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [isMenuOpen, setIsMenuOpen] = useState(false);

  useEffect(() => {
    setToken(sessionStorage.getItem("adminToken") || "");
  }, []);

  async function api(path: string, init: RequestInit = {}) {
    const headers = new Headers(init.headers);
    headers.set("X-Admin-Token", token);
    const response = await fetch(`${API_BASE}${path}`, { ...init, headers });
    const body = response.headers.get("content-type")?.includes("application/json")
      ? await response.json()
      : null;
    if (!response.ok) throw new Error(body?.detail || `فشل الطلب (${response.status})`);
    return { response, body };
  }

  async function saveToken(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const value = tokenInput.trim();
    if (!value) return;
    setBusy(true);
    setError("");
    setMessage("");
    try {
      const response = await fetch(`${API_BASE}/api/admin/session`, {
        headers: { "X-Admin-Token": value },
      });
      const body = await response.json();
      if (!response.ok) throw new Error(body.detail || "رمز الإدارة غير صحيح");
      sessionStorage.setItem("adminToken", value);
      setToken(value);
      setMessage("تم التحقق من الرمز وحفظه لهذه الجلسة.");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "تعذر التحقق من الرمز");
    } finally {
      setBusy(false);
    }
  }

  async function loadAlbum(albumCode = code.trim()) {
    if (!albumCode) return;
    const response = await fetch(`${API_BASE}/api/albums/${encodeURIComponent(albumCode)}/photos`);
    const body = await response.json();
    if (!response.ok) throw new Error(body.detail || "تعذر جلب الصور");
    setPhotos(body.photos);
  }

  async function loadQr(albumCode: string) {
    const { response } = await api(`/api/albums/${encodeURIComponent(albumCode)}/qr`);
    const nextUrl = URL.createObjectURL(await response.blob());
    setQrUrl((previous) => {
      if (previous) URL.revokeObjectURL(previous);
      return nextUrl;
    });
  }

  async function createAlbum(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setMessage("");
    try {
      await api("/api/albums", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ code: code.trim(), title: title.trim() }),
      });
      await Promise.all([loadAlbum(), loadQr(code.trim())]);
      setMessage("تم إنشاء الألبوم بنجاح.");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "تعذر إنشاء الألبوم");
    } finally {
      setBusy(false);
    }
  }

  async function showAlbum() {
    setBusy(true);
    setError("");
    setMessage("");
    try {
      await loadAlbum();
      await loadQr(code.trim());
      setMessage("تم تحميل بيانات الألبوم.");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "تعذر تحميل الألبوم");
    } finally {
      setBusy(false);
    }
  }

  async function uploadFiles(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const input = form.elements.namedItem("photos") as HTMLInputElement;
    const files = Array.from(input.files || []);
    if (!files.length || !code.trim()) {
      setError("اختر الألبوم والصور أولاً.");
      return;
    }
    setBusy(true);
    setError("");
    setMessage("");
    let uploaded = 0;
    try {
      for (const file of files) {
        const data = new FormData();
        data.append("file", file);
        await api(`/api/albums/${encodeURIComponent(code.trim())}/upload`, {
          method: "POST",
          body: data,
        });
        uploaded += 1;
      }
      await loadAlbum();
      form.reset();
      setMessage(`تم رفع ${uploaded} من ${files.length} صورة.`);
    } catch (reason) {
      await loadAlbum().catch(() => undefined);
      setError(`${reason instanceof Error ? reason.message : "تعذر رفع الصور"} (اكتمل رفع ${uploaded} من ${files.length}).`);
    } finally {
      setBusy(false);
    }
  }

  async function deletePhoto(photoId: string) {
    if (!window.confirm("هل تريد حذف هذه الصورة نهائياً؟")) return;
    setBusy(true);
    setError("");
    try {
      await api(`/api/albums/${encodeURIComponent(code.trim())}/photos/${encodeURIComponent(photoId)}`, {
        method: "DELETE",
      });
      await loadAlbum();
      setMessage("تم حذف الصورة.");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "تعذر حذف الصورة");
    } finally {
      setBusy(false);
    }
  }

  function logout() {
    sessionStorage.removeItem("adminToken");
    setToken("");
    setTokenInput("");
    setPhotos([]);
    setQrUrl((previous) => {
      if (previous) URL.revokeObjectURL(previous);
      return "";
    });
  }

  return (
    <>
      <Header isMenuOpen={isMenuOpen} setIsMenuOpen={setIsMenuOpen} />
      <main className="page-shell content-section">
        <div className="gallery-heading">
          <div>
            <p className="eyebrow">إدارة المعرض</p>
            <h1>لوحة المصور</h1>
          </div>
          {token && <button className="button button-outline" onClick={logout} type="button">إنهاء الجلسة</button>}
        </div>

        {!token ? (
          <form className="panel" onSubmit={saveToken}>
            <h2>دخول المصور</h2>
            <p>أدخل رمز الإدارة. لا يُحفظ الرمز إلا في sessionStorage لهذه الجلسة.</p>
            <div className="form-row">
              <label className="field">
                رمز الإدارة
                <input className="input" autoComplete="current-password" onChange={(event) => setTokenInput(event.target.value)} required type="password" value={tokenInput} />
              </label>
              <button className="button button-primary" disabled={busy} type="submit">متابعة</button>
            </div>
          </form>
        ) : (
          <>
            <section className="admin-layout">
              <div className="panel">
                <h2>إنشاء ألبوم أو فتحه</h2>
                <form onSubmit={createAlbum}>
                  <div className="form-row">
                    <label className="field">
                      رمز الألبوم
                      <input className="input" onChange={(event) => setCode(event.target.value)} pattern="[A-Za-z0-9][A-Za-z0-9_-]{2,63}" required value={code} />
                    </label>
                    <label className="field">
                      اسم المناسبة
                      <input className="input" onChange={(event) => setTitle(event.target.value)} required value={title} />
                    </label>
                  </div>
                  <div className="form-row" style={{ marginTop: 14 }}>
                    <button className="button button-primary" disabled={busy} type="submit">إنشاء ألبوم</button>
                    <button className="button button-outline" disabled={busy} onClick={() => void showAlbum()} type="button">
                      فتح ألبوم موجود
                    </button>
                  </div>
                </form>
                <hr className="divider" />
                <form onSubmit={uploadFiles}>
                  <label className="field">
                    رفع صور متعددة
                    <input className="input" accept="image/jpeg,image/png,image/webp" multiple name="photos" required type="file" />
                  </label>
                  <button className="button button-primary" disabled={busy || !code.trim()} style={{ marginTop: 14 }} type="submit">
                    {busy ? "جارٍ التنفيذ…" : "رفع الصور"}
                  </button>
                  <p className="muted">الحد الأقصى لكل صورة: 25 ميغابايت. الصيغ: JPG وPNG وWEBP.</p>
                </form>
              </div>

              <aside className="panel">
                <h2>رمز QR</h2>
                {qrUrl ? (
                  <>
                    <Image alt={`رمز QR للألبوم ${code}`} className="qr-preview" height={220} src={qrUrl} unoptimized width={220} />
                    <p><a className="text-link" download={`qr-${code}.png`} href={qrUrl}>تنزيل رمز QR</a></p>
                  </>
                ) : <p>افتح ألبوماً أو أنشئه لعرض رمز QR الخاص به.</p>}
              </aside>
            </section>
            {message && <div className="notice notice-success" role="status">{message}</div>}
            {error && <div className="notice notice-error" role="alert">{error}</div>}
            <section>
              <div className="gallery-heading">
                <h2>صور الألبوم {code && `— ${code}`}</h2>
                <span className="muted">{photos.length} صورة</span>
              </div>
              {photos.length ? (
                <div className="photo-grid">
                  {photos.map((photo) => (
                    <PhotoCard
                      key={photo.id}
                      albumCode={code}
                      downloadUrl={photo.orig}
                      onDelete={deletePhoto}
                      originalName={photo.original_name}
                      photoId={photo.id}
                      photoNumber={photo.photo_number}
                      thumbUrl={photo.thumb}
                    />
                  ))}
                </div>
              ) : <div className="empty-state">لا توجد صور محملة لهذا الألبوم بعد.</div>}
            </section>
          </>
        )}
        {message && !token && <div className="notice notice-success">{message}</div>}
        {error && !token && <div className="notice notice-error">{error}</div>}
      </main>
    </>
  );
}
