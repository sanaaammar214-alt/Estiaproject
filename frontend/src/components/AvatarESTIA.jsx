export default function AvatarESTIA({ size = 40 }) {
  return (
    <div style={{ width: size, height: size, borderRadius: "50%", overflow: "hidden", flexShrink: 0 }}>
      <svg viewBox="60 10 160 160" width={size} height={size} xmlns="http://www.w3.org/2000/svg" aria-label="Avatar ESTIA">
        <defs>
          <linearGradient id="head-grad" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#2A4A6B"/>
            <stop offset="50%" stopColor="#1C3A5C"/>
            <stop offset="100%" stopColor="#0D2030"/>
          </linearGradient>
          <linearGradient id="face-grad" x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stopColor="#1a3050"/>
            <stop offset="100%" stopColor="#0a1a2e"/>
          </linearGradient>
          <linearGradient id="body-grad" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#243d5a"/>
            <stop offset="100%" stopColor="#0D1B2A"/>
          </linearGradient>
          <radialGradient id="eye-glow" cx="40%" cy="35%" r="60%">
            <stop offset="0%" stopColor="#FFB380" stopOpacity="0.9"/>
            <stop offset="60%" stopColor="#E8611A" stopOpacity="0.7"/>
            <stop offset="100%" stopColor="#C84A0A" stopOpacity="1"/>
          </radialGradient>
          <linearGradient id="arm-grad" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stopColor="#1C3A5C"/>
            <stop offset="50%" stopColor="#2A4A6B"/>
            <stop offset="100%" stopColor="#1C3A5C"/>
          </linearGradient>
          <style>{`
            @keyframes estia-glow{0%,100%{opacity:0.6}50%{opacity:1}}
            @keyframes estia-glow2{0%,100%{opacity:0.6}50%{opacity:1}}
            @keyframes estia-scan{0%,100%{opacity:0}20%,80%{opacity:0.4}50%{opacity:0.8}}
            @keyframes estia-bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-3px)}}
            .estia-g{animation:estia-glow 2s ease-in-out infinite}
            .estia-g2{animation:estia-glow2 2s ease-in-out infinite 1s}
            .estia-scan{animation:estia-scan 3s ease-in-out infinite}
            .estia-bob{animation:estia-bob 4s ease-in-out infinite}
          `}</style>
        </defs>
        <g className="estia-bob" transform="translate(200,10)">
          <line x1="108" y1="8" x2="104" y2="28" stroke="#3A6A9A" strokeWidth="2" strokeLinecap="round"/>
          <circle className="estia-g" cx="104" cy="6" r="5" fill="#E8611A"/>
          <circle cx="104" cy="6" r="2.5" fill="#FFD0A0"/>
          <line x1="172" y1="8" x2="176" y2="28" stroke="#3A6A9A" strokeWidth="2" strokeLinecap="round"/>
          <circle className="estia-g2" cx="176" cy="6" r="4" fill="#FF8C42"/>
          <circle cx="176" cy="6" r="2" fill="#FFD0A0"/>
          <rect x="52" y="26" width="176" height="108" rx="28" fill="url(#head-grad)"/>
          <rect x="54" y="28" width="172" height="104" rx="26" fill="none" stroke="#3A6A9A" strokeWidth="1" strokeOpacity="0.6"/>
          <rect x="62" y="36" width="156" height="92" rx="20" fill="url(#face-grad)"/>
          <rect x="74" y="46" width="52" height="6" rx="3" fill="#3A6A9A"/>
          <rect x="154" y="46" width="52" height="6" rx="3" fill="#3A6A9A"/>
          <rect x="74" y="46" width="52" height="2" rx="1" fill="#5A9ACA" opacity="0.6"/>
          <rect x="154" y="46" width="52" height="2" rx="1" fill="#5A9ACA" opacity="0.6"/>
          <rect x="70" y="56" width="60" height="38" rx="14" fill="#060e1a"/>
          <rect x="72" y="58" width="56" height="34" rx="12" fill="#0a1628"/>
          <ellipse cx="100" cy="75" rx="18" ry="18" fill="url(#eye-glow)"/>
          <ellipse className="estia-g" cx="100" cy="75" rx="14" ry="14" fill="#E8611A"/>
          <ellipse cx="100" cy="75" rx="9" ry="9" fill="#0a1628"/>
          <ellipse cx="100" cy="75" rx="5" ry="5" fill="#E8611A" opacity="0.6"/>
          <circle cx="100" cy="75" r="3" fill="#060e1a"/>
          <ellipse cx="106" cy="69" rx="4" ry="2.5" fill="white" opacity="0.8" transform="rotate(-25 106 69)"/>
          <circle cx="94" cy="80" r="1.5" fill="white" opacity="0.3"/>
          <rect className="estia-scan" x="73" y="70" width="54" height="2" rx="1" fill="#E8611A"/>
          <rect x="150" y="56" width="60" height="38" rx="14" fill="#060e1a"/>
          <rect x="152" y="58" width="56" height="34" rx="12" fill="#0a1628"/>
          <ellipse cx="180" cy="75" rx="18" ry="18" fill="url(#eye-glow)"/>
          <ellipse className="estia-g2" cx="180" cy="75" rx="14" ry="14" fill="#E8611A"/>
          <ellipse cx="180" cy="75" rx="9" ry="9" fill="#0a1628"/>
          <ellipse cx="180" cy="75" rx="5" ry="5" fill="#E8611A" opacity="0.6"/>
          <circle cx="180" cy="75" r="3" fill="#060e1a"/>
          <ellipse cx="186" cy="69" rx="4" ry="2.5" fill="white" opacity="0.8" transform="rotate(-25 186 69)"/>
          <circle cx="174" cy="80" r="1.5" fill="white" opacity="0.3"/>
          <rect className="estia-scan" x="153" y="70" width="54" height="2" rx="1" fill="#E8611A"/>
          <circle cx="68" cy="90" r="3" fill="#3A6A9A" opacity="0.5"/>
          <circle cx="68" cy="98" r="3" fill="#3A6A9A" opacity="0.4"/>
          <circle cx="68" cy="106" r="3" fill="#3A6A9A" opacity="0.3"/>
          <circle cx="212" cy="90" r="3" fill="#3A6A9A" opacity="0.5"/>
          <circle cx="212" cy="98" r="3" fill="#3A6A9A" opacity="0.4"/>
          <circle cx="212" cy="106" r="3" fill="#3A6A9A" opacity="0.3"/>
          <rect x="110" y="100" width="60" height="18" rx="9" fill="#060e1a"/>
          <rect x="112" y="102" width="56" height="14" rx="7" fill="#0D1B2A"/>
          <path d="M116,108 Q140,120 164,108" stroke="#E8611A" strokeWidth="2.5" fill="none" strokeLinecap="round"/>
          <circle cx="116" cy="108" r="2.5" fill="#E8611A"/>
          <circle cx="164" cy="108" r="2.5" fill="#E8611A"/>
          <rect x="116" y="134" width="48" height="20" rx="6" fill="url(#head-grad)"/>
          <rect x="42" y="154" width="196" height="100" rx="28" fill="url(#body-grad)"/>
          <rect x="60" y="166" width="160" height="76" rx="18" fill="#0a1628"/>
          <circle cx="140" cy="204" r="22" fill="#1C3A5C" stroke="#E8611A" strokeWidth="1.5"/>
          <circle cx="140" cy="204" r="16" fill="#0D1B2A"/>
          <circle className="estia-g" cx="140" cy="204" r="11" fill="#E8611A" opacity="0.2"/>
          <circle cx="140" cy="204" r="8" fill="#E8611A"/>
          <circle cx="140" cy="204" r="4" fill="#FFB380"/>
          <circle cx="140" cy="204" r="2" fill="white"/>
          <rect x="10" y="158" width="30" height="70" rx="15" fill="url(#arm-grad)"/>
          <rect x="14" y="228" width="22" height="18" rx="8" fill="url(#head-grad)"/>
          <rect x="240" y="158" width="30" height="70" rx="15" fill="url(#arm-grad)"/>
          <rect x="244" y="228" width="22" height="18" rx="8" fill="url(#head-grad)"/>
        </g>
      </svg>
    </div>
  );
}
