document.addEventListener("DOMContentLoaded", () => {
  const messagesEl = document.getElementById("chat-messages");
  const form = document.getElementById("chat-form");
  const input = document.getElementById("chat-input");
  const sendBtn = document.getElementById("chat-send");
  const clearBtn = document.getElementById("chat-clear");
  const modeSelect = document.getElementById("chat-mode");

  const WELCOME_TEXT =
    "Hi! I'm Brew Buddy, your Daily Brew assistant. Ask me about cold brew storage, brewing tips, caffeine, delivery, or offers.";

  function appendMessage(text, role, metaText = "") {
    const bubble = document.createElement("div");
    bubble.className = `msg ${role === "user" ? "msg-user" : "msg-bot"}`;
    bubble.textContent = text;

    if (metaText) {
      const meta = document.createElement("div");
      meta.className = "msg-meta";
      meta.textContent = metaText;
      bubble.appendChild(meta);
    }

    messagesEl.appendChild(bubble);
    messagesEl.scrollTop = messagesEl.scrollHeight;
    return bubble;
  }

  function resetChat() {
    messagesEl.innerHTML = "";
    appendMessage(WELCOME_TEXT, "bot");
  }

  async function sendQuestion(questionText) {
    const q = questionText.trim();
    if (!q) return;

    appendMessage(q, "user");
    input.value = "";
    input.disabled = true;
    sendBtn.disabled = true;

    const loadingBubble = appendMessage("Brew Buddy is thinking...", "bot");

    try {
      const mode = modeSelect ? modeSelect.value : "improved";
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: q, mode }),
      });

      const data = await res.json();
      loadingBubble.remove();

      if (!res.ok) {
        appendMessage(data.detail || "Unable to answer right now. Please try again.", "bot");
        return;
      }

      const tags = [`mode: ${data.mode}`];
      if (data.shortcut_used) tags.push("order shortcut");
      else if (data.cache_hit) tags.push("cache hit");
      else if (data.retrieved_ids?.length) tags.push(`KB: ${data.retrieved_ids.join(", ")}`);
      tags.push(`tokens: ${data.input_tokens}+${data.output_tokens}`);
      tags.push(`${data.latency_s}s`);

      appendMessage(data.answer, "bot", tags.join(" • "));
    } catch (_) {
      loadingBubble.remove();
      appendMessage("Network error while reaching Brew Buddy. Please try again.", "bot");
    } finally {
      input.disabled = false;
      sendBtn.disabled = false;
      input.focus();
    }
  }

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    sendQuestion(input.value);
  });

  clearBtn.addEventListener("click", resetChat);

  document.querySelectorAll(".chip-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      sendQuestion(btn.dataset.question || btn.textContent);
    });
  });

  resetChat();
});
