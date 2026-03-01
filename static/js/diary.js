import { getSessionAndAge } from "./main.js";

document.addEventListener("DOMContentLoaded", () => {
  const diaryList = document.getElementById("diaryList");
  const { session_id } = getSessionAndAge();

  async function loadDiaries() {
    try {
      const resp = await fetch(`/api/diary?session_id=${encodeURIComponent(session_id)}`);
      if (!resp.ok) return;
      const data = await resp.json();
      diaryList.innerHTML = "";
      if (!data.length) {
        diaryList.innerHTML =
          '<p class="hint">暂时还没有日记。当你和海底伙伴聊过天后，这里会慢慢亮起来。</p>';
        return;
      }
      data.forEach((d) => {
        const item = document.createElement("div");
        item.className = "diary-item";
        const meta = document.createElement("div");
        meta.className = "diary-meta";
        const time = new Date(d.created_at).toLocaleString("zh-CN", {
          month: "2-digit",
          day: "2-digit",
          hour: "2-digit",
          minute: "2-digit",
        });
        const partner =
          d.bot_key === "turtle" ? "海龟" : d.bot_key === "dolphin" ? "海豚" : "水母";
        meta.textContent = `${time} · ${partner} · 情绪：${d.mood_tag || "未标注"}`;

        const content = document.createElement("div");
        content.textContent = d.content;

        item.appendChild(meta);
        item.appendChild(content);
        diaryList.appendChild(item);
      });
    } catch (e) {
      console.error(e);
    }
  }

  loadDiaries();
});

