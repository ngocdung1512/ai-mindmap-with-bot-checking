/* =========================
 * Templates Page Logic (multi-layout preview + editor redirect)
 * ========================= */

/** Label cho từng category */
const PRETTY = {
  education: "Education",
  engineering: "Engineering",
  product: "Product",
  sales: "Sales",
  operations: "Operations",
};

/** Danh sách category ở sidebar */
const CATS = ["education", "engineering", "product", "sales", "operations"];

/** State */
let activeCat = "education";
let searchText = "";
let store = {}; // { cat: { items: Template[], error: string|null } }

/** Helpers */
const $ = (s) => document.querySelector(s);
const bust = () => `t=${Date.now()}`;

/** Chuẩn hóa URL tĩnh qua /static */
const staticUrl = (p = "") =>
  `/static/${p.replace(/^\/?static\//, "").replace(/^\/+/, "")}`;

/** URL tới index.json theo category */
const indexUrl = (cat) =>
  `${staticUrl(`assets/templates/${encodeURIComponent(cat)}/index.json`)}?${bust()}`;

/** ---- Quan trọng: Chuẩn hoá URL JSON template về /static/assets/templates/ ---- */
const TPL_BASE = "/static/assets/templates/";
function fixTplUrl(u = "", base = location.origin) {
  if (!u) return "";
  try {
    // ép thành URL tuyệt đối dựa trên base
    const abs = new URL(u, base); // có thể là http://127... hoặc /static/... hoặc relative
    let path = abs.pathname;

    // 1) Nếu thiếu 'assets' (ví dụ /static/templates/...), chèn vào
    if (path.startsWith("/static/templates/")) {
      path = path.replace("/static/templates/", "/static/assets/templates/");
    }

    // 2) Nếu là /static/assets/<cat>/file.json (thiếu 'templates/'), chèn vào
    //    (regex: /static/assets/ mà sau đó KHÔNG phải 'templates/')
    path = path.replace(/^\/static\/assets\/(?!templates\/)/, "/static/assets/templates/");

    // 3) Nếu là relative (do base chứa index.json), lúc này path đã nằm đúng thư mục rồi.

    // 4) Đảm bảo luôn bắt đầu bằng /static/assets/templates/
    if (!path.startsWith("/static/assets/templates/")) {
      // Xử lý fallback: lấy phần cuối cùng file và gắn vào TPL_BASE
      const file = path.split("/").pop();
      path = TPL_BASE + file.replace(/^\/+/, "");
    }

    abs.pathname = path;
    return abs.toString(); // giữ nguyên origin hiện tại
  } catch {
    // Fallback thô: nối vào TPL_BASE
    return `${location.origin}${TPL_BASE}${u.replace(/^\/+/, "")}`;
  }
}

/** Chuẩn hóa item từ index.json -> object tuyệt đối (abs URL) */
function normalizeItems(cat, rawList, baseUrl) {
  const list = Array.isArray(rawList?.items) ? rawList.items : (rawList || []);
  return list.map((it, i) => {
    const id = it.id || `${cat}-${i + 1}`;
    const name = it.title || `${PRETTY[cat]} Template #${i + 1}`;
    const toAbs = (u) => {
      if (!u) return "";
      try { return new URL(u, baseUrl).toString(); } catch { return ""; }
    };
    const thumbAbs   = toAbs(it.thumb || "");
    const previewAbs = toAbs(it.preview || "");
    // JSON có thể bị thiếu 'assets' -> fixTplUrl để đảm bảo đúng
    const jsonAbsRaw = toAbs(it.json || "");
    const jsonAbs    = fixTplUrl(jsonAbsRaw, baseUrl);

    // Nền: ưu tiên it.bg, nếu không có thì dùng thumbnail
    const bgAbsRaw   = it.bg ? toAbs(it.bg) : (thumbAbs || "");
    const bgAbs      = bgAbsRaw; // ảnh nền không cần ép 'assets'

    const defaultLayout = (it.defaultLayout || "classic").toLowerCase();

    return {
      id,
      category: cat,
      name,
      thumbUrl:   thumbAbs,
      previewUrl: previewAbs,
      jsonUrl:    jsonAbs,  // ★ luôn đúng /static/assets/templates/...
      bgUrl:      bgAbs,
      defaultLayout,
    };
  });
}

