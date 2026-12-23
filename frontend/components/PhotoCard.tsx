import Image from "next/image";

interface PhotoCardProps {
  photoId: string;
  photoNumber: string;
  originalName: string;
  thumbUrl: string;
  downloadUrl: string;
  albumCode: string;
  shopWhatsapp?: string;
  onDelete?: (photoId: string) => void;
}

export default function PhotoCard({
  photoId,
  photoNumber,
  originalName,
  thumbUrl,
  downloadUrl,
  albumCode,
  shopWhatsapp = "967784666167",
  onDelete,
}: PhotoCardProps) {
  const message = encodeURIComponent(
    `مرحباً، أرغب بطلب طباعة/تعديل صورة من الألبوم: ${albumCode}\nاسم الصورة: ${originalName}\nرقم الصورة: ${photoNumber}`,
  );
  const whatsappUrl = `https://wa.me/${shopWhatsapp}?text=${message}`;

  return (
    <article className="photo-card" data-photo-id={photoId}>
      <div className="photo-frame">
        <Image src={thumbUrl} alt={originalName} width={800} height={600} unoptimized loading="lazy" />
        <span className="photo-number">{photoNumber}</span>
      </div>
      <div className="photo-info">
        <strong title={originalName}>{originalName}</strong>
        <small>رقم الصورة: {photoNumber}</small>
      </div>
      <div className="photo-actions">
        <a className="button button-primary" href={downloadUrl} rel="noreferrer" target="_blank">
          تحميل
        </a>
        <a className="button wa-button" href={whatsappUrl} rel="noreferrer" target="_blank">
          واتساب
        </a>
        {onDelete && (
          <button className="button button-danger" onClick={() => onDelete(photoId)} type="button" aria-label={`حذف ${originalName}`}>
            حذف
          </button>
        )}
      </div>
    </article>
  );
}
