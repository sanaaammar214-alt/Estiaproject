export default function AvatarESTIAOrb({ size = 72 }) {
  return (
    <div style={{
      width: size, height: size, borderRadius: "50%",
      background: "#060d18", display: "flex",
      alignItems: "center", justifyContent: "center",
      flexShrink: 0, overflow: "hidden"
    }}>
      <svg viewBox="0 0 64 64" width={size} height={size}>
        <defs>
          <style>{`
            @keyframes orbit1 { from{transform:rotate(0deg)} to{transform:rotate(360deg)} }
            @keyframes orbit2 { from{transform:rotate(0deg)} to{transform:rotate(-360deg)} }
            @keyframes orbit3 { from{transform:rotate(0deg)} to{transform:rotate(360deg)} }
            @keyframes twinkle1 { 0%,100%{opacity:0.5} 50%{opacity:1} }
            @keyframes twinkle2 { 0%,100%{opacity:0.3} 60%{opacity:0.9} }
            @keyframes twinkle3 { 0%,100%{opacity:0.7} 40%{opacity:0.2} }
            .orb-o1{animation:orbit1 6s linear infinite;transform-origin:32px 32px}
            .orb-o2{animation:orbit2 11s linear infinite;transform-origin:32px 32px}
            .orb-o3{animation:orbit3 18s linear infinite;transform-origin:32px 32px}
            .orb-t1{animation:twinkle1 2s ease-in-out infinite}
            .orb-t2{animation:twinkle2 1.7s ease-in-out infinite 0.5s}
            .orb-t3{animation:twinkle3 2.4s ease-in-out infinite 1s}
            .orb-t4{animation:twinkle1 1.5s ease-in-out infinite 1.5s}
            .orb-t5{animation:twinkle2 2.2s ease-in-out infinite 0.3s}
            .orb-t6{animation:twinkle3 1.9s ease-in-out infinite 0.8s}
          `}</style>
        </defs>
        <circle cx="32" cy="32" r="32" fill="#060d18"/>
        <circle cx="10" cy="8"  r="0.8" fill="white" opacity="0.5"/>
        <circle cx="52" cy="6"  r="0.6" fill="white" opacity="0.4"/>
        <circle cx="58" cy="20" r="0.7" fill="white" opacity="0.6"/>
        <circle cx="5"  cy="40" r="0.5" fill="white" opacity="0.3"/>
        <circle cx="55" cy="55" r="0.8" fill="white" opacity="0.5"/>
        <circle cx="8"  cy="55" r="0.6" fill="white" opacity="0.4"/>
        <circle cx="48" cy="58" r="0.5" fill="white" opacity="0.3"/>
        <circle cx="32" cy="32" r="10" fill="none" stroke="#E8611A" strokeWidth="0.3" strokeOpacity="0.2"/>
        <circle cx="32" cy="32" r="18" fill="none" stroke="#E8611A" strokeWidth="0.3" strokeOpacity="0.15"/>
        <circle cx="32" cy="32" r="26" fill="none" stroke="#E8611A" strokeWidth="0.3" strokeOpacity="0.1"/>
        <g className="orb-o1">
          <circle className="orb-t1" cx="32" cy="22" r="2.5" fill="#E8611A"/>
          <circle className="orb-t4" cx="32" cy="42" r="2"   fill="#FF8C42"/>
        </g>
        <g className="orb-o2">
          <circle className="orb-t2" cx="14" cy="32" r="3"   fill="#E8611A"/>
          <circle className="orb-t5" cx="50" cy="32" r="2"   fill="#FF8C42"/>
          <circle className="orb-t3" cx="32" cy="14" r="1.5" fill="#ffb380"/>
        </g>
        <g className="orb-o3">
          <circle className="orb-t3" cx="13" cy="19" r="1.8" fill="#E8611A" opacity="0.7"/>
          <circle className="orb-t6" cx="51" cy="45" r="1.5" fill="#FF8C42" opacity="0.7"/>
          <circle className="orb-t1" cx="51" cy="19" r="1.2" fill="#ffb380" opacity="0.6"/>
          <circle className="orb-t4" cx="13" cy="45" r="1.5" fill="#E8611A" opacity="0.6"/>
        </g>
        <circle cx="32" cy="32" r="7"   fill="#E8611A" opacity="0.15"/>
        <circle cx="32" cy="32" r="4"   fill="#E8611A" opacity="0.6"/>
        <circle cx="32" cy="32" r="2.5" fill="#E8611A"/>
        <circle cx="32" cy="32" r="1.2" fill="#ffffff"/>
      </svg>
    </div>
  );
}
