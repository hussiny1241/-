"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";

import Header from "@/components/Header";
import PhotoCard from "@/components/PhotoCard";
import SelfieSearch from "@/components/SelfieSearch";

interface PhotoItem {
  id: string;
  photo_number: string;
  original_name: string;
  thumb: string;
  orig: string;
}

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export default function AlbumPage() {
  const params = useParams<{ albumCode: string }>();
  const albumCode = params.albumCode;
  const [isMenuOpen, setIsMenuOpen] = useState(false);
  const [photos, setPhotos] = useState<PhotoItem[]>([]);
  const [matchedIds, setMatchedIds] = useState<string[] | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError("");
    fetch(`${API_BASE}/api/albums/${encodeURIComponent(albumCode)}/photos`, { signal: controller.signal })
      .then(async (response) => {
        const body = await response.json();
        if (!response.ok) throw new Error(body.detail || "تعذر تحميل الألبوم");
        setPhotos(body.photos);
      })
      .catch((reason: unknown) => {
        if (reason instanceof Error && reason.name !== "AbortError") setError(reason.message);
      })
      .finally(() => setLoading(false));
    return () => controller.abort();
  }, [albumCode]);

  const visiblePhotos = matchedIds
    ? photos.filter((photo) => matchedIds.includes(photo.id))
    : photos;

  return (
    <>
      <Header isMenuOpen={isMenuOpen} setIsMenuOpen={setIsMenuOpen} />
      <main className="page-shell content-section">
        <div className="gallery-heading">
          <div>
            <p className="eyebrow">معامل تشرين للتصوير الرقمي</p>
            <h1>ألبوم الصور</h1>
            <p className="muted">رمز الألبوم: {albumCode}</p>
          </div>
          <span className="muted">{photos.length} صورة</span>
        </div>
        <SelfieSearch albumCode={albumCode} onMatches={setMatchedIds} />
        {error && <div className="notice notice-error" role="alert">{error}</div>}
        {matchedIds && (
          <div className="notice" role="status">
            {matchedIds.length ? `عُثر على ${visiblePhotos.length} صورة مطابقة.` : "لم نعثر على صور مطابقة. جرّب صورة أوضح."}
          </div>
        )}
        <section>
          <div className="gallery-heading">
            <h2>{matchedIds ? "الصور المطابقة" : "كل الصور"}</h2>
          </div>
          {loading ? (
            <div className="empty-state" aria-live="polite">جارٍ تحميل الألبوم…</div>
          ) : visiblePhotos.length ? (
            <div className="photo-grid">
              {visiblePhotos.map((photo) => (
                <PhotoCard
                  key={photo.id}
                  albumCode={albumCode}
                  downloadUrl={photo.orig}
                  originalName={photo.original_name}
                  photoId={photo.id}
                  photoNumber={photo.photo_number}
                  thumbUrl={photo.thumb}
                />
              ))}
            </div>
          ) : (
            <div className="empty-state">
              {photos.length ? "لا توجد صور مطابقة حالياً." : "لا توجد صور في هذا الألبوم أو أن رمزه غير صحيح."}
            </div>
          )}
        </section>
      </main>
    </>
  );
}
