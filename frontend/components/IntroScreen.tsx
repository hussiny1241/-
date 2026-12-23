import Image from "next/image";

interface IntroScreenProps {
  onFinish: () => void;
}

export default function IntroScreen({ onFinish }: IntroScreenProps) {
  return (
    <section className="hero">
      <div className="hero-content">
        <Image className="hero-logo" src="/logo.png" alt="معامل تشرين للتصوير الرقمي" width={160} height={160} priority />
        <p className="eyebrow">ذكرياتك في مكان واحد</p>
        <h1>صور مناسبتك، أقرب إليك</h1>
        <p>
          اعثر على صورك بسهولة، استعرضها بجودة عالية، واطلب طباعتها مباشرة من
          معامل تشرين للتصوير الرقمي في عدن.
        </p>
        <button className="button button-light" onClick={onFinish} type="button">
          ابدأ الآن <span aria-hidden="true">←</span>
        </button>
      </div>
    </section>
  );
}
