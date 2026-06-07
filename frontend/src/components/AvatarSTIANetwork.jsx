// Avatar « réseau de neurones » d'ESTIA pour le hero de la landing page.
// Reprend le réseau dense multi-anneaux de l'AvatarSTIA original (hub + 6
// inner + 9 mid + 11 outer + 7 far outliers) et ajoute 6 nœuds fonctionnels
// labellisés (Discussion / Mon Profil / Candidature / Écosystème / Données /
// Validé) sur des positions choisies du mid ring.

// --- Nœuds -----------------------------------------------------------------

const HUB = { id: 0, x: 256, y: 256, r: 12 };

const INNER = [
  { id: 1, x: 268, y: 196, r: 6 },
  { id: 2, x: 318, y: 248, r: 5 },
  { id: 3, x: 302, y: 312, r: 6 },
  { id: 4, x: 214, y: 308, r: 5 },
  { id: 5, x: 194, y: 242, r: 6 },
  { id: 6, x: 238, y: 192, r: 5 },
];

const MID = [
  { id: 7,  x: 282, y: 136, r: 5 },
  { id: 8,  x: 345, y: 168, r: 4 },
  { id: 9,  x: 374, y: 246, r: 5 },
  { id: 10, x: 352, y: 322, r: 4 },
  { id: 11, x: 292, y: 372, r: 5 },
  { id: 12, x: 208, y: 370, r: 4 },
  { id: 13, x: 146, y: 316, r: 5 },
  { id: 14, x: 134, y: 224, r: 4 },
  { id: 15, x: 184, y: 150, r: 5 },
];

const OUTER = [
  { id: 16, x: 258, y:  72, r: 4 },
  { id: 17, x: 338, y:  94, r: 5 },
  { id: 18, x: 406, y: 152, r: 4 },
  { id: 19, x: 430, y: 252, r: 5 },
  { id: 20, x: 404, y: 352, r: 4 },
  { id: 21, x: 336, y: 418, r: 4 },
  { id: 22, x: 172, y: 418, r: 5 },
  { id: 23, x: 102, y: 354, r: 4 },
  { id: 24, x:  78, y: 254, r: 4 },
  { id: 25, x: 102, y: 154, r: 5 },
  { id: 26, x: 170, y:  94, r: 4 },
];

const FAR = [
  { id: 27, x: 300, y:  42, r: 4 },
  { id: 28, x: 460, y: 196, r: 4 },
  { id: 29, x: 432, y: 390, r: 4 },
  { id: 30, x: 214, y: 448, r: 4 },
  { id: 31, x:  56, y: 310, r: 4 },
  { id: 32, x:  80, y: 130, r: 4 },
  { id: 33, x: 212, y:  52, r: 4 },
];

const NODES_BY_ID = Object.fromEntries(
  [HUB, ...INNER, ...MID, ...OUTER, ...FAR].map((n) => [n.id, n])
);

// --- Arêtes ----------------------------------------------------------------

const EDGES_CORE = [
  [0, 1], [0, 2], [0, 3], [0, 4], [0, 5], [0, 6],
  [1, 2], [3, 4], [5, 6],
];

const EDGES_MID = [
  // inner → mid
  [1, 7], [1, 8], [2, 9], [3, 10], [3, 11], [4, 12], [4, 13], [5, 14], [6, 15],
  // mid ring (cross-links)
  [7, 8], [8, 9], [9, 10], [10, 11], [11, 12], [12, 13], [13, 14], [14, 15], [15, 7],
];

const EDGES_OUTER = [
  // mid → outer
  [7, 16], [7, 26], [8, 17], [9, 18], [9, 19], [10, 20], [11, 21], [12, 22],
  [13, 23], [14, 24], [15, 25],
  // outer ring
  [16, 17], [17, 18], [18, 19], [19, 20], [20, 21], [21, 22], [22, 23],
  [23, 24], [24, 25], [25, 26], [26, 16],
  // outer → far outliers
  [16, 33], [17, 27], [18, 28], [19, 28], [20, 29], [21, 29], [22, 30],
  [23, 31], [24, 31], [25, 32], [26, 32], [26, 33],
];

// --- Nœuds fonctionnels (labellisés) ---------------------------------------

const SPECIAL = [
  { id: 7,  label: "Discussion",  icone: "bubble", delay: 0.0 },
  { id: 9,  label: "Mon Profil",  icone: "user",   delay: 0.5 },
  { id: 11, label: "Candidature", icone: "doc",    delay: 1.0 },
  { id: 13, label: "Écosystème",  icone: "globe",  delay: 1.5 },
  { id: 15, label: "Données",     icone: "chart",  delay: 2.0 },
  { id: 8,  label: "Validé",      icone: "check",  delay: 2.5 },
];

const SPECIAL_IDS = new Set(SPECIAL.map((s) => s.id));

// --- Icônes (12 px, centrées sur (0,0)) ------------------------------------

