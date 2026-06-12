import SourceBadge from "./SourceBadge";
import AvatarESTIA from "./AvatarESTIA";

/**
 * Bulle de message : utilisateur à droite (orange), bot à gauche (blanc épuré).
 * Gère le RTL automatique et l'affichage des sources sous les réponses du bot.
 * @param {{ message: { role: string, text: string, sources?: string[], rtl?: boolean, isError?: boolean } }} props
 */
function MessageBubble({ message }) {
  const isUser = message.role === "user";
  // RTL réservé à l'arabe en graphie arabe : message.rtl vaut true seulement si
  // language === "ar" ou si le contenu contient des caractères arabes (voir useChat).
  // La darija en arabizi (latin) et le français restent donc LTR + alignés à gauche.
  const dir = message.rtl ? "rtl" : "ltr";
  const alignClass = dir === "rtl" ? "text-right" : "text-left";

  return (
    <div
      className={`flex animate-message-in items-end gap-2 ${
        isUser ? "flex-row-reverse" : "flex-row"
      }`}
    >
      {/* Avatar du bot (ESTIA) */}
      {!isUser && (
        <div className="shrink-0">
          <AvatarESTIA size={32} />
        </div>
      )}

      <div className={`flex max-w-[82%] flex-col gap-2 ${isUser ? "items-end" : "items-start"}`}>
        <div
          dir={dir}
          className={
            isUser
              ? // Bulle utilisateur : orange Station A, coin haut-droit rogné.
                "rounded-2xl rounded-tr-sm bg-[#E8611A] px-4 py-3 leading-relaxed text-white"
              : // Bulle bot : blanc épuré, border subtile, coin haut-gauche rogné.
                `rounded-2xl rounded-tl-sm border px-4 py-3 leading-relaxed shadow-sm ${
                  message.isError
                    ? "border-red-200 bg-red-50 text-red-600"
                    : "border-gray-100 bg-white text-gray-800"
                }`
          }
        >
          <p className={`whitespace-pre-wrap break-words ${alignClass}`}>{message.text}</p>
        </div>

        {/* Sources affichées sous la réponse du bot */}
        {!isUser && message.sources && message.sources.length > 0 && (
          <div className="flex flex-wrap gap-1.5">
            {message.sources.map((src, i) => (
              <SourceBadge key={`${src}-${i}`} label={src} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

export default MessageBubble;
