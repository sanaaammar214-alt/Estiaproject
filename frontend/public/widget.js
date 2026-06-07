/**
 * Widget embarquable Station A — script vanilla JS autonome.
 * ----------------------------------------------------------------------------
 * Intégration en 2 lignes sur n'importe quel site :
 *
 *   <script src="https://ton-app.vercel.app/widget.js"></script>
 *   <div id="stationa-chat"></div>
 *
 * Configuration optionnelle (à définir AVANT le <script>) :
 *
 *   <script>
 *     window.StationAChatConfig = {
 *       apiUrl: "https://ton-app.vercel.app", // URL de l'app (où vit /chat)
 *       position: "bottom-right",             // "bottom-right" | "bottom-left"
 *       primaryColor: "#6c63ff"               // couleur du bouton flottant
 *     };
 *   </script>
 * ----------------------------------------------------------------------------
 */
(function () {
  "use strict";

  // Évite les doubles injections si le script est chargé plusieurs fois.
  if (window.__stationAChatLoaded) return;
  window.__stationAChatLoaded = true;

  // --- Configuration (valeurs par défaut + surcharge utilisateur) -----------
  var userConfig = window.StationAChatConfig || {};
  var config = {
    // À défaut, on déduit l'URL de l'app depuis l'emplacement du script.
    apiUrl: userConfig.apiUrl || guessAppUrl(),
    position: userConfig.position || "bottom-right",
    primaryColor: userConfig.primaryColor || "#6c63ff",
  };

  // Déduit l'URL de base à partir de la balise <script> qui a chargé ce fichier.
  function guessAppUrl() {
    try {
      var current = document.currentScript;
      if (current && current.src) {
        return new URL(current.src).origin;
      }
    } catch {
      /* origine indéterminable : on retombe sur window.location */
    }
    return window.location.origin;
  }

  // Position du widget (coin choisi).
  var isLeft = config.position === "bottom-left";
  var sideStyle = isLeft ? "left: 20px;" : "right: 20px;";

  // --- Bouton flottant 💬 ---------------------------------------------------
  var launcher = document.createElement("button");
  launcher.setAttribute("aria-label", "Ouvrir l'assistant Station A");
  launcher.innerHTML = "💬";
  launcher.style.cssText = [
    "position: fixed",
    "bottom: 20px",
    sideStyle,
    "z-index: 2147483000",
    "width: 60px",
    "height: 60px",
    "border-radius: 50%",
    "border: none",
    "cursor: pointer",
    "font-size: 26px",
    "line-height: 1",
    "background: " + config.primaryColor,
    "color: #ffffff",
    "box-shadow: 0 8px 24px rgba(0,0,0,0.25)",
    "display: flex",
    "align-items: center",
    "justify-content: center",
    "transition: transform 0.2s ease",
  ].join(";");

  launcher.addEventListener("mouseenter", function () {
    launcher.style.transform = "scale(1.08)";
  });
  launcher.addEventListener("mouseleave", function () {
    launcher.style.transform = "scale(1)";
  });

  // --- Conteneur de l'iframe (panneau de chat) ------------------------------
  var panel = document.createElement("div");
  panel.style.cssText = [
    "position: fixed",
    "bottom: 92px",
    sideStyle,
    "z-index: 2147483000",
    "width: 380px",
    "max-width: calc(100vw - 40px)",
    "height: 600px",
    "max-height: calc(100vh - 120px)",
    "border-radius: 16px",
    "overflow: hidden",
    "box-shadow: 0 16px 48px rgba(0,0,0,0.35)",
    "background: #0f1117",
    "display: none",
    "opacity: 0",
    "transform: translateY(12px)",
    "transition: opacity 0.25s ease, transform 0.25s ease",
  ].join(";");

  // L'iframe pointe vers la page /chat de l'application déployée.
  var iframe = document.createElement("iframe");
  iframe.src = config.apiUrl.replace(/\/$/, "") + "/chat";
  iframe.title = "Assistant Station A";
  iframe.style.cssText = "width: 100%; height: 100%; border: none;";
  panel.appendChild(iframe);

  // --- Logique d'ouverture / fermeture --------------------------------------
  var open = false;
  function toggle() {
    open = !open;
    if (open) {
      panel.style.display = "block";
      // Force un reflow pour déclencher la transition d'apparition.
      void panel.offsetHeight;
      panel.style.opacity = "1";
      panel.style.transform = "translateY(0)";
      launcher.innerHTML = "✕";
    } else {
      panel.style.opacity = "0";
      panel.style.transform = "translateY(12px)";
      launcher.innerHTML = "💬";
      setTimeout(function () {
        if (!open) panel.style.display = "none";
      }, 250);
    }
  }
  launcher.addEventListener("click", toggle);

  // --- Montage dans le DOM ---------------------------------------------------
  function mount() {
    document.body.appendChild(panel);
    document.body.appendChild(launcher);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", mount);
  } else {
    mount();
  }
})();