function IconeNoeud({ nom }) {
  const common = {
    stroke: "#E8611A",
    fill: "none",
    strokeWidth: 1.6,
    strokeLinecap: "round",
    strokeLinejoin: "round",
  };
  switch (nom) {
    case "bubble":
      return (
        <g {...common}>
          <path d="M-6,-4 h10 a2.5,2.5 0 0 1 2.5,2.5 v3 a2.5,2.5 0 0 1 -2.5,2.5 h-3 l-2.5,2.5 v-2.5 h-4.5 a2.5,2.5 0 0 1 -2.5,-2.5 v-3 a2.5,2.5 0 0 1 2.5,-2.5 z" />
        </g>
      );
    case "user":
      return (
        <g {...common}>
          <circle cx="0" cy="-3" r="2.5" />
          <path d="M-5,6 a5,5 0 0 1 10,0" />
        </g>
      );
    case "doc":
      return (
        <g {...common}>
          <path d="M-4,-6 h6 l3,3 v9 h-9 z" />
          <path d="M2,-6 v3 h3" />
          <path d="M-2,1 h5 M-2,4 h5" />
        </g>
      );
    case "globe":
      return (
        <g {...common}>
          <circle cx="0" cy="0" r="6" />
          <path d="M-6,0 h12" />
          <path d="M0,-6 a4,6 0 0 0 0,12 a4,6 0 0 0 0,-12" />
        </g>
      );
    case "chart":
      return (
        <g {...common}>
          <path d="M-5,6 v-3" />
          <path d="M-1,6 v-7" />
          <path d="M3,6 v-5" />
          <path d="M7,6 v-9" />
        </g>
      );
    case "check":
      return (
        <g {...common} strokeWidth="2">
          <path d="M-5,0 l3.5,3.5 l6.5,-7" />
        </g>
      );
    default:
      return null;
  }
}

/**
 * Avatar ESTIA — réseau de neurones interactif pour le hero.
 * @param {number} size  Diamètre du disque en pixels.
 */
