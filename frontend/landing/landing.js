/* ===========================
 * landing.js (full version)
 * =========================== */

/* 1) Hiển thị năm ở footer */
(() => {
  const yearEl = document.getElementById('year');
  if (yearEl) yearEl.textContent = new Date().getFullYear();
})();

/* 2) (Legacy) Demo form — nếu còn trong DOM thì vẫn hoạt động */
(() => {
  const form = document.getElementById('demoForm');
  const out  = document.getElementById('demoOutput');
  if (!form || !out) return;

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const topic  = (document.getElementById('topic')?.value || '').trim() || 'Chủ đề của bạn';
    const hint   = (document.getElementById('hint')?.value || '').trim();
    const useWeb = !!document.getElementById('useWeb')?.checked;

    out.textContent = 'Đang gợi ý...';

    try {
      const res = await fetch('/api/mindmap/ask', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          prompt: `${topic}\n\n${hint}`.trim(),
          search_on_web: useWeb
        })
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data?.detail || 'API trả về lỗi');
      out.textContent = JSON.stringify(data, null, 2);
    } catch {
      const suggestion = {
        topic,
        branches: [
          { title: 'Khái niệm', ideas: ['Định nghĩa', 'Từ khoá', 'Ví dụ ngắn'] },
          { title: 'Nội dung chính', ideas: ['Ý 1', 'Ý 2', 'Ý 3'] },
          { title: 'Ôn tập', ideas: ['Câu hỏi nhanh', 'Bài tập nhỏ'] }
        ]
      };
      out.textContent = JSON.stringify(suggestion, null, 2);
    }
  });
})();

/* 3) Kích hoạt Lucide icons khi DOM sẵn sàng */
document.addEventListener('DOMContentLoaded', () => {
  if (window.lucide?.createIcons) window.lucide.createIcons();
});

/* 4) Khu vực Demo (tabs + 2 carousel trái/phải) */
(() => {
  const root = document.querySelector('.mm-demo');
  if (!root) return;

  /* 4.1 Tabs chỉ để underline active (không đổi nội dung) */
  const tabs = root.querySelectorAll('#mm-tabs .mm-tab');
  tabs.forEach((t) =>
    t.addEventListener('click', () => {
      tabs.forEach((x) => x.classList.remove('active'));
      t.classList.add('active');
    })
  );

  /* 4.2 Tạo carousel (dùng chung cho 2 khối) */
  function createCarousel({ trackId, viewportId, dotsId, prevId, nextId, auto = 4000 }) {
    const track    = document.getElementById(trackId);
    const viewport = document.getElementById(viewportId);
    const dotsWrap = document.getElementById(dotsId);
    const prevBtn  = document.getElementById(prevId);
    const nextBtn  = document.getElementById(nextId);
    if (!track || !viewport || !dotsWrap || !prevBtn || !nextBtn) return;

    const slides = Array.from(track.children);

    // Đọc index hiện tại từ dataset (hữu ích khi quay về từ bfcache)
    let index = Number(track.dataset.index || 0);
    let timer = null;

    // Tạo dots nếu chưa có hoặc số lượng khác
    if (dotsWrap.children.length !== slides.length) {
      dotsWrap.innerHTML = '';
      slides.forEach((_, i) => {
        const b = document.createElement('button');
        if (i === index) b.classList.add('is-active');
        b.addEventListener('click', () => go(i));
        dotsWrap.appendChild(b);
      });
    }
    const dots = Array.from(dotsWrap.children);

    function update() {
      // Lưu index để lần quay về có thể khôi phục đúng vị trí
      track.dataset.index = String(index);
      track.style.transform = `translateX(-${index * 100}%)`;
      dots.forEach((d, i) => d.classList.toggle('is-active', i === index));
      syncHeights();
    }
    function go(i) {
      index = (i + slides.length) % slides.length;
      update();
      restart();
    }
    function next() { go(index + 1); }
    function prev() { go(index - 1); }

    // Nút điều hướng
    nextBtn.onclick = next;
    prevBtn.onclick = prev;

    // Tự động chạy
    function start()  { stop(); timer = setInterval(next, auto); }
    function stop()   { if (timer) clearInterval(timer); }
    function restart(){ start(); }

    // Pause khi hover
    viewport.addEventListener('mouseenter', stop);
    viewport.addEventListener('mouseleave', start);

    // Kéo/thả chuột & chạm
    let isDown = false, startX = 0, curX = 0;
    const threshold = () => Math.max(40, viewport.clientWidth * 0.12);

    function down(e) {
      isDown = true;
      startX = (e.touches ? e.touches[0].clientX : e.clientX);
      viewport.classList.add('grabbing');
      stop();
    }
    function move(e) {
      if (!isDown) return;
      curX = (e.touches ? e.touches[0].clientX : e.clientX);
      const d = curX - startX;
      track.style.transition = 'none';
      track.style.transform = `translateX(calc(-${index * 100}% + ${d}px))`;
    }
    function up() {
      if (!isDown) return;
      isDown = false;
      viewport.classList.remove('grabbing');
      track.style.transition = '';
      const d = curX - startX;
      Math.abs(d) > threshold() ? (d < 0 ? next() : prev()) : update();
      start();
    }

    viewport.addEventListener('mousedown', down);
    viewport.addEventListener('mousemove', move);
    document.addEventListener('mouseup', up);
    viewport.addEventListener('touchstart', down, { passive: true });
    viewport.addEventListener('touchmove',  move, { passive: true });
    viewport.addEventListener('touchend',   up);

    // Khởi tạo
    update();
    start();
  }

  /* 4.3 Đồng bộ chiều cao 2 viewport (trái/phải) */
  function syncHeights() {
    const L = document.getElementById('mmViewport');
    const R = document.getElementById('mmViewportFb');
    if (!L || !R) return;

    // Tính theo nội dung thực để tránh “kéo dài trắng”
    const h = Math.max(
      L.scrollHeight, R.scrollHeight,
      L.offsetHeight, R.offsetHeight
    );
    L.style.minHeight = h + 'px';
    R.style.minHeight = h + 'px';
  }

  /* 4.4 Recalc khi quay về từ templates (bfcache) hoặc tab trở lại visible */
  function recalcOnReturn() {
    document.querySelectorAll('.mm-track').forEach((track) => {
      const idx = Number(track.dataset.index || 0);
      track.style.transition = 'none';
      track.style.transform  = `translateX(-${idx * 100}%)`;
      // force reflow để browser áp dụng transform ngay
      void track.offsetHeight;
      track.style.transition = '';
    });
    syncHeights();
  }

  // Khi tải xong / đổi kích thước
  window.addEventListener('load',  syncHeights);
  window.addEventListener('resize', syncHeights);

  // Khi back/forward dùng bfcache
  window.addEventListener('pageshow', (e) => {
    if (e.persisted) recalcOnReturn();
  });

  // Khi tab quay lại visible
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'visible') recalcOnReturn();
  });

  // Khởi tạo 2 carousel
  createCarousel({
    trackId: 'mmTrack',
    viewportId: 'mmViewport',
    dotsId: 'mmDots',
    prevId: 'mmPrev',
    nextId: 'mmNext',
    auto: 4000
  });
  createCarousel({
    trackId: 'mmTrackFb',
    viewportId: 'mmViewportFb',
    dotsId: 'mmDotsFb',
    prevId: 'mmPrevFb',
    nextId: 'mmNextFb',
    auto: 5000
  });
})();
