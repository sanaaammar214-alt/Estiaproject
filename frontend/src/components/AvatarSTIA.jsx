// Avatar ESTIA — réseau de neurones (orange néon), réutilisable partout.
// Props : size (diamètre px) ; bgColor (fond du disque ; "transparent" laisse
// apparaître le réseau sur l'arrière-plan, ex. le cercle beige du hero).
// overflow:hidden clippe le SVG carré au disque (sinon les coins dépassent → effet carré).
export default function AvatarSTIA({ size = 48, bgColor = "#0D1B2A" }) {
  return (
    <div style={{
      width: size, height: size,
      background: bgColor,
      borderRadius: '50%',
      overflow: 'hidden',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      flexShrink: 0
    }}>
      <svg viewBox="0 0 512 512" width={size * 0.85} height={size * 0.85}>
        <defs>
          <filter id="neon-estia">
            <feGaussianBlur in="SourceGraphic" stdDeviation="4" result="b1"/>
            <feGaussianBlur in="SourceGraphic" stdDeviation="10" result="b2"/>
            <feMerge>
              <feMergeNode in="b2"/>
              <feMergeNode in="b1"/>
              <feMergeNode in="SourceGraphic"/>
            </feMerge>
          </filter>
          <filter id="hub-estia">
            <feGaussianBlur in="SourceGraphic" stdDeviation="5" result="b1"/>
            <feMerge>
              <feMergeNode in="b1"/>
              <feMergeNode in="SourceGraphic"/>
            </feMerge>
          </filter>
          <radialGradient id="aura-estia" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#E8611A" stopOpacity="0.22"/>
            <stop offset="35%" stopColor="#E8611A" stopOpacity="0.10"/>
            <stop offset="65%" stopColor="#E8611A" stopOpacity="0.04"/>
            <stop offset="100%" stopColor="#E8611A" stopOpacity="0"/>
          </radialGradient>
        </defs>
        <rect width="512" height="512" fill={bgColor}/>
        <g filter="url(#neon-estia)">
          <line x1="256" y1="256" x2="268" y2="196" stroke="#E8611A" strokeWidth="1.1" strokeOpacity="0.6"/>
          <line x1="256" y1="256" x2="318" y2="248" stroke="#E8611A" strokeWidth="1.1" strokeOpacity="0.6"/>
          <line x1="256" y1="256" x2="302" y2="312" stroke="#E8611A" strokeWidth="1.1" strokeOpacity="0.6"/>
          <line x1="256" y1="256" x2="214" y2="308" stroke="#E8611A" strokeWidth="1.1" strokeOpacity="0.6"/>
          <line x1="256" y1="256" x2="194" y2="242" stroke="#E8611A" strokeWidth="1.1" strokeOpacity="0.6"/>
          <line x1="256" y1="256" x2="238" y2="192" stroke="#E8611A" strokeWidth="1.1" strokeOpacity="0.6"/>
          <line x1="268" y1="196" x2="318" y2="248" stroke="#E8611A" strokeWidth="1.1" strokeOpacity="0.6"/>
          <line x1="302" y1="312" x2="214" y2="308" stroke="#E8611A" strokeWidth="1.1" strokeOpacity="0.6"/>
          <line x1="194" y1="242" x2="238" y2="192" stroke="#E8611A" strokeWidth="1.1" strokeOpacity="0.6"/>
          <line x1="268" y1="196" x2="282" y2="136" stroke="#E8611A" strokeWidth="0.75" strokeOpacity="0.42"/>
          <line x1="268" y1="196" x2="345" y2="168" stroke="#E8611A" strokeWidth="0.75" strokeOpacity="0.42"/>
          <line x1="318" y1="248" x2="374" y2="246" stroke="#E8611A" strokeWidth="0.75" strokeOpacity="0.42"/>
          <line x1="302" y1="312" x2="352" y2="322" stroke="#E8611A" strokeWidth="0.75" strokeOpacity="0.42"/>
          <line x1="214" y1="308" x2="208" y2="370" stroke="#E8611A" strokeWidth="0.75" strokeOpacity="0.42"/>
          <line x1="194" y1="242" x2="134" y2="224" stroke="#E8611A" strokeWidth="0.75" strokeOpacity="0.42"/>
          <line x1="238" y1="192" x2="184" y2="150" stroke="#E8611A" strokeWidth="0.75" strokeOpacity="0.42"/>
          <line x1="282" y1="136" x2="258" y2="72" stroke="#E8611A" strokeWidth="0.5" strokeOpacity="0.28"/>
          <line x1="345" y1="168" x2="338" y2="94" stroke="#E8611A" strokeWidth="0.5" strokeOpacity="0.28"/>
          <line x1="374" y1="246" x2="430" y2="252" stroke="#E8611A" strokeWidth="0.5" strokeOpacity="0.28"/>
          <line x1="352" y1="322" x2="404" y2="352" stroke="#E8611A" strokeWidth="0.5" strokeOpacity="0.28"/>
          <line x1="208" y1="370" x2="172" y2="418" stroke="#E8611A" strokeWidth="0.5" strokeOpacity="0.28"/>
          <line x1="134" y1="224" x2="78" y2="254" stroke="#E8611A" strokeWidth="0.5" strokeOpacity="0.28"/>
          <line x1="184" y1="150" x2="102" y2="154" stroke="#E8611A" strokeWidth="0.5" strokeOpacity="0.28"/>
        </g>
        <g filter="url(#neon-estia)">
          <circle cx="268" cy="196" r="6" fill="#E8611A"/>
          <circle cx="318" cy="248" r="5" fill="#E8611A"/>
          <circle cx="302" cy="312" r="6" fill="#E8611A"/>
          <circle cx="214" cy="308" r="5" fill="#E8611A"/>
          <circle cx="194" cy="242" r="6" fill="#E8611A"/>
          <circle cx="238" cy="192" r="5" fill="#E8611A"/>
          <circle cx="282" cy="136" r="5" fill="#E8611A" opacity="0.75"/>
          <circle cx="345" cy="168" r="4" fill="#E8611A" opacity="0.75"/>
          <circle cx="374" cy="246" r="5" fill="#E8611A" opacity="0.75"/>
          <circle cx="352" cy="322" r="4" fill="#E8611A" opacity="0.75"/>
          <circle cx="208" cy="370" r="4" fill="#E8611A" opacity="0.75"/>
          <circle cx="134" cy="224" r="4" fill="#E8611A" opacity="0.75"/>
          <circle cx="184" cy="150" r="5" fill="#E8611A" opacity="0.75"/>
          <circle cx="258" cy="72" r="4" fill="#E8611A" opacity="0.55"/>
          <circle cx="338" cy="94" r="5" fill="#E8611A" opacity="0.55"/>
          <circle cx="430" cy="252" r="5" fill="#E8611A" opacity="0.55"/>
          <circle cx="404" cy="352" r="4" fill="#E8611A" opacity="0.55"/>
          <circle cx="172" cy="418" r="5" fill="#E8611A" opacity="0.55"/>
          <circle cx="78" cy="254" r="4" fill="#E8611A" opacity="0.55"/>
          <circle cx="102" cy="154" r="5" fill="#E8611A" opacity="0.55"/>
        </g>
        <circle cx="256" cy="256" r="88" fill="url(#aura-estia)"/>
        <circle cx="256" cy="256" r="12" fill="#E8611A" filter="url(#hub-estia)"/>
        <circle cx="256" cy="256" r="4" fill="#FFFFFF"/>
      </svg>
    </div>
  )
}
