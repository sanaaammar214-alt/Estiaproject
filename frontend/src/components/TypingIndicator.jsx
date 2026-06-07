import AvatarESTIA from "./AvatarESTIA";

// Indicateur de chargement : trois points animés dans une bulle bot épurée.
function TypingIndicator() {
  return (
    <div className="flex items-end gap-2 animate-message-in">
      {/* Avatar du bot (ESTIA) */}
      <div className="shrink-0">
        <AvatarESTIA size={32} />
      </div>
      <div className="flex items-center gap-1.5 rounded-2xl rounded-tl-sm border border-gray-100 bg-white px-4 py-3.5 shadow-sm">
        <span className="dot-typing h-2 w-2 rounded-full bg-gray-400" />
        <span
          className="dot-typing h-2 w-2 rounded-full bg-gray-400"
          style={{ animationDelay: "0.15s" }}
        />
        <span
          className="dot-typing h-2 w-2 rounded-full bg-gray-400"
          style={{ animationDelay: "0.3s" }}
        />
      </div>
    </div>
  );
}

export default TypingIndicator;
