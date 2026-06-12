import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import logo from "../assets/logo.png";
import AvatarSTIA from "../components/AvatarSTIA";
import AvatarSTIANetwork from "../components/AvatarSTIANetwork";
import AvatarESTIA from "../components/AvatarESTIA";
import AvatarESTIAOrb from "../components/AvatarESTIAOrb";

// ---------------------------------------------------------------------------
//  Bibliothèque d'icônes SVG inline (zéro emoji, zéro lib externe).
// ---------------------------------------------------------------------------
function Icon({ name, className = "h-5 w-5" }) {
  const c = {
    className,
    viewBox: "0 0 24 24",
    fill: "none",
    stroke: "currentColor",
    strokeWidth: 2,
    strokeLinecap: "round",
    strokeLinejoin: "round",
    "aria-hidden": true,
  };
  switch (name) {
    case "search":
      return (<svg {...c}><circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/></svg>);
    case "lightbulb":
      return (<svg {...c}><path d="M9 18h6M10 22h4"/><path d="M12 2a7 7 0 0 0-4 12.7c.6.5 1 1.2 1 2v.3h6v-.3c0-.8.4-1.5 1-2A7 7 0 0 0 12 2Z"/></svg>);
    case "heart":
      return (<svg {...c}><path d="M20.8 5.6a5 5 0 0 0-7.1 0L12 7.3l-1.7-1.7a5 5 0 1 0-7.1 7.1L12 21.5l8.8-8.8a5 5 0 0 0 0-7.1Z"/></svg>);
    case "users":
      return (<svg {...c}><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/></svg>);
    case "trending-up":
      return (<svg {...c}><path d="m3 17 6-6 4 4 8-8"/><path d="M21 7v6h-6"/></svg>);
    case "map-pin":
      return (<svg {...c}><path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/></svg>);
    case "box":
      return (<svg {...c}><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/><path d="M3.3 7 12 12l8.7-5"/><path d="M12 22V12"/></svg>);
    case "book":
      return (<svg {...c}><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2Z"/></svg>);
    case "info":
      return (<svg {...c}><circle cx="12" cy="12" r="10"/><path d="M12 16v-4M12 8h.01"/></svg>);
    case "compass":
      return (<svg {...c}><circle cx="12" cy="12" r="10"/><path d="M16.24 7.76l-2.12 6.36-6.36 2.12 2.12-6.36z"/></svg>);
    case "briefcase":
      return (<svg {...c}><rect x="2" y="7" width="20" height="14" rx="2"/><path d="M16 7V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v2"/><path d="M2 13h20"/></svg>);
    case "dollar":
      return (<svg {...c}><path d="M12 1v22M17 5H9.5a3.5 3.5 0 1 0 0 7h5a3.5 3.5 0 1 1 0 7H6"/></svg>);
    case "graduation":
      return (<svg {...c}><path d="M22 9 12 5 2 9l10 4 10-4Z"/><path d="M6 11v5c0 1 2.7 2.5 6 2.5s6-1.5 6-2.5v-5"/></svg>);
    case "user":
      return (<svg {...c}><circle cx="12" cy="8" r="4"/><path d="M6 21a6 6 0 0 1 12 0"/></svg>);
    case "megaphone":
      return (<svg {...c}><path d="m3 11 18-5v12L3 14v-3z"/><path d="M11.6 16.8a3 3 0 1 1-5.8-1.6"/></svg>);
    case "monitor":
      return (<svg {...c}><rect x="2" y="3" width="20" height="14" rx="2"/><path d="M8 21h8M12 17v4"/></svg>);
    case "calendar":
      return (<svg {...c}><rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/></svg>);
    case "map":
      return (<svg {...c}><path d="M1 6v16l7-3 8 3 7-3V4l-7 3-8-3-7 3z"/><path d="M8 3v16M16 7v16"/></svg>);
    case "rocket":
      return (<svg {...c}><path d="M4.5 16.5c-1.5 1.3-2 5-2 5s3.7-.5 5-2c.7-.8.7-2 0-2.8a2 2 0 0 0-3 0Z"/><path d="M12 15l-3-3a16 16 0 0 1 7-9c2 0 4 0 5 1s1 3 1 5a16 16 0 0 1-9 7Z"/></svg>);
    case "building":
      return (<svg {...c}><rect x="4" y="3" width="16" height="18" rx="1"/><path d="M9 7h2M13 7h2M9 11h2M13 11h2M9 15h2M13 15h2"/><path d="M9 21v-3h6v3"/></svg>);
    case "brain":
      return (<svg {...c}><path d="M9.5 2A2.5 2.5 0 0 1 12 4.5v15a2.5 2.5 0 0 1-4.96.44 2.5 2.5 0 0 1-2.96-3.08 3 3 0 0 1-.34-5.58 2.5 2.5 0 0 1 1.32-4.24 2.5 2.5 0 0 1 1.98-3A2.5 2.5 0 0 1 9.5 2Z"/><path d="M14.5 2A2.5 2.5 0 0 0 12 4.5v15a2.5 2.5 0 0 0 4.96.44 2.5 2.5 0 0 0 2.96-3.08 3 3 0 0 0 .34-5.58 2.5 2.5 0 0 0-1.32-4.24 2.5 2.5 0 0 0-1.98-3A2.5 2.5 0 0 0 14.5 2Z"/></svg>);
    case "chart":
      return (<svg {...c}><path d="M3 3v18h18"/><path d="m19 9-5 5-4-4-3 3"/></svg>);
    case "target":
      return (<svg {...c}><circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/></svg>);
    case "shield":
      return (<svg {...c}><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>);
    case "lock":
      return (<svg {...c}><rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>);
    case "check":
      return (<svg {...c}><path d="m5 12 5 5L20 7"/></svg>);
    case "clock":
      return (<svg {...c}><circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/></svg>);
    case "handshake":
      return (<svg {...c}><path d="m7 11 4-4 4 4 5-5"/><path d="M4 14h6l3 3 3-3h4"/><path d="M4 18h16"/></svg>);
    case "star":
      return (<svg {...c}><polygon points="12 2 15 9 22 9 17 14 19 21 12 17 5 21 7 14 2 9 9 9"/></svg>);
    case "quote":
      return (<svg {...c} fill="currentColor" stroke="none"><path d="M3 17h6V11H5c0-2 1-3 3-3V5C5 5 3 7.5 3 11v6zm12 0h6V11h-4c0-2 1-3 3-3V5c-3 0-5 2.5-5 6v6z"/></svg>);
    case "play-circle":
      return (<svg {...c}><circle cx="12" cy="12" r="10"/><polygon points="10 8 16 12 10 16 10 8" fill="currentColor" stroke="none"/></svg>);
    case "arrow-right":
      return (<svg {...c}><path d="M5 12h14M13 5l7 7-7 7"/></svg>);
    case "message-circle":
      return (<svg {...c}><path d="M21 11.5a8.38 8.38 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.38 8.38 0 0 1-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.38 8.38 0 0 1 3.8-.9h.5a8.48 8.48 0 0 1 8 8v.5z"/></svg>);
    case "send":
      return (<svg {...c}><path d="m22 2-7 20-4-9-9-4Z"/><path d="M22 2 11 13"/></svg>);
    case "mail":
      return (<svg {...c}><rect x="2" y="4" width="20" height="16" rx="2"/><path d="m22 6-10 7L2 6"/></svg>);
    case "linkedin":
      return (<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className={className} aria-hidden><path d="M16 8a6 6 0 0 1 6 6v7h-4v-7a2 2 0 0 0-4 0v7h-4v-13h4v2"/><rect x="2" y="9" width="4" height="12"/><circle cx="4" cy="4" r="2"/></svg>);
    case "facebook":
      return (<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className={className} aria-hidden><path d="M18 2h-3a5 5 0 0 0-5 5v3H7v4h3v8h4v-8h3l1-4h-4V7a1 1 0 0 1 1-1h3z"/></svg>);
    case "instagram":
      return (<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className={className} aria-hidden><rect x="2" y="2" width="20" height="20" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r=".5" fill="currentColor"/></svg>);
    case "youtube":
      return (<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className={className} aria-hidden><path d="M22.54 6.42a2.78 2.78 0 0 0-1.95-1.96C18.88 4 12 4 12 4s-6.88 0-8.59.46a2.78 2.78 0 0 0-1.95 1.96A29 29 0 0 0 1 12a29 29 0 0 0 .46 5.58A2.78 2.78 0 0 0 3.41 19.6C5.12 20 12 20 12 20s6.88 0 8.59-.46a2.78 2.78 0 0 0 1.95-1.95A29 29 0 0 0 23 12a29 29 0 0 0-.46-5.58z"/><polygon points="9.75 15.02 15.5 12 9.75 8.98 9.75 15.02"/></svg>);
    default:
      return null;
  }
}

// ---------------------------------------------------------------------------
//  Données des sections
// ---------------------------------------------------------------------------

const NAV_LINKS = [
  { icon: "compass",    label: "Explorer",           href: "#explorer" },
  { icon: "briefcase",  label: "Programmes",         href: "#programmes" },
  { icon: "users",      label: "Accompagnement",     href: "#accompagnement" },
  { icon: "rocket",     label: "Comment ça marche",  href: "#comment" },
  { icon: "dollar",     label: "Services",           href: "#services" },
];

const EXPLORER_CARDS = [
  { icon: "brain",      title: "Mon Profil",   desc: "ESTIA analyse votre situation",        bg: "bg-orange-50", color: "text-[#E8611A]", ctaLabel: "Démarrer →" },
  { icon: "briefcase",  title: "Programmes",   desc: "Trouvez votre programme idéal",        bg: "bg-orange-50", color: "text-[#E8611A]", ctaLabel: "Explorer →" },
  { icon: "dollar",     title: "Financements", desc: "Accédez aux aides disponibles",        bg: "bg-orange-50", color: "text-[#E8611A]", ctaLabel: "Découvrir →" },
  { icon: "graduation", title: "Formations",   desc: "Développez vos compétences",           bg: "bg-orange-50", color: "text-[#E8611A]", ctaLabel: "Voir →" },
  { icon: "users",      title: "Communauté",   desc: "Rejoignez l'écosystème",               bg: "bg-orange-50", color: "text-[#E8611A]", ctaLabel: "Rejoindre →" },
  { icon: "rocket",     title: "Candidater",   desc: "Postulez en quelques minutes",         bg: "bg-orange-50", color: "text-[#E8611A]", ctaLabel: "Candidater →" },
];

const HELP_CARDS = [
  {
    icon: "rocket", iconBg: "bg-orange-50", iconColor: "text-[#E8611A]", ctaColor: "text-[#E8611A]",
    title: "Je veux lancer mon projet",
    desc: "Décrivez votre idée, ESTIA vous oriente vers les ressources adaptées.",
    cta: "Démarrer avec ESTIA",
    img: "https://images.unsplash.com/photo-1559136555-9303baea8ebd?w=600&h=300&fit=crop&crop=center",
  },
  {
    icon: "briefcase", iconBg: "bg-teal-50", iconColor: "text-teal-600", ctaColor: "text-teal-600",
    title: "Je cherche un programme",
    desc: "ESTIA identifie le programme adapté à votre profil et votre territoire.",
    cta: "Explorer les programmes",
    img: "https://images.unsplash.com/photo-1600880292203-757bb62b4baf?w=600&h=300&fit=crop&crop=center",
  },
  {
    icon: "graduation", iconBg: "bg-blue-50", iconColor: "text-blue-600", ctaColor: "text-blue-600",
    title: "Je veux me former",
    desc: "Formations certifiantes pour développer vos compétences entrepreneuriales.",
    cta: "Voir les formations",
    img: "https://images.unsplash.com/photo-1531482615713-2afd69097998?w=600&h=300&fit=crop&crop=center",
  },
  {
    icon: "building", iconBg: "bg-gray-50", iconColor: "text-gray-600", ctaColor: "text-gray-700",
    title: "Je suis une institution",
    desc: "Déployez des programmes entrepreneuriaux adaptés à votre territoire.",
    cta: "Développer mon territoire",
    img: "https://images.unsplash.com/photo-1486325212027-8081e485255e?w=600&h=300&fit=crop&crop=center",
  },
];

const ACCOMPAGNEMENT = [
  { icon: "brain",  title: "Analyse de profil intelligente", desc: "ESTIA évalue votre situation et vos besoins" },
  { icon: "chart",  title: "Suivi de votre parcours",        desc: "Tableau de bord personnalisé en temps réel" },
  { icon: "target", title: "Recommandations ciblées",        desc: "Programmes et financements adaptés à votre profil" },
];

const CHAT_PREVIEW_1 = [
  { role: "user", text: "J'ai une idée de projet dans l'artisanat, par où commencer ?" },
  { role: "bot",  text: "Excellent choix ! Le programme CraftPreneur est fait pour vous — il accompagne les artisans marocains vers le numérique. 🎨" },
  { role: "user", text: "Comment je peux candidater ?" },
];

const CHAT_PREVIEW_2 = [
  { role: "user", text: "Ana mzyana f textile, wash kayn chi programme?" },
  { role: "bot",  text: "Wah ! Lalla Home hiya l'idéale liik — kat3awnek t-développi linak u t-commercialisi mntajatk. 🧵" },
  { role: "user", text: "Kifach nbda?" },
];

const PRIVACY = [
  { icon: "shield", text: "Vos données restent strictement confidentielles" },
  { icon: "lock",   text: "Aucun partage avec des tiers" },
  { icon: "check",  text: "Conformité totale au RGPD" },
];

const FOOTER_COLS = [
  { title: "Explorer",  links: ["Programmes", "Formations", "Experts", "Territoires", "Plateformes"] },
  { title: "Solutions", links: ["ESTIA", "Chatbot IA", "Orientation", "Candidature", "Dashboard"] },
  { title: "À propos",  links: ["L'équipe", "Partenaires", "Notre mission", "Presse", "Contact"] },
];

const SOCIALS = ["linkedin", "facebook", "instagram", "youtube"];

const HERO_AVATARS = [
  "https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=60&h=60&fit=crop&crop=face",
  "https://images.unsplash.com/photo-1506277886164-e25aa3f4ef7f?w=60&h=60&fit=crop&crop=face",
  "https://images.unsplash.com/photo-1531746020798-e6953c6e8e04?w=60&h=60&fit=crop&crop=face",
  "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=60&h=60&fit=crop&crop=face",
  "https://images.unsplash.com/photo-1494790108377-be9c29b29330?w=60&h=60&fit=crop&crop=face",
];

// ---------------------------------------------------------------------------
//  Chat preview réutilisable (section 7)
// ---------------------------------------------------------------------------

function ChatPreview({ messages }) {
  return (
    <div className="w-full overflow-hidden rounded-2xl border border-gray-100 bg-white shadow-xl">
      <div className="flex h-14 items-center gap-3 border-b border-gray-100 px-5">
        <AvatarESTIA size={28} />
        <div>
          <p className="text-sm font-semibold text-gray-900">ESTIA · Station IA</p>
          <p className="mt-0.5 flex items-center gap-1.5 text-xs text-gray-400">
            <span className="h-2 w-2 animate-pulse rounded-full bg-emerald-400" />
            En ligne
          </p>
        </div>
      </div>
      <div className="space-y-4 px-5 py-5">
        {messages.map((m, i) =>
          m.role === "user" ? (
            <div key={i} className="flex justify-end">
              <div className="max-w-[80%] rounded-2xl rounded-tr-sm bg-[#E8611A] px-4 py-3 text-sm text-white">{m.text}</div>
            </div>
          ) : (
            <div key={i} className="flex items-end gap-2.5">
              <AvatarESTIA size={24} />
              <div className="max-w-[85%] rounded-2xl rounded-tl-sm border border-gray-100 bg-white px-4 py-3 text-sm text-gray-800">{m.text}</div>
            </div>
          )
        )}
      </div>
      <div className="border-t border-gray-100 bg-gray-50 px-4 py-3">
        <div className="w-full rounded-xl border border-gray-200 bg-white px-4 py-2.5 text-sm text-gray-400">
          Décrivez votre projet à ESTIA…
        </div>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
//  Illustrations SVG raffinées pour la timeline (section 6)
// ---------------------------------------------------------------------------

function TimelineIllu({ name }) {
  const stroke = {
    fill: "none",
    stroke: "#FFFFFF",
    strokeWidth: 1.6,
    strokeLinecap: "round",
    strokeLinejoin: "round",
  };
  const accent = {
    fill: "none",
    stroke: "#FFE0CC",
    strokeWidth: 1.2,
    strokeLinecap: "round",
    strokeLinejoin: "round",
  };
  switch (name) {
    case "parler":
      return (
        <svg width="30" height="30" viewBox="0 0 32 32" aria-hidden="true">
          <path
            {...stroke}
            d="M7 9.5h14a3 3 0 0 1 3 3v6a3 3 0 0 1-3 3h-7l-4.5 3.5v-3.5H7a3 3 0 0 1-3-3v-6a3 3 0 0 1 3-3Z"
          />
          <circle cx="11" cy="15.5" r="1.1" fill="#FFFFFF" />
          <circle cx="15" cy="15.5" r="1.1" fill="#FFFFFF" />
          <circle cx="19" cy="15.5" r="1.1" fill="#FFFFFF" />
          <path {...accent} d="M25.5 8.5c1.2 1.2 1.2 3.2 0 4.4" />
          <path {...accent} d="M27.5 6.5c2.3 2.3 2.3 6.1 0 8.4" />
        </svg>
      );
    case "analyser":
      return (
        <svg width="30" height="30" viewBox="0 0 32 32" aria-hidden="true">
          <path
            {...stroke}
            d="M12 5.5a3 3 0 0 1 4 2.8v15.4a3 3 0 0 1-5.95.53 3 3 0 0 1-3.55-3.7 3.6 3.6 0 0 1-.4-6.7 3 3 0 0 1 1.58-5.08 3 3 0 0 1 2.37-3.58A3 3 0 0 1 12 5.5Z"
          />
          <path
            {...stroke}
            d="M20 5.5a3 3 0 0 0-4 2.8v15.4a3 3 0 0 0 5.95.53 3 3 0 0 0 3.55-3.7 3.6 3.6 0 0 0 .4-6.7 3 3 0 0 0-1.58-5.08 3 3 0 0 0-2.37-3.58A3 3 0 0 0 20 5.5Z"
          />
          <circle cx="11.5" cy="13" r="1.1" fill="#FFE0CC" />
          <circle cx="20.5" cy="13" r="1.1" fill="#FFE0CC" />
          <circle cx="11.5" cy="20" r="1.1" fill="#FFE0CC" />
          <circle cx="20.5" cy="20" r="1.1" fill="#FFE0CC" />
        </svg>
      );
    case "orienter":
      return (
        <svg width="30" height="30" viewBox="0 0 32 32" aria-hidden="true">
          <circle {...stroke} cx="16" cy="16" r="10.5" />
          <circle {...accent} cx="16" cy="16" r="7" />
          <path
            d="M16 8.5 L18 16 L16 23.5 L14 16 Z"
            fill="#FFFFFF"
            stroke="#FFFFFF"
            strokeWidth="0.8"
            strokeLinejoin="round"
          />
          <path
            d="M16 8.5 L18 16 L16 16 Z"
            fill="#0D1B2A"
            opacity="0.35"
          />
          <circle cx="16" cy="16" r="1.4" fill="#FFFFFF" />
          <path {...accent} d="M16 3.5v1.5M16 27v1.5M3.5 16h1.5M27 16h1.5" />
        </svg>
      );
    case "candidater":
      return (
        <svg width="30" height="30" viewBox="0 0 32 32" aria-hidden="true">
          <path
            {...stroke}
            d="M21 5.5c3.5 0 5.5 2 5.5 5.5 0 5-3.5 9.5-7 11.5l-4-4c2-3.5 6.5-7 11.5-7"
            transform="translate(-2 -2) rotate(0 16 16)"
          />
          <path
            {...stroke}
            d="M19 7c4 0 6 2 6 6 0 5-4 10-8 12l-4-4c2-4 7-8 12-8"
          />
          <circle cx="22" cy="11" r="1.6" fill="#FFE0CC" stroke="#FFFFFF" strokeWidth="1" />
          <path
            {...stroke}
            d="M11 17c-2 .5-3.5 2-4.5 4.5C9 21 10.5 19.5 11 17Z"
            fill="#FFE0CC"
          />
          <path {...accent} d="M6.5 25.5l2-2M9 27l2-2M5 22l1.5-1.5" />
        </svg>
      );
    default:
      return null;
  }
}

// ---------------------------------------------------------------------------
//  Carousel programmes (section 8)
// ---------------------------------------------------------------------------

const PROGRAMMES_CARDS = [
  { label: "Fikra",            desc: "De l'idée au projet concret",         img: "https://images.unsplash.com/photo-1521737711867-e3b97375f902?w=600&h=400&fit=crop&crop=center" },
  { label: "Lalla Home",       desc: "L'artisanat marocain valorisé",        img: "https://images.unsplash.com/photo-1607748862156-7c548e7e98f4?w=600&h=400&fit=crop&crop=center" },
  { label: "Digipreneur",      desc: "Le digital au service de tous",        img: "https://images.unsplash.com/photo-1515378960530-7c0da6231fb1?w=600&h=400&fit=crop&crop=center" },
  { label: "CFYE",             desc: "Financement pour les jeunes",          img: "https://images.unsplash.com/photo-1529390079861-591de354faf5?w=600&h=400&fit=crop&crop=center" },
  { label: "CraftPreneur",     desc: "L'artisanat à l'ère du numérique",     img: "https://images.unsplash.com/photo-1452860606245-08befc0ff44b?w=600&h=400&fit=crop&crop=center" },
  { label: "BoostJob",         desc: "Trouver un emploi plus vite",          img: "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=600&h=400&fit=crop&crop=center" },
  { label: "Robotika",         desc: "La tech au service des jeunes",        img: "https://images.unsplash.com/photo-1485827404703-89b55fcc595e?w=600&h=400&fit=crop&crop=center" },
  { label: "Tamwil",           desc: "Accédez aux financements adaptés",     img: "https://images.unsplash.com/photo-1554224155-6726b3ff858f?w=600&h=400&fit=crop&crop=center" },
  { label: "Wajed",            desc: "Insertion professionnelle facilitée",  img: "https://images.unsplash.com/photo-1573496359142-b8d87734a5a2?w=600&h=400&fit=crop&crop=center" },
  { label: "INDH",             desc: "Développement humain intégral",        img: "https://images.unsplash.com/photo-1488521787991-ed7bbaae773c?w=600&h=400&fit=crop&crop=center" },
  { label: "Fundpreneur INDH", desc: "Entrepreneuriat social et local",      img: "https://images.unsplash.com/photo-1559136555-9303baea8ebd?w=600&h=400&fit=crop&crop=center" },
];

function ProgrammesCarousel() {
  const [current, setCurrent] = useState(0);
  const total = PROGRAMMES_CARDS.length;

  useEffect(() => {
    const timer = setInterval(() => {
      setCurrent((prev) => (prev + 1) % total);
    }, 3000);
    return () => clearInterval(timer);
  }, [total]);

  const visible = [0, 1, 2].map((offset) => PROGRAMMES_CARDS[(current + offset) % total]);

  return (
    <div className="relative">
      <div className="grid grid-cols-1 gap-6 md:grid-cols-3">
        {visible.map((card, i) => (
          <div key={`${card.label}-${i}`} className="group relative overflow-hidden rounded-2xl">
            <img
              src={card.img}
              alt={card.label}
              className="h-72 w-full object-cover object-center transition-transform duration-500 group-hover:scale-105"
            />
            <div className="absolute inset-0 bg-gradient-to-t from-[#0D1B2A]/80 to-transparent" />
            <div className="absolute bottom-0 p-6">
              <span className="rounded-full bg-[#E8611A] px-3 py-1 text-xs font-bold text-white">{card.label}</span>
              <p className="mt-2 text-lg font-bold text-white">{card.desc}</p>
            </div>
          </div>
        ))}
      </div>
      <div className="mt-6 flex justify-center gap-2">
        {PROGRAMMES_CARDS.map((_, i) => (
          <button
            key={i}
            type="button"
            onClick={() => setCurrent(i)}
            className={`h-2 rounded-full transition-all ${i === current ? "w-6 bg-[#E8611A]" : "w-2 bg-gray-300"}`}
          />
        ))}
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
//  Section 9 — Compteurs animés + témoignages (fond sombre).
// ---------------------------------------------------------------------------
const COUNTERS = [
  { value: 500, prefix: "+", suffix: "", label: "Entrepreneurs" },
  { value: 12, prefix: "", suffix: "", label: "Villes" },
  { value: 3, prefix: "", suffix: "", label: "Langues" },
  { value: 48, prefix: "", suffix: "h", label: "Réponse" },
];

const TEMOIGNAGES = [
  {
    name: "Fatima Z.",
    ville: "Rabat",
    programme: "Lalla Home",
    pole: "B2G",
    citation:
      "Grâce à Lalla Home, j'ai lancé mon atelier et gagné en autonomie économique.",
  },
  {
    name: "Youssef A.",
    ville: "Fès",
    programme: "CraftPreneur",
    pole: "Twiza",
    citation:
      "CraftPreneur a donné une vraie visibilité à mes produits artisanaux.",
  },
  {
    name: "Salma B.",
    ville: "Casablanca",
    programme: "Digipreneur",
    pole: "B2B/B2C",
    citation:
      "Avec Digipreneur, ma boutique en ligne a doublé ses ventes en quelques mois.",
  },
];

/** Avatar généré (initiales) via ui-avatars, thème orange Station A. */
function avatarUrl(name) {
  return `https://ui-avatars.com/api/?name=${name.replace(/\s+/g, "+")}&background=E8611A&color=fff&bold=true`;
}

/** Compteur qui s'incrémente de 0 à `value` quand `start` passe à true. */
function Counter({ value, prefix = "", suffix = "", label, start }) {
  const [n, setN] = useState(0);

  useEffect(() => {
    if (!start) return undefined;
    let raf;
    const duration = 1500;
    const t0 = performance.now();
    const tick = (now) => {
      const p = Math.min(1, (now - t0) / duration);
      const eased = 1 - Math.pow(1 - p, 3); // easeOutCubic
      setN(Math.round(eased * value));
      if (p < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [start, value]);

  return (
    <div className="text-center">
      <p className="text-4xl font-extrabold tabular-nums text-[#E8611A] sm:text-5xl">
        {prefix}
        {n}
        {suffix}
      </p>
      <p className="mt-2 text-sm font-medium text-white/60">{label}</p>
    </div>
  );
}

function StatsTemoignages() {
  const ref = useRef(null);
  const [started, setStarted] = useState(false);

  // Déclenche l'animation des compteurs au premier scroll dans la vue.
  useEffect(() => {
    const el = ref.current;
    if (!el) return undefined;
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) {
          setStarted(true);
          observer.disconnect();
        }
      },
      { threshold: 0.3 }
    );
    observer.observe(el);
    return () => observer.disconnect();
  }, []);

  return (
    <section id="dashboard" className="bg-[#0D1B2A] px-6 py-20">
      {/* Compteurs animés */}
      <div ref={ref} className="mx-auto max-w-5xl text-center">
        <span className="mb-6 inline-flex items-center gap-2 rounded-full bg-[#E8611A] px-4 py-1.5 text-xs font-bold tracking-wide text-white">
          <span className="h-2 w-2 animate-pulse rounded-full bg-white" />
          STATION A EN CHIFFRES
        </span>
        <h2 className="text-2xl font-bold text-white">
          L'impact d'ESTIA en <span className="text-[#E8611A]">chiffres</span>
        </h2>

        <div className="mt-12 grid grid-cols-2 gap-8 sm:grid-cols-4">
          {COUNTERS.map((c) => (
            <Counter key={c.label} {...c} start={started} />
          ))}
        </div>
      </div>

      {/* Témoignages */}
      <div className="mx-auto mt-20 max-w-6xl">
        <h3 className="text-center text-xl font-bold text-white">
          Ils ont été accompagnés par{" "}
          <span className="text-[#E8611A]">Station A</span>
        </h3>

        <div className="mt-10 grid grid-cols-1 gap-6 md:grid-cols-3">
          {TEMOIGNAGES.map((t) => (
            <article
              key={t.name}
              className="rounded-2xl border border-white/[0.08] bg-white/[0.03] p-6 transition-colors hover:border-[#E8611A]/40"
            >
              <div className="flex items-center gap-3">
                <img
                  src={avatarUrl(t.name)}
                  alt={t.name}
                  loading="lazy"
                  className="h-12 w-12 rounded-full"
                />
                <div>
                  <p className="font-semibold text-white">{t.name}</p>
                  <p className="flex items-center gap-1 text-xs text-white/50">
                    <Icon name="map-pin" className="h-3.5 w-3.5 text-[#E8611A]" />
                    {t.ville}
                  </p>
                </div>
              </div>

              <p className="mt-4 text-sm leading-relaxed text-white/70">
                « {t.citation} »
              </p>

              <div className="mt-5 flex flex-wrap items-center gap-2">
                <span className="rounded-full bg-[#E8611A] px-3 py-1 text-[11px] font-bold text-white">
                  {t.programme}
                </span>
                <span className="rounded-full border border-white/15 px-3 py-1 text-[11px] font-medium text-white/60">
                  Pôle {t.pole}
                </span>
              </div>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}

// ---------------------------------------------------------------------------
//  Page d'accueil ESTIA — style Station A + touche IA créative.
// ---------------------------------------------------------------------------
function LandingPage() {
  const navigate = useNavigate();
  const goChat = () => navigate("/chat");

  return (
    <div className="flex min-h-screen flex-col bg-white font-inter text-gray-800">
      {/* =========================================================
         1 — NAVBAR
         ========================================================= */}
      <nav className="sticky top-0 z-50 border-b border-gray-100 bg-white">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-6">
          <Link to="/" className="shrink-0">
            <img src={logo} alt="Station A" className="h-10 w-auto" />
          </Link>

          <div className="hidden items-center gap-8 lg:flex">
            {NAV_LINKS.map((l) => (
              <a
                key={l.label}
                href={l.href}
                onClick={(e) => {
                  e.preventDefault();
                  document.querySelector(l.href)?.scrollIntoView({ behavior: "smooth" });
                }}
                className="flex items-center gap-1.5 text-sm font-medium text-gray-700 transition-colors hover:text-[#E8611A]"
              >
                <Icon name={l.icon} className="h-4 w-4 text-[#E8611A]" />
                {l.label}
              </a>
            ))}
          </div>

          <div className="flex items-center gap-4">
            <Link
              to="/dashboard"
              className="hidden lg:flex items-center text-sm text-gray-400 hover:text-gray-600 transition-colors"
            >
              Espace Manager
            </Link>
            <button
              type="button"
              onClick={goChat}
              className="rounded-full bg-[#E8611A] px-5 py-2 text-sm font-semibold text-white transition-colors hover:bg-[#D4530F]"
            >
              Démarrer
            </button>
          </div>
        </div>
      </nav>

      {/* =========================================================
         3 — HERO
         ========================================================= */}
      <section id="accueil" className="bg-[#FFF4ED] px-6 py-16">
        <div className="mx-auto grid max-w-7xl items-center gap-12 lg:grid-cols-2">
          {/* GAUCHE */}
          <div className="max-w-[560px]">
            <span className="inline-flex items-center gap-2 rounded-full border-2 border-black bg-[#FFEEDD] px-4 py-1.5">
              <span className="h-2.5 w-2.5 animate-pulse rounded-full bg-black" />
              <span className="text-sm font-bold text-black">
                ESTIA · Votre compagne entrepreneuriale
              </span>
            </span>

            <h1 className="mt-6 max-w-[520px] font-syne text-2xl font-bold leading-snug lg:text-3xl">
              <span className="text-[#0D1B2A]">Trouvez votre chemin<br/>vers l'entrepreneuriat<br/></span>
              <span className="text-[#E8611A]">au Maroc 🇲🇦</span>
            </h1>

            <p className="mt-4 max-w-[460px] text-base leading-relaxed text-gray-500">
              Partagez votre projet avec ESTIA — elle vous écoute, comprend votre situation et vous guide vers les opportunités faites pour vous.
            </p>

            <p dir="rtl" className="mt-4 text-right text-sm italic text-gray-400">
              مساعدك الذكي لريادة الأعمال — بالفرنسية والعربية والدارجة
            </p>

            <div className="mt-8 flex flex-wrap items-center gap-4">
              <button
                type="button"
                onClick={goChat}
                className="rounded-full bg-[#E8611A] px-6 py-3 font-semibold text-white shadow-lg shadow-orange-100 transition-colors hover:bg-[#D4530F]"
              >
                Commencer avec ESTIA →
              </button>
              <button
                type="button"
                onClick={goChat}
                className="flex items-center gap-2 rounded-full border-2 border-gray-200 px-6 py-3 font-medium text-gray-700 transition-colors hover:border-gray-400"
              >
                <Icon name="play-circle" className="h-4 w-4" />
                Découvrir ESTIA
              </button>
            </div>

            <div className="mt-8 flex items-center gap-3">
              <div className="flex -space-x-3">
                {HERO_AVATARS.map((src, i) => (
                  <img
                    key={i}
                    src={src}
                    alt=""
                    className="h-9 w-9 rounded-full border-2 border-white object-cover"
                  />
                ))}
              </div>
          
            </div>
          </div>

          {/* DROITE — cercle beige + AvatarSTIANetwork + 3 bulles */}
          <div className="relative flex items-center justify-center py-8">
            <div className="relative flex h-[380px] w-[380px] items-center justify-center rounded-full bg-[#FFE8DA] shadow-[0_0_80px_rgba(232,97,26,0.12)] lg:h-[420px] lg:w-[420px]">
              <AvatarSTIANetwork size={360} />

              {/* Bulle 1 — Programme recommandé */}
              <div className="absolute right-[-24px] top-2 z-10 flex items-center gap-2.5 whitespace-nowrap rounded-2xl border border-gray-100 bg-white px-4 py-2.5 shadow-xl">
                <span className="flex h-7 w-7 items-center justify-center rounded-full bg-[#E8611A]">
                  <Icon name="check" className="h-3.5 w-3.5 text-white" />
                </span>
                <span className="text-sm font-semibold text-gray-800">Programme recommandé</span>
              </div>

              {/* Bulle 2 — Profil analysé */}
              <div className="absolute left-[-24px] top-[45%] z-10 flex -translate-y-1/2 items-center gap-2.5 whitespace-nowrap rounded-2xl border border-gray-100 bg-white px-4 py-2.5 shadow-xl">
                <span className="flex h-7 w-7 items-center justify-center rounded-full bg-[#0D1B2A]">
                  <Icon name="user" className="h-3.5 w-3.5 text-white" />
                </span>
                <span className="text-sm font-semibold text-gray-800">Profil analysé</span>
              </div>

              {/* Bulle 3 — Candidature envoyée */}
              <div className="absolute bottom-2 right-[-16px] z-10 flex items-center gap-2.5 whitespace-nowrap rounded-2xl bg-[#E8611A] px-4 py-2.5 shadow-xl">
                <Icon name="check" className="h-4 w-4 text-white" />
                <span className="text-sm font-semibold text-white">Candidature envoyée</span>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* =========================================================
         4 — CARDS EXPLORER
         ========================================================= */}
      <section id="explorer" className="border-t border-gray-100 bg-white px-6 py-10">
        <div className="mx-auto grid max-w-7xl grid-cols-2 gap-4 md:grid-cols-3 lg:grid-cols-6">
          {EXPLORER_CARDS.map((card) => (
            <button
              key={card.title}
              type="button"
              onClick={goChat}
              className="cursor-pointer rounded-2xl border border-gray-100 p-5 text-left transition-all duration-200 hover:-translate-y-0.5 hover:border-orange-100 hover:shadow-lg"
            >
              <div className={`mb-3 flex h-11 w-11 items-center justify-center rounded-xl ${card.bg}`}>
                <Icon name={card.icon} className={`h-5 w-5 ${card.color}`} />
              </div>
              <p className="mt-1 font-syne text-sm font-bold text-gray-900">{card.title}</p>
              <p className="mt-1 text-xs leading-relaxed text-gray-500">{card.desc}</p>
              <p className={`mt-3 text-xs font-semibold ${card.color}`}>{card.ctaLabel}</p>
            </button>
          ))}
        </div>
      </section>

      {/* =========================================================
         5 — COMMENT ESTIA PEUT VOUS ACCOMPAGNER
         ========================================================= */}
      <section id="services" className="mx-auto max-w-7xl bg-white px-6 py-16">
        <div className="flex items-center gap-3">
          <span className="h-px w-8 bg-[#E8611A]" />
          <span className="text-xs font-semibold tracking-[0.2em] text-[#E8611A] uppercase">Accompagnement</span>
        </div>
        <div className="mt-4 flex items-center gap-4">
          <AvatarESTIAOrb size={72} />
          <h2 className="text-2xl font-bold text-[#0D1B2A]">
            Ce qu'<span className="text-[#E8611A]">ESTIA</span> fait pour vous
          </h2>
        </div>

        <div className="mt-10 grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-4">
          {HELP_CARDS.map((card) => (
            <button
              key={card.title}
              type="button"
              onClick={goChat}
              className="group cursor-pointer overflow-hidden rounded-2xl border border-gray-100 text-left transition-all duration-300 hover:-translate-y-1 hover:shadow-xl"
            >
              <div className="p-6">
                <div className={`mb-1 flex h-13 w-13 items-center justify-center rounded-xl ${card.iconBg}`} style={{ width: "3.25rem", height: "3.25rem" }}>
                  <Icon name={card.icon} className={`h-6 w-6 ${card.iconColor}`} />
                </div>
                <p className="mt-4 font-syne text-lg font-bold text-gray-900">{card.title}</p>
                <p className="mt-2 text-sm leading-relaxed text-gray-500">{card.desc}</p>
                <p className={`mt-4 flex items-center gap-1 text-sm font-semibold ${card.ctaColor}`}>
                  {card.cta}
                  <Icon name="arrow-right" className="h-4 w-4" />
                </p>
              </div>
              <div className="relative h-44 overflow-hidden">
                <img
                  src={card.img}
                  alt=""
                  className="absolute inset-0 h-full w-full object-cover object-center scale-100 transition-transform duration-500 group-hover:scale-105"
                />
              </div>
            </button>
          ))}
        </div>
      </section>

      {/* =========================================================
         6 — TIMELINE + STATS
         ========================================================= */}
      <section id="comment" className="relative overflow-hidden bg-[#0D1B2A] px-6 py-24">

        {/* Fond chabaka SVG */}
        <svg className="absolute inset-0 h-full w-full" viewBox="0 0 1200 600" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
          <defs>
            <style>{`
              @keyframes pn1{0%,100%{opacity:0.15}50%{opacity:0.6}}
              @keyframes pn2{0%,100%{opacity:0.4}50%{opacity:0.1}}
              @keyframes pn3{0%,100%{opacity:0.08}60%{opacity:0.5}}
              .pn1{animation:pn1 2.5s ease-in-out infinite}
              .pn2{animation:pn2 3.2s ease-in-out infinite 0.8s}
              .pn3{animation:pn3 2s ease-in-out infinite 1.4s}
              .pn4{animation:pn1 3.8s ease-in-out infinite 0.4s}
              .pn5{animation:pn2 2.6s ease-in-out infinite 1.8s}
            `}</style>
          </defs>

          {/* Chabaka — lignes réparties sur toute la surface */}
          <line x1="0"    y1="0"   x2="300"  y2="200" stroke="#E8611A" strokeWidth="0.6" strokeOpacity="0.2"/>
          <line x1="300"  y1="200" x2="600"  y2="50"  stroke="#FF8C42" strokeWidth="0.6" strokeOpacity="0.18"/>
          <line x1="600"  y1="50"  x2="900"  y2="220" stroke="#E8611A" strokeWidth="0.6" strokeOpacity="0.2"/>
          <line x1="900"  y1="220" x2="1200" y2="80"  stroke="#ffb380" strokeWidth="0.6" strokeOpacity="0.18"/>
          <line x1="0"    y1="200" x2="300"  y2="200" stroke="#E8611A" strokeWidth="0.5" strokeOpacity="0.14"/>
          <line x1="300"  y1="200" x2="500"  y2="420" stroke="#FF8C42" strokeWidth="0.5" strokeOpacity="0.16"/>
          <line x1="500"  y1="420" x2="750"  y2="300" stroke="#E8611A" strokeWidth="0.5" strokeOpacity="0.14"/>
          <line x1="750"  y1="300" x2="1000" y2="480" stroke="#ffb380" strokeWidth="0.5" strokeOpacity="0.13"/>
          <line x1="1000" y1="480" x2="1200" y2="350" stroke="#E8611A" strokeWidth="0.5" strokeOpacity="0.14"/>
          <line x1="0"    y1="420" x2="200"  y2="550" stroke="#FF8C42" strokeWidth="0.4" strokeOpacity="0.12"/>
          <line x1="200"  y1="550" x2="500"  y2="420" stroke="#E8611A" strokeWidth="0.4" strokeOpacity="0.12"/>
          <line x1="500"  y1="420" x2="800"  y2="580" stroke="#ffb380" strokeWidth="0.4" strokeOpacity="0.11"/>
          <line x1="800"  y1="580" x2="1100" y2="460" stroke="#E8611A" strokeWidth="0.4" strokeOpacity="0.12"/>
          <line x1="1100" y1="460" x2="1200" y2="600" stroke="#FF8C42" strokeWidth="0.4" strokeOpacity="0.11"/>
          <line x1="0"    y1="0"   x2="500"  y2="420" stroke="#E8611A" strokeWidth="0.4" strokeOpacity="0.1"/>
          <line x1="600"  y1="50"  x2="500"  y2="420" stroke="#FF8C42" strokeWidth="0.4" strokeOpacity="0.1"/>
          <line x1="900"  y1="220" x2="1000" y2="480" stroke="#E8611A" strokeWidth="0.4" strokeOpacity="0.1"/>
          <line x1="1200" y1="0"   x2="900"  y2="220" stroke="#ffb380" strokeWidth="0.5" strokeOpacity="0.13"/>
          <line x1="1200" y1="0"   x2="1000" y2="480" stroke="#E8611A" strokeWidth="0.4" strokeOpacity="0.1"/>
          <line x1="0"    y1="600" x2="300"  y2="200" stroke="#FF8C42" strokeWidth="0.4" strokeOpacity="0.1"/>
          <line x1="0"    y1="300" x2="200"  y2="550" stroke="#E8611A" strokeWidth="0.3" strokeOpacity="0.08"/>
          <line x1="1200" y1="300" x2="1000" y2="480" stroke="#ffb380" strokeWidth="0.3" strokeOpacity="0.08"/>
          <line x1="150"  y1="0"   x2="300"  y2="200" stroke="#FF8C42" strokeWidth="0.3" strokeOpacity="0.08"/>
          <line x1="1050" y1="0"   x2="900"  y2="220" stroke="#E8611A" strokeWidth="0.3" strokeOpacity="0.08"/>
          <line x1="450"  y1="600" x2="500"  y2="420" stroke="#FF8C42" strokeWidth="0.3" strokeOpacity="0.08"/>
          <line x1="950"  y1="600" x2="1000" y2="480" stroke="#ffb380" strokeWidth="0.3" strokeOpacity="0.08"/>

          {/* Nœuds déco — coins et bords */}
          <circle className="pn3" cx="0"    cy="0"   r="3"   fill="#ffb380" opacity="0.45"/>
          <circle className="pn5" cx="600"  cy="50"  r="4"   fill="#FF8C42" opacity="0.55"/>
          <circle className="pn2" cx="1200" cy="80"  r="3"   fill="#ffb380" opacity="0.45"/>
          <circle className="pn4" cx="1200" cy="0"   r="2.5" fill="#E8611A" opacity="0.45"/>
          <circle className="pn1" cx="0"    cy="200" r="2.5" fill="#FF8C42" opacity="0.4"/>
          <circle className="pn3" cx="500"  cy="420" r="4.5" fill="#E8611A" opacity="0.5"/>
          <circle className="pn5" cx="1000" cy="480" r="4"   fill="#ffb380" opacity="0.45"/>
          <circle className="pn2" cx="200"  cy="550" r="3"   fill="#E8611A" opacity="0.4"/>
          <circle className="pn4" cx="800"  cy="580" r="3"   fill="#FF8C42" opacity="0.4"/>
          <circle className="pn1" cx="0"    cy="600" r="2.5" fill="#E8611A" opacity="0.35"/>
          <circle className="pn3" cx="1200" cy="600" r="2.5" fill="#ffb380" opacity="0.35"/>

          {/* Nœuds bords supplémentaires */}
          <circle className="pn4" cx="150"  cy="0"   r="2"   fill="#FF8C42" opacity="0.4"/>
          <circle className="pn2" cx="350"  cy="0"   r="2.5" fill="#E8611A" opacity="0.4"/>
          <circle className="pn5" cx="850"  cy="0"   r="2"   fill="#ffb380" opacity="0.35"/>
          <circle className="pn1" cx="1050" cy="0"   r="2.5" fill="#FF8C42" opacity="0.4"/>
          <circle className="pn3" cx="0"    cy="300" r="2.5" fill="#E8611A" opacity="0.4"/>
          <circle className="pn4" cx="0"    cy="450" r="2"   fill="#ffb380" opacity="0.35"/>
          <circle className="pn2" cx="1200" cy="300" r="2.5" fill="#FF8C42" opacity="0.4"/>
          <circle className="pn5" cx="1200" cy="450" r="2"   fill="#E8611A" opacity="0.35"/>
          <circle className="pn1" cx="450"  cy="600" r="2.5" fill="#FF8C42" opacity="0.4"/>
          <circle className="pn3" cx="650"  cy="600" r="2"   fill="#ffb380" opacity="0.35"/>
          <circle className="pn4" cx="950"  cy="600" r="2.5" fill="#E8611A" opacity="0.4"/>
          <circle className="pn5" cx="300"  cy="200" r="2.5" fill="#FF8C42" opacity="0.5"/>
          <circle className="pn2" cx="900"  cy="220" r="3"   fill="#E8611A" opacity="0.5"/>
          <circle className="pn4" cx="750"  cy="300" r="2.5" fill="#ffb380" opacity="0.45"/>
          <circle className="pn1" cx="1100" cy="460" r="2.5" fill="#FF8C42" opacity="0.4"/>
        </svg>

        <div className="relative mx-auto max-w-5xl px-6 text-left">

          {/* Label + Titre */}
          <div className="mb-4 flex items-center gap-3">
            <span className="h-px w-8 bg-[#E8611A]" />
            <span className="text-xs font-semibold uppercase tracking-[0.2em] text-white/50">
              Comment ça marche
            </span>
          </div>
          <p className="mb-16 text-2xl font-bold text-white">
            4 étapes, 1 objectif : <span className="text-[#E8611A]">votre réussite</span>
          </p>

          {/* Timeline */}
          <div className="relative grid grid-cols-4 gap-8">
            <div className="absolute left-[8%] right-[8%] top-7 h-px bg-gradient-to-r from-[#E8611A] to-[#ffb380]" />
            {[
              { icon: "message-circle", title: "Parler",     desc: "Décrivez votre projet à ESTIA" },
              { icon: "brain",          title: "Analyser",   desc: "ESTIA évalue votre profil" },
              { icon: "compass",        title: "Orienter",   desc: "Le bon programme pour vous" },
              { icon: "send",           title: "Candidater", desc: "En quelques minutes" },
            ].map((s) => (
              <div key={s.title} className="flex flex-col items-center text-center">
                <div className="relative z-10 mb-4 flex h-14 w-14 items-center justify-center rounded-full bg-[#E8611A] ring-8 ring-[#E8611A]/15 shadow-lg shadow-[#E8611A]/30">
                  <Icon name={s.icon} className="h-6 w-6 text-white" />
                </div>
                <p className="text-sm font-bold text-white">{s.title}</p>
                <p className="mt-1 text-xs leading-relaxed text-white/50">{s.desc}</p>
              </div>
            ))}
          </div>

          {/* Stats */}
          <div className="mt-20 grid grid-cols-4 gap-6 border-t border-white/10 pt-12 text-center">
            {[
              { value: "11",   label: "Programmes intégrés" },
              { value: "12",   label: "Villes couvertes" },
              { value: "3",    label: "Langues supportées" },
              { value: "24/7", label: "Disponible en continu" },
            ].map((s) => (
              <div key={s.label}>
                <p className="text-3xl font-black text-white">{s.value}</p>
                <p className="mt-1 text-xs text-white/40">{s.label}</p>
              </div>
            ))}
          </div>

        </div>
      </section>

      {/* =========================================================
         7 — ACCOMPAGNEMENT + CHAT PREVIEW
         ========================================================= */}
      <section id="accompagnement" className="bg-[#FFF8F4] px-6 py-20">
        <div className="mx-auto max-w-7xl">

          {/* Haut : titre+features à gauche, chat 1 à droite */}
          <div className="grid grid-cols-2 gap-12 items-start mb-12">
            <div>
              <h2 className="text-2xl font-bold leading-snug text-[#0D1B2A]">
                Un Accompagnement<br/>Structuré et Personnalisé
              </h2>
              <p className="mt-4 text-sm leading-relaxed text-gray-600">
                Station IA analyse votre profil entrepreneurial et vous oriente vers les programmes, financements et formations les plus adaptés — à chaque étape.
              </p>
              <ul className="mt-8 space-y-5">
                {ACCOMPAGNEMENT.map((a) => (
                  <li key={a.title} className="flex items-start gap-4">
                    <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-gray-200 bg-white shadow-sm">
                      <Icon name={a.icon} className="h-5 w-5 text-[#E8611A]" />
                    </span>
                    <div>
                      <p className="text-sm font-semibold text-gray-900">{a.title}</p>
                      <p className="mt-0.5 text-sm text-gray-500">{a.desc}</p>
                    </div>
                  </li>
                ))}
              </ul>
            </div>
            <ChatPreview messages={CHAT_PREVIEW_1} />
          </div>

          {/* Bas : citation à gauche, chat Darija à droite */}
          <div className="grid grid-cols-2 gap-8 items-start">
            <div className="rounded-2xl border-l-4 border-[#E8611A] bg-[#0D1B2A] p-6">
              <Icon name="quote" className="mb-3 h-8 w-8 text-[#E8611A]" />
              <p className="text-lg font-bold italic leading-relaxed text-white">
                L'intelligence artificielle ne remplace pas l'humain — elle l'amplifie.
              </p>
              <div className="mt-5 border-t border-white/10 pt-5">
                <p className="mb-3 text-xs uppercase tracking-widest text-white/40">Confidentialité & Sécurité</p>
                <ul className="space-y-2">
                  {PRIVACY.map((p) => (
                    <li key={p.text} className="flex items-center gap-2.5 text-sm text-white/70">
                      <Icon name={p.icon} className="h-4 w-4 text-[#E8611A]" />
                      {p.text}
                    </li>
                  ))}
                </ul>
              </div>
            </div>
            <ChatPreview messages={CHAT_PREVIEW_2} />
          </div>

        </div>
      </section>

      {/* =========================================================
         8 — PROGRAMMES CAROUSEL
         ========================================================= */}
      <section id="programmes" className="bg-white px-6 py-20">
        <div className="mx-auto max-w-7xl">

          <ProgrammesCarousel />

          <div className="mt-16 flex flex-col items-center gap-6 text-center">
            <p className="max-w-xl text-2xl font-bold text-[#0D1B2A]">
              ESTIA simplifie tout — dites-nous votre projet,<br/>
              <span className="text-[#E8611A]">on s'occupe du reste.</span>
            </p>
            <button
              type="button"
              onClick={goChat}
              className="rounded-full bg-[#E8611A] px-8 py-4 text-base font-semibold text-white shadow-lg shadow-orange-100 transition-colors hover:bg-[#D4530F]"
            >
              Commencer maintenant →
            </button>
          </div>
        </div>
      </section>

      {/* =========================================================
         9 — COMPTEURS ANIMÉS + TÉMOIGNAGES
         ========================================================= */}
      <StatsTemoignages />

      {/* =========================================================
         12 — FOOTER (noir profond)
         ========================================================= */}
      <footer className="border-t border-white/[0.08] bg-[#081118] px-6 pb-8 pt-16">
        <div className="mx-auto max-w-7xl">
          <div className="mb-14 grid grid-cols-1 gap-12 lg:grid-cols-6">
            {/* Colonne 1 : marque + contacts + socials */}
            <div className="lg:col-span-2">
              <img src={logo} alt="Station A" className="h-8 w-auto brightness-0 invert" />
              <p className="mt-1 text-xs text-white/35">
                Infrastructure entrepreneuriale au Maroc
              </p>
              <p className="mt-4 max-w-xs text-sm leading-relaxed text-white/65">
                Station A connecte les porteurs de projets, les ressources et les
                opportunités pour transformer les idées en impact durable.
              </p>

              <div className="mt-6 flex gap-3">
                {SOCIALS.map((s) => (
                  <a
                    key={s}
                    href="#"
                    aria-label={s}
                    className="flex h-10 w-10 items-center justify-center rounded-full border border-white/20 text-white transition-all hover:border-[#E8611A] hover:bg-[#E8611A]/10"
                  >
                    <Icon name={s} className="h-4 w-4" />
                  </a>
                ))}
              </div>

              <div className="mt-6 space-y-2">
                <a
                  href="mailto:communication@stationa.co"
                  className="flex items-center gap-2 text-sm text-white/55 transition-colors hover:text-white/80"
                >
                  <Icon name="mail" className="h-4 w-4 text-[#E8611A]" />
                  communication@stationa.co
                </a>
                <span className="flex items-center gap-2 text-sm text-white/55">
                  <Icon name="map-pin" className="h-4 w-4 text-[#E8611A]" />
                  2, avenue Michlifen, Agdal, Rabat
                </span>
              </div>
            </div>

            {/* Colonnes 2-4 : liens */}
            {FOOTER_COLS.map((col) => (
              <div key={col.title}>
                <p className="mb-5 text-sm font-semibold text-white">{col.title}</p>
                <ul>
                  {col.links.map((l) => (
                    <li key={l}>
                      <a
                        href="#"
                        className="mb-2.5 block cursor-pointer text-sm text-white/55 transition-colors hover:text-white"
                      >
                        {l}
                      </a>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>

          {/* Ligne bas */}
          <div className="flex flex-wrap items-center justify-between gap-4 border-t border-white/[0.08] pt-6">
            <span className="text-xs text-white/35">
              © 2025 Station A Corporation · Station IA — ESTIA
            </span>
            <div className="flex flex-wrap gap-6">
              <a
                href="#"
                className="cursor-pointer text-xs text-white/35 transition-colors hover:text-white/65"
              >
                Mentions légales
              </a>
              <a
                href="#"
                className="cursor-pointer text-xs text-white/35 transition-colors hover:text-white/65"
              >
                Confidentialité
              </a>
              <Link
                to="/dashboard"
                className="text-xs font-semibold text-[#E8611A] transition-colors hover:text-[#FF8C42]"
              >
                Dashboard →
              </Link>
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
}

export default LandingPage;
