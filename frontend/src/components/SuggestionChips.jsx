import { isRtl } from "../utils/api";

// Questions proposées à l'utilisateur au démarrage.
const SUGGESTIONS = [
  "Qu'est-ce que le programme Fikra ?",
  "Comment rejoindre Station A ?",
  "Quels financements disponibles ?",
  "كيفاش نجوين Station A ؟",
];

/**
 * Liste de suggestions cliquables.
 * @param {{ onSelect: (text: string) => void, disabled?: boolean }} props
 */
function SuggestionChips({ onSelect, disabled }) {
  return (
    <div className="flex flex-wrap gap-2">
      {SUGGESTIONS.map((text) => {
        const rtl = isRtl(text);
        return (
          <button
            key={text}
            type="button"
            disabled={disabled}
            onClick={() => onSelect(text)}
            dir={rtl ? "rtl" : "ltr"}
            className="rounded-full border border-[#E8611A] bg-white px-4 py-2 text-sm
                       font-medium text-[#E8611A] transition-all
                       hover:bg-[#E8611A] hover:text-white hover:shadow-md
                       disabled:cursor-not-allowed disabled:opacity-50"
          >
            {text}
          </button>
        );
      })}
    </div>
  );
}

export default SuggestionChips;
