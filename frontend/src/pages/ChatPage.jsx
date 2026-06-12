import { useEffect, useRef, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { useChat } from "../hooks/useChat";
import { useProfile } from "../hooks/useProfile";
import { useApp } from "../context/AppContext";
import MessageBubble from "../components/MessageBubble";
import ProfileCard from "../components/ProfileCard";
import TypingIndicator from "../components/TypingIndicator";
import AvatarESTIA from "../components/AvatarESTIA";
import logo from "../assets/logo.png";

// Nombre de messages utilisateur déclenchant l'analyse automatique du profil.
const PROFILE_TRIGGER_COUNT = 5;

const LANGS = [
  { code: "fr",  flag: "🇫🇷", label: "Français",  sub: "Continuer en français" },
  { code: "ar",  flag: "🇲🇦", label: "العربية",    sub: "متابعة بالعربية" },
  { code: "dar", flag: "🇲🇦", label: "Darija",     sub: "نكملو بالدارجة" },
];

const SUGGESTIONS = {
  fr:  ["Qu'est-ce que Station A ?", "Quels programmes proposez-vous ?", "Comment candidater ?", "Qui peut bénéficier ?"],
  ar:  ["ما هي Station A ؟", "ما هي البرامج المتاحة؟", "كيف أتقدم بطلب؟", "ما هي شروط الاستفادة؟"],
  dar: ["Chno hiya Station A?", "Chno huma les programmes?", "Kifach ncandidat?", "Chkoun li ystafid?"],
};

/**
 * Page de conversation avec ESTIA.
 * Gère le chat RAG + l'analyse automatique du profil après 5 messages.
 */
function ChatPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const [language, setLanguage] = useState(null);
  const { messages, sessionId, loading, sendMessage, addProfileCard } = useChat(language);
  const { profileData, isAnalyzing, analyzeProfile } = useProfile();
  const { setProfile } = useApp();
  const [input, setInput] = useState("");

  // Garde-fous : éviter de déclencher / afficher / pré-remplir plusieurs fois.
  const analyzeTriggeredRef = useRef(false);
  const profileShownRef = useRef(false);
  const prefillRef = useRef(false);

  const endRef = useRef(null);
  const textareaRef = useRef(null);

  const userCount = messages.filter((m) => m.role === "user").length;

  // Pré-remplissage depuis la landing (recherche / filtre) : envoi automatique.
  useEffect(() => {
    const prefill = location.state?.prefill;
    if (prefill && !prefillRef.current) {
      prefillRef.current = true;
      sendMessage(prefill);
    }
  }, [location.state, sendMessage]);

  // Scroll vers le dernier message à chaque mise à jour.
  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading, isAnalyzing]);

  // Déclenche l'analyse du profil après le 5e message utilisateur (une seule fois).
  useEffect(() => {
    if (userCount >= PROFILE_TRIGGER_COUNT && !analyzeTriggeredRef.current && !loading) {
      analyzeTriggeredRef.current = true;
      analyzeProfile(messages, sessionId);
    }
  }, [userCount, loading, messages, sessionId, analyzeProfile]);

  // Quand le profil arrive : on le partage (contexte) et on l'affiche dans le chat.
  useEffect(() => {
    if (profileData && !profileShownRef.current) {
      profileShownRef.current = true;
      setProfile(profileData);
      addProfileCard(profileData);
    }
  }, [profileData, setProfile, addProfileCard]);

  const handleSend = () => {
    const text = input.trim();
    if (!text || loading) return;
    sendMessage(text);
    setInput("");
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleSuggestion = (text) => {
    if (loading) return;
    sendMessage(text);
    setInput("");
    textareaRef.current?.focus();
  };

  return (
    <div className="flex h-screen flex-col bg-bg text-text">
      {/* ------------------------- En-tête ------------------------- */}
      <header className="sticky top-0 z-10 bg-white border-b border-gray-100 px-4 py-3 sm:px-6">
        <div className="mx-auto flex max-w-3xl items-center justify-between">
          <div className="flex items-center gap-3">
            <AvatarESTIA size={36} />
            <div>
              <div className="flex items-center gap-2">
                <img src={logo} alt="Station A" className="h-5 w-auto" />
              </div>
              <div className="mt-0.5 flex items-center gap-1.5">
                <span className="h-1.5 w-1.5 rounded-full bg-emerald-400 animate-pulse" />
                <span className="text-[11px] text-gray-400">
                  {isAnalyzing ? "Analyse du profil…" : "En ligne · ESTIA"}
                </span>
              </div>
            </div>
          </div>
          <Link
            to="/"
            className="rounded-full border border-gray-200 px-4 py-1.5 text-sm text-gray-500 transition-colors hover:border-[#E8611A] hover:text-[#E8611A]"
          >
            ← Retour
          </Link>
        </div>
      </header>

      {/* --------------------- Zone des messages -------------------- */}
      <main className="flex-1 overflow-y-auto bg-[#FFF8F4] px-4 py-6 sm:px-6">
        {language === null ? (
          <div className="mx-auto flex max-w-sm flex-col items-center gap-6 pt-16 text-center">
            <div>
              <p className="text-lg font-bold text-[#0D1B2A]">Choisissez votre langue</p>
              <p className="mt-1 text-xs text-gray-400">اختر لغتك · Choix de la langue</p>
            </div>
            <div className="flex w-full flex-col gap-3">
              {LANGS.map((l) => (
                <button
                  key={l.code}
                  type="button"
                  onClick={() => setLanguage(l.code)}
                  className="flex items-center gap-4 rounded-2xl border border-gray-200
                             bg-white px-6 py-4 text-left shadow-sm transition-all
                             hover:border-[#E8611A] hover:shadow-md"
                >
                  <span className="text-2xl">{l.flag}</span>
                  <div>
                    <p className="text-sm font-bold text-[#0D1B2A]">{l.label}</p>
                    <p className="text-xs text-gray-400">{l.sub}</p>
                  </div>
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div className="mx-auto flex max-w-3xl flex-col gap-5" dir={language === "ar" ? "rtl" : "ltr"}>
            {messages.map((msg) =>
              msg.type === "profile" ? (
                <ProfileCard key={msg.id} profile={msg.profile} onCandidater={() => navigate("/candidature")} />
              ) : (
                <MessageBubble key={msg.id} message={msg} />
              )
            )}
            {userCount === 0 && language && (
              <div className="flex flex-wrap gap-2 mt-1">
                {(SUGGESTIONS[language] ?? []).map((q) => (
                  <button
                    key={q}
                    type="button"
                    onClick={() => handleSuggestion(q)}
                    className="rounded-full px-4 py-2 transition-colors"
                    style={{ background: "#fff8f0", color: "#1B4F72", border: "1px solid #F39C12", fontSize: "13px" }}
                    onMouseEnter={(e) => { e.currentTarget.style.background = "#F39C12"; e.currentTarget.style.color = "#ffffff"; }}
                    onMouseLeave={(e) => { e.currentTarget.style.background = "#fff8f0"; e.currentTarget.style.color = "#1B4F72"; }}
                  >
                    {q}
                  </button>
                ))}
              </div>
            )}
            {(loading || isAnalyzing) && <TypingIndicator />}
            <div ref={endRef} />
          </div>
        )}
      </main>

      {/* ----------------------- Zone de saisie --------------------- */}
      <footer className="bg-white border-t border-gray-100 px-4 py-4 sm:px-6">
        <div className="mx-auto flex max-w-3xl items-end gap-3">
          <textarea
            ref={textareaRef}
            rows={1}
            value={input}
            disabled={loading || language === null}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Écrivez votre message…"
            className="max-h-40 min-h-[48px] flex-1 resize-none rounded-2xl border
                       border-gray-200 bg-[#FFF8F4] px-5 py-3 text-sm text-gray-800
                       placeholder:text-gray-400 focus:border-[#E8611A]
                       focus:ring-2 focus:ring-orange-100 focus:outline-none
                       disabled:opacity-50"
          />
          <button
            type="button"
            onClick={handleSend}
            disabled={loading || language === null || !input.trim()}
            aria-label="Envoyer le message"
            className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full
                       bg-[#E8611A] text-white shadow-md transition-colors hover:bg-[#D4530F]
                       disabled:cursor-not-allowed disabled:opacity-40"
          >
            <svg
              viewBox="0 0 24 24"
              className="h-5 w-5"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="m22 2-7 20-4-9-9-4Z" />
              <path d="M22 2 11 13" />
            </svg>
          </button>
        </div>
      </footer>
    </div>
  );
}

export default ChatPage;