/** Tải index.json (cache cục bộ) */
async function ensureCat(cat) {
  if (store[cat]) return store[cat];
  try {
    const idxUrl = indexUrl(cat);
    const base   = new URL(idxUrl, window.location.origin).toString();
    const res    = await fetch(idxUrl, { cache: "no-store" });
    if (!res.ok) throw new Error(`index fetch failed: ${idxUrl}`);
    const data   = await res.json();
    const items  = normalizeItems(cat, data, base);
    store[cat]   = { items, error: null };
  } catch (e) {
    console.warn("ensureCat error:", e);
    store[cat] = { items: [], error: "không tải được index.json" };
  }
  return store[cat];
}

/* ============== Sidebar ============== */
function renderSidebar() {
  const wrap = $("#tpl-cats");
  wrap.innerHTML = CATS.map((c) => {
    const active = c === activeCat ? "active" : "";
    return `<button class="tpl__cat ${active}" data-cat="${c}">${PRETTY[c]}</button>`;
  }).join("");

  wrap.onclick = async (e) => {
    const btn = e.target.closest("button[data-cat]");
    if (!btn) return;
    activeCat = btn.dataset.cat;
    renderSidebar();
    await renderGrid();
  };
}

/* ============== Grid ============== */
function filterBySearch(items) {
  if (!searchText) return items;
  const q = (searchText || "").toLowerCase();
  return items.filter((t) => (t.name || "").toLowerCase().includes(q));
}

/** Preload ảnh → {ok:true,src} hoặc {ok:false} */
function preload(src) {
  return new Promise((resolve) => {
    if (!src) return resolve({ ok: false });
    const img = new Image();
    img.onload = () => resolve({ ok: true, src });
    img.onerror = () => resolve({ ok: false });
    img.src = src + (src.includes("?") ? "&" : "?") + bust();
  });
}

/** Gắn visual cho card */
async function setCardVisual(canvasEl, item) {
  // dọn sạch
  canvasEl.textContent = "";
  canvasEl.removeAttribute("style");
  canvasEl.classList.remove("has-bg");

  let hasBg = false;

  // 1) Nền thumb (nếu có)
  const th = await preload(item.thumbUrl);
  if (th.ok) {
    const u = item.thumbUrl + (item.thumbUrl.includes("?") ? "&" : "?") + bust();
    canvasEl.style.background = `#fff url("${u}") center/cover no-repeat`;
    canvasEl.classList.add("has-bg");
    hasBg = true;
  } else {
    canvasEl.style.background = "#fff";
  }

  // 2) Ảnh preview phủ lên (nếu có)
  const pv = await preload(item.previewUrl);
  if (pv.ok) {
    const u = item.previewUrl + (item.previewUrl.includes("?") ? "&" : "?") + bust();
    const img = document.createElement("img");
    img.src = u;
    img.alt = `${item.name} preview`;
    img.loading = "lazy";
    img.style.width = "100%";
    img.style.height = "100%";
    img.style.objectFit = "contain";
    img.style.display = "block";
    canvasEl.appendChild(img);
    return;
  }

  // 3) Không có preview -> dùng preview.html (mini iframe)
  const mini = document.createElement("iframe");
  mini.setAttribute("title", `${item.name} preview`);
  mini.loading = "lazy";
  mini.referrerPolicy = "no-referrer";
  mini.style.width = "100%";
  mini.style.height = "100%";
  mini.style.border = "0";
  const src = `/static/preview.html?` + new URLSearchParams({
    layout: item.defaultLayout || "classic",
    json: item.jsonUrl || "",  // đã được fixTplUrl
    bg: item.bgUrl || ""
  }).toString();
  mini.src = src;
  canvasEl.appendChild(mini);

  if (!hasBg) canvasEl.style.background = "#fff";
}