export default function AvatarSTIANetwork({ size = 400 }) {
  return (
    <div
      style={{
        width: size,
        height: size,
        borderRadius: "50%",
        overflow: "hidden",
        flexShrink: 0,
      }}
    >
      <svg viewBox="35 35 442 442" width={size} height={size} aria-label="Réseau ESTIA">
        <defs>
          {/* Glow néon (3 passes) appliqué au réseau */}
          <filter id="neon" x="-50%" y="-50%" width="200%" height="200%">
            <feGaussianBlur in="SourceGraphic" stdDeviation="4" result="b1" />
            <feGaussianBlur in="SourceGraphic" stdDeviation="10" result="b2" />
            <feGaussianBlur in="SourceGraphic" stdDeviation="20" result="b3" />
            <feMerge>
              <feMergeNode in="b3" />
              <feMergeNode in="b2" />
              <feMergeNode in="b1" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>
          {/* Glow plus serré pour le hub + nœuds fonctionnels */}
          <filter id="neon-hub" x="-50%" y="-50%" width="200%" height="200%">
            <feGaussianBlur in="SourceGraphic" stdDeviation="5" result="b" />
            <feMerge>
              <feMergeNode in="b" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>
          {/* Glow blanc pour le cœur central */}
          <filter id="neon-white" x="-50%" y="-50%" width="200%" height="200%">
            <feGaussianBlur in="SourceGraphic" stdDeviation="3" result="b1" />
            <feGaussianBlur in="SourceGraphic" stdDeviation="7" result="b2" />
            <feMerge>
              <feMergeNode in="b2" />
              <feMergeNode in="b1" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>
          {/* Aura orange autour du hub */}
          <radialGradient id="core-aura" cx="50%" cy="50%" r="50%">
            <stop offset="0%"   stopColor="#E8611A" stopOpacity="0.22" />
            <stop offset="60%"  stopColor="#E8611A" stopOpacity="0.08" />
            <stop offset="100%" stopColor="#E8611A" stopOpacity="0" />
          </radialGradient>
          {/* Brillance du fond beige */}
          <radialGradient id="bg-shine" cx="50%" cy="50%" r="55%">
            <stop offset="0%"   stopColor="#FFFFFF" stopOpacity="0.40" />
            <stop offset="70%"  stopColor="#FFE8DA" stopOpacity="1" />
            <stop offset="100%" stopColor="#FFE8DA" stopOpacity="1" />
          </radialGradient>
          {/* Halo doux orange des nœuds spéciaux */}
          <radialGradient id="special-halo" cx="50%" cy="50%" r="50%">
            <stop offset="0%"   stopColor="#E8611A" stopOpacity="0.45" />
            <stop offset="100%" stopColor="#E8611A" stopOpacity="0" />
          </radialGradient>
        </defs>

        {/* Fond beige avec brillance centrale */}
        <rect width="512" height="512" fill="#FFE8DA" />
        <circle cx="256" cy="256" r="256" fill="url(#bg-shine)" />

        {/* ----- Réseau (lignes) ----- */}
        <g filter="url(#neon)">
          {EDGES_CORE.map(([a, b], i) => {
            const A = NODES_BY_ID[a], B = NODES_BY_ID[b];
            return (
              <line
                key={`ec-${i}`}
                x1={A.x} y1={A.y} x2={B.x} y2={B.y}
                stroke="#E8611A" strokeWidth="1.1" strokeOpacity="0.6"
              />
            );
          })}
          {EDGES_MID.map(([a, b], i) => {
            const A = NODES_BY_ID[a], B = NODES_BY_ID[b];
            return (
              <line
                key={`em-${i}`}
                x1={A.x} y1={A.y} x2={B.x} y2={B.y}
                stroke="#E8611A" strokeWidth="0.75" strokeOpacity="0.42"
              />
            );
          })}
          {EDGES_OUTER.map(([a, b], i) => {
            const A = NODES_BY_ID[a], B = NODES_BY_ID[b];
            return (
              <line
                key={`eo-${i}`}
                x1={A.x} y1={A.y} x2={B.x} y2={B.y}
                stroke="#E8611A" strokeWidth="0.5" strokeOpacity="0.28"
              />
            );
          })}
        </g>

        {/* ----- Réseau (nœuds simples) ----- */}
        <g filter="url(#neon)">
          {INNER.map((n) => (
            <circle key={`in-${n.id}`} cx={n.x} cy={n.y} r={n.r} fill="#E8611A" />
          ))}
          {MID.map((n) => (
            <circle
              key={`mi-${n.id}`}
              cx={n.x} cy={n.y} r={n.r}
              fill="#E8611A"
              opacity={SPECIAL_IDS.has(n.id) ? 0 : 0.75}
            />
          ))}
          {OUTER.map((n) => (
            <circle key={`ou-${n.id}`} cx={n.x} cy={n.y} r={n.r} fill="#E8611A" opacity="0.55" />
          ))}
          {FAR.map((n) => (
            <circle key={`fa-${n.id}`} cx={n.x} cy={n.y} r={n.r} fill="#E8611A" opacity="0.4" />
          ))}
        </g>

        {/* ----- Particules voyageuses hub → inner ring ----- */}
        {INNER.map((n, i) => {
          const dur = 1.5 + i * 0.2;
          return (
            <circle key={`p-${n.id}`} r="2.5" fill="#E8611A">
              <animateMotion
                path={`M${HUB.x},${HUB.y} L${n.x},${n.y}`}
                dur={`${dur}s`}
                begin={`${i * 0.3}s`}
                repeatCount="indefinite"
              />
              <animate
                attributeName="opacity"
                values="0;1;1;0"
                dur={`${dur}s`}
                begin={`${i * 0.3}s`}
                repeatCount="indefinite"
              />
            </circle>
          );
        })}

        {/* ----- Hub central : aura + pulse rings + cœur orange + point blanc ----- */}
        <circle cx={HUB.x} cy={HUB.y} r="88" fill="url(#core-aura)" />
        <circle
          cx={HUB.x} cy={HUB.y} r={HUB.r}
          fill="none" stroke="#E8611A" strokeWidth="2"
        >
          <animate attributeName="r" values="12;35;12" dur="2s" repeatCount="indefinite" />
          <animate attributeName="opacity" values="1;0;1" dur="2s" repeatCount="indefinite" />
        </circle>
        <circle
          cx={HUB.x} cy={HUB.y} r={HUB.r}
          fill="none" stroke="#E8611A" strokeWidth="2"
        >
          <animate attributeName="r" values="12;35;12" dur="2s" begin="1s" repeatCount="indefinite" />
          <animate attributeName="opacity" values="1;0;1" dur="2s" begin="1s" repeatCount="indefinite" />
        </circle>
        <circle cx={HUB.x} cy={HUB.y} r={HUB.r} fill="#E8611A" filter="url(#neon-hub)" />
        <circle cx={HUB.x} cy={HUB.y} r="4" fill="#FFFFFF" filter="url(#neon-white)" />

        {/* ----- Nœuds fonctionnels (au-dessus du rendu normal) ----- */}
        {SPECIAL.map(({ id, label, icone, delay }) => {
          const n = NODES_BY_ID[id];
          return (
            <g key={`sp-${id}`} transform={`translate(${n.x},${n.y})`}>
              <circle r="30" fill="url(#special-halo)" opacity="0.2">
                <animate
                  attributeName="opacity"
                  values="0.15;0.35;0.15"
                  dur="3s"
                  begin={`${delay}s`}
                  repeatCount="indefinite"
                />
              </circle>
              <circle
                r="22"
                fill="#FFFFFF"
                stroke="#E8611A"
                strokeWidth="2"
                filter="url(#neon-hub)"
              />
              <IconeNoeud nom={icone} />
              <text
                y="34"
                textAnchor="middle"
                fontSize="10"
                fontWeight="700"
                fill="#0D1B2A"
              >
                {label}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}
