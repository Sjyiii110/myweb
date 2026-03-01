import { getSessionAndAge } from "./main.js";

document.addEventListener("DOMContentLoaded", () => {
  const messageInput = document.getElementById("userMessage");
  const creatureSelect = document.getElementById("creatureSelect");
  const sendBtn = document.getElementById("sendBottleBtn");
  const chatWindow = document.getElementById("chatWindow");
  const moodTagEl = document.getElementById("moodTag");

  function appendMessage(role, text, creature) {
    const wrapper = document.createElement("div");
    wrapper.className = `chat-message ${role === "user" ? "user" : "bot"}`;

    const meta = document.createElement("div");
    meta.className = "meta";
    const time = new Date().toLocaleTimeString("zh-CN", { hour: "2-digit", minute: "2-digit" });
    if (role === "user") {
      meta.textContent = `我 · ${time}`;
    } else {
      const creatureName =
        creature === "turtle" ? "海龟" : creature === "dolphin" ? "海豚" : "水母";
      meta.textContent = `${creatureName} · ${time}`;
    }

    const bubble = document.createElement("div");
    bubble.className = role === "user" ? "bubble bubble--note" : "bubble";
    bubble.textContent = text;

    wrapper.appendChild(meta);
    wrapper.appendChild(bubble);
    chatWindow.appendChild(wrapper);
    chatWindow.scrollTop = chatWindow.scrollHeight;

    // 用户消息：在漂流瓶里显示小纸条摘要
    if (role === "user") {
      const noteEl = document.getElementById("bottleNote");
      const noteTextEl = document.getElementById("bottleNoteText");
      if (noteEl && noteTextEl) {
        const snippet = text.length > 18 ? text.slice(0, 18) + "…" : text;
        noteTextEl.textContent = snippet;
        noteEl.setAttribute("aria-hidden", "false");
        noteEl.classList.add("bottle-note--visible");
      }
    }
  }

  async function sendBottleMessage() {
    const text = messageInput.value.trim();
    if (!text) {
      alert("可以先写一点点，再把它装进瓶子里哦。");
      return;
    }

    const creature = creatureSelect.value || "jellyfish";

    appendMessage("user", text, creature);
    messageInput.value = "";

    sendBtn.disabled = true;
    sendBtn.textContent = "漂流中…";

    try {
      const { session_id, age_group } = getSessionAndAge();
      const resp = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          session_id,
          message: text,
          creature,
          age_group,
        }),
      });

      if (!resp.ok) {
        throw new Error("服务器开小差了");
      }
      const data = await resp.json();
      appendMessage("bot", data.reply, creature);
      if (data.mood_tag) {
        moodTagEl.textContent = `系统小小判断：你现在的整体情绪偏向「${data.mood_tag}」，可以慢慢对自己温柔一点。`;
      }
    } catch (e) {
      appendMessage("bot", "海底信号有点弱，我暂时没能听清楚。可以稍后再试一次吗？", creature);
      console.error(e);
    } finally {
      sendBtn.disabled = false;
      sendBtn.textContent = "装进漂流瓶并抛入海中";
    }
  }

  sendBtn?.addEventListener("click", sendBottleMessage);

  // 输入框内按回车发送，Shift+Enter 换行
  messageInput?.addEventListener("keydown", (e) => {
    if (e.key !== "Enter") return;
    if (e.shiftKey) return; // Shift+Enter 保留默认换行
    e.preventDefault();
    sendBottleMessage();
  });
});