async function renderGrid() {
  const grid  = $("#tpl-grid");
  const empty = $("#tpl-empty");
  grid.innerHTML = `<div class="tpl__loading">Đang tải...</div>`;

  const { items, error } = await ensureCat(activeCat);

  if (error) {
    $(".tpl__title").textContent = `${PRETTY[activeCat]} (không tải được index.json)`;
    grid.innerHTML = "";
    empty.style.display = "block";
    empty.textContent = "Không có template phù hợp.";
    return;
  } else {
    $(".tpl__title").textContent = `${PRETTY[activeCat]} Templates`;
  }

  const data = filterBySearch(items);
  if (!data.length) {
    grid.innerHTML = "";
    empty.style.display = "block";
    empty.textContent = "Không có template phù hợp.";
    return;
  }
  empty.style.display = "none";

  // Khởi tạo card
  grid.innerHTML = data.map((t) => `
    <div class="tpl__card" data-id="${t.id}">
      <div class="tpl__thumb">
        <div class="thumb-canvas" id="prev-${t.id}"></div>
      </div>
      <div class="tpl__meta">
        <div class="tpl__name">${t.name}</div>
        <div class="tpl__hint">Nhấp để xem trước & dùng.</div>
      </div>
    </div>
  `).join("");

  // Gán visual cho từng card
  data.forEach((t) => {
    const el = document.getElementById(`prev-${t.id}`);
    if (el) setCardVisual(el, t);
  });

  // Mở overlay khi click card
  grid.onclick = (e) => {
    const card = e.target.closest(".tpl__card");
    if (!card) return;
    const id = card.dataset.id;
    const item = (store[activeCat]?.items || []).find((x) => x.id === id);
    if (item) openOverlay(item);
  };
}

/* ============== Overlay Preview ============== */

function openOverlay(item) {
  $("#ed-title").textContent = item.name;
  $("#tpl-editor").style.display = "flex";
  $("#tpl-editor").setAttribute("aria-hidden", "false");

  const frameWrap = $("#editor-canvas-frame");
  frameWrap.innerHTML = "";

  // preview trong overlay (giữ layout theo item hoặc classic nếu không có)
  const url = `/static/preview.html?` + new URLSearchParams({
    layout: item.defaultLayout || "classic",
    json: item.jsonUrl || "",   // đã fixTplUrl
    bg: item.bgUrl || ""
  }).toString();

  const iframe = document.createElement("iframe");
  iframe.title = `${item.name} preview`;
  iframe.src = url;
  iframe.style.width = "100%";
  iframe.style.height = "100%";
  iframe.style.border = "0";
  iframe.referrerPolicy = "no-referrer";
  frameWrap.appendChild(iframe);

  // ✅ Sử dụng -> luôn mở editor với layout = classic
  $("#ed-use").onclick = () => {
    const q = new URLSearchParams({
      tpl: fixTplUrl(item.jsonUrl || ""),  // ★ đảm bảo đúng thư mục templates
      bg: item.bgUrl || "",
      layout: "classic",
      title: item.name || ""
    });
    window.location.href = `/static/editor.html?${q.toString()}`;
  };

  // next/prev trong overlay
  $("#ed-bg-prev").onclick = () => stepItem(-1, item.id);
  $("#ed-bg-next").onclick = () => stepItem(1, item.id);
}

function closeOverlay() {
  $("#tpl-editor").style.display = "none";
  $("#tpl-editor").setAttribute("aria-hidden", "true");
  $("#editor-canvas-frame").innerHTML = "";
}

function stepItem(dir, currentId) {
  const list = store[activeCat]?.items || [];
  if (!list.length) return;
  const idx = Math.max(0, list.findIndex((x) => x.id === currentId));
  const next = list[(idx + dir + list.length) % list.length];
  if (next) openOverlay(next);
}

/* ============== Init ============== */
function initEvents() {
  $("#ed-close").onclick = closeOverlay;
  $("#tpl-editor").addEventListener("click", (e) => {
    if (e.target.id === "tpl-editor") closeOverlay();
  });
  $("#tpl-search").addEventListener("input", (e) => {
    searchText = (e.target.value || "").trim();
    renderGrid();
  });
}

async function init() {
  renderSidebar();
  initEvents();
  await renderGrid();
}

document.addEventListener("DOMContentLoaded", init);
