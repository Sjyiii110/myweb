// 全局工具：管理 session_id 与年龄段，并提供简单封装

const STORAGE_KEY_SESSION = "deep_ocean_session_id";
const STORAGE_KEY_AGE = "deep_ocean_age_group";

export function getOrCreateSessionId() {
  let sid = localStorage.getItem(STORAGE_KEY_SESSION);
  if (!sid) {
    sid = crypto.randomUUID ? crypto.randomUUID() : String(Date.now()) + "-" + Math.random().toString(16).slice(2);
    localStorage.setItem(STORAGE_KEY_SESSION, sid);
  }
  return sid;
}

export function setAgeGroup(age) {
  localStorage.setItem(STORAGE_KEY_AGE, age);
}

export function getAgeGroup() {
  return localStorage.getItem(STORAGE_KEY_AGE) || "";
}

export function getSessionAndAge() {
  return {
    session_id: getOrCreateSessionId(),
    age_group: getAgeGroup(),
  };
}

// 情绪日历：渲染某月，并标记有情绪记录的日期
function renderCalendar(year, month, moodDates) {
  const titleEl = document.getElementById("calendarTitle");
  const daysEl = document.getElementById("calendarDays");
  if (!titleEl || !daysEl) return;

  titleEl.textContent = `${year}年${month}月`;
  const first = new Date(year, month - 1, 1);
  const last = new Date(year, month, 0);
  const firstWeekday = first.getDay();
  const totalDays = last.getDate();

  let html = "";
  for (let i = 0; i < firstWeekday; i++) html += '<span class="calendar-day calendar-day--empty"></span>';
  for (let d = 1; d <= totalDays; d++) {
    const key = String(d);
    const info = moodDates[key];
    const emoji = info ? info.emoji : "";
    const cls = info ? "calendar-day calendar-day--mood" : "calendar-day";
    html += `<span class="${cls}" data-day="${d}">${d}${emoji ? `<span class="calendar-emoji">${emoji}</span>` : ""}</span>`;
  }
  daysEl.innerHTML = html;
}

// 情绪便利贴弹层：打开/关闭
function openStickyModal(text) {
  const overlay = document.getElementById("stickyModalOverlay");
  const textEl = document.getElementById("stickyModalText");
  if (!overlay || !textEl) return;
  textEl.textContent = text || "加载中…";
  overlay.setAttribute("aria-hidden", "false");
  overlay.classList.add("sticky-modal--open");
}

function closeStickyModal() {
  const overlay = document.getElementById("stickyModalOverlay");
  if (!overlay) return;
  overlay.setAttribute("aria-hidden", "true");
  overlay.classList.remove("sticky-modal--open");
}

// 首页交互：绑定年龄段按钮状态 + 情绪日历 + 情绪便利贴
document.addEventListener("DOMContentLoaded", () => {
  const ageBtns = document.querySelectorAll(".age-btn");
  if (ageBtns.length) {
    const savedAge = getAgeGroup();
    ageBtns.forEach((btn) => {
      const age = btn.dataset.age;
      if (savedAge && age === savedAge) {
        btn.classList.add("active");
      }
      btn.addEventListener("click", () => {
        ageBtns.forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        setAgeGroup(age);
      });
    });
  }

  // 情绪日历
  let calendarYear = new Date().getFullYear();
  let calendarMonth = new Date().getMonth() + 1;
  const { session_id } = getSessionAndAge();

  async function loadMoodCalendar() {
    try {
      const resp = await fetch(
        `/api/mood-calendar?session_id=${encodeURIComponent(session_id)}&year=${calendarYear}&month=${calendarMonth}`
      );
      if (!resp.ok) return;
      const data = await resp.json();
      renderCalendar(calendarYear, calendarMonth, data.dates || {});
    } catch (e) {
      console.error(e);
      renderCalendar(calendarYear, calendarMonth, {});
    }
  }

  const prevBtn = document.getElementById("calendarPrev");
  const nextBtn = document.getElementById("calendarNext");
  prevBtn?.addEventListener("click", () => {
    if (calendarMonth === 1) {
      calendarYear--;
      calendarMonth = 12;
    } else {
      calendarMonth--;
    }
    loadMoodCalendar();
  });
  nextBtn?.addEventListener("click", () => {
    if (calendarMonth === 12) {
      calendarYear++;
      calendarMonth = 1;
    } else {
      calendarMonth++;
    }
    loadMoodCalendar();
  });
  loadMoodCalendar();

  // 情绪便利贴：点击后弹层展示鼓励语（先打开弹层再请求，避免无反应）
  const overlayEl = document.getElementById("stickyModalOverlay");
  const textEl = document.getElementById("stickyModalText");
  const todayStr = new Date().toISOString().slice(0, 10);

  document.querySelectorAll(".sticky-note").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      e.preventDefault();
      openStickyModal("加载中…");

      const fallback = () => {
        if (textEl) textEl.textContent = "今天也要对自己好一点～";
      };
      const timeout = setTimeout(fallback, 8000);

      fetch(
        `/api/encouragement?session_id=${encodeURIComponent(session_id)}&date_str=${encodeURIComponent(todayStr)}`
      )
        .then((r) => r.json())
        .then((data) => {
          clearTimeout(timeout);
          const msg = data && data.text ? data.text : "今天也要对自己好一点～";
          if (textEl) textEl.textContent = msg;
        })
        .catch(() => {
          clearTimeout(timeout);
          if (textEl) textEl.textContent = "今天也要对自己好一点～";
        });
    });
  });

  document.getElementById("stickyModalClose")?.addEventListener("click", closeStickyModal);
  if (overlayEl) {
    overlayEl.addEventListener("click", (e) => {
      if (e.target.classList.contains("sticky-modal-backdrop") || e.target.id === "stickyModalOverlay") {
        closeStickyModal();
      }
    });
  }
});

