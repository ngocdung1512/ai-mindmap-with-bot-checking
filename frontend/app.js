// ===== Khởi tạo biến toàn cục =====
window.currentMindmap = null;
window.themes = ["creately", "primary", "greensea", "nephrite", "wisteria", "asphalt"];
window.currentThemeIndex = 0;
window.isSplitLayout = false;

let lastExtractedText = null;
let lastFileFormat = null;

document.addEventListener("DOMContentLoaded", () => {
  lucide.createIcons();

  const sidebar = document.querySelector(".sidebar");
  const toggleBtn = document.getElementById("sidebarToggle");
  toggleBtn?.addEventListener("click", () => sidebar.classList.toggle("collapsed"));

  document.querySelectorAll(".sidebar-section li svg").forEach(svg => {
    svg.setAttribute("stroke", "currentColor");
    svg.setAttribute("fill", "none");
    svg.style.color = "inherit";
  });

  document.querySelectorAll(".sidebar-section li").forEach(item => {
    item.addEventListener("click", () => {
      const format = item.classList[0];
      
      // Handle WriteBot navigation
      if (format === 'writebot') {
        window.location.href = '/writebot';
        return;
      }
      
      openInputForm(format);

      // Ẩn nút "MindMap Vạn Năng" nếu người dùng chọn định dạng khác
      const askBtn = document.getElementById("openAskModalBtn");
      if (askBtn) askBtn.style.display = "none";
    });
  });

  document.getElementById("changeThemeBtn")?.addEventListener("click", window.changeTheme);
  document.getElementById("zoomInBtn")?.addEventListener("click", window.zoomIn);
  document.getElementById("zoomOutBtn")?.addEventListener("click", window.zoomOut);
  document.getElementById("zoomFitBtn")?.addEventListener("click", window.zoomFit);
  document.getElementById("zoomResetBtn")?.addEventListener("click", window.zoomReset);
  document.getElementById("switchLayoutBtn")?.addEventListener("click", window.switchLayout);
  document.getElementById("exportMindmapBtn")?.addEventListener("click", window.exportMindmap);

  document.getElementById("chat-toggle")?.addEventListener("click", () => {
    const widget = document.getElementById("chat-widget");
    const input = document.getElementById("chat-input");

    const shouldShow = widget.style.display === "none";
    widget.style.display = shouldShow ? "flex" : "none";

    // ✅ Nếu hiện widget => focus ô nhập chat
    if (shouldShow && input) {
      setTimeout(() => input.focus(), 100);  // Delay nhẹ để DOM render xong
    }
  });

  document.getElementById("chat-input")?.addEventListener("keypress", function (e) {
    if (e.key === "Enter") {
      e.preventDefault();
      sendChat();
    }
  });

  setBackgroundImage(document.getElementById("mindmapContainer"));

  // Sự kiện cho nút MindMap Vạn Năng trên toolbar
  const openAskModalBtn = document.getElementById("openAskModalBtn");
  if (openAskModalBtn) {
    openAskModalBtn.addEventListener("click", () => {
      const askModal = document.getElementById("ask-modal");
      const askModalInput = document.getElementById("ask-modal-input");
      askModal.style.display = "flex";
      askModalInput.value = "";
      askModalInput.focus();
      askModal.setAttribute("data-from-toolbar", "true");
    });
  }

  // Sự kiện cho nút "Gì Cũng MindMap"
  const askBtn = document.getElementById("ask-anything-btn");
  const askModal = document.getElementById("ask-modal");
  const askModalClose = document.getElementById("ask-modal-close");
  const askModalSend = document.getElementById("ask-modal-send");
  const askModalInput = document.getElementById("ask-modal-input");

  if (askBtn && askModal && askModalClose && askModalSend && askModalInput) {
    askBtn.addEventListener("click", () => {
      askModal.style.display = "flex";
      askModalInput.value = "";
      askModalInput.focus();
      askModal.removeAttribute("data-from-toolbar");  // 👈 NEW
    });

    askModalClose.addEventListener("click", () => {
      askModal.style.display = "none";
    });

    askModalSend.addEventListener("click", async () => {
      const userInput = askModalInput.value.trim();
      if (!userInput) {
        alert("Vui lòng nhập chủ đề hoặc câu hỏi!");
        return;
      }

      const searchOnWeb = document.getElementById("ask-modal-search-web")?.checked || false;

      // ✅ Hiện loading riêng cho modal
      showLoading("ask-modal-loading");
      askModalSend.disabled = true;
      askModalInput.disabled = true;

      try {
        let res, data;

        // 🧠 Nếu mở từ toolbar và đã extract text → gọi API subtopic
        if (askModal.getAttribute("data-from-toolbar") === "true" && lastExtractedText) {
          res = await fetch('/api/mindmap/subtopic', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              text: lastExtractedText,
              prompt: userInput,
              format: lastFileFormat,
              search_on_web: searchOnWeb
            })
          });
        } else {
          // ✍️ Nếu mở từ ngoài → gọi API ask
          res = await fetch('/api/mindmap/ask', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              prompt: userInput,
              search_on_web: searchOnWeb
            })
          });
        }

        data = await res.json();

        hideLoading("ask-modal-loading");
        askModalSend.disabled = false;
        askModalInput.disabled = false;
        askModal.style.display = "none";

        // ⚠️ Nếu lỗi từ backend (400, 500)
        if (!res.ok) {
          // 👇 Fallback nếu thiếu nội dung từ tài liệu và chưa bật tìm web
          if (
            askModal.getAttribute("data-from-toolbar") === "true" &&
            data.detail?.toLowerCase().includes("không đủ thông tin") &&
            !searchOnWeb
          ) {
            const confirmFallback = confirm("Không đủ nội dung từ tài liệu. Bạn có muốn tìm thêm thông tin trên Internet để tạo sơ đồ không?");
            if (confirmFallback) {
              document.getElementById("ask-modal-search-web").checked = true;
              askModalSend.click();
              return;
            } else {
              return alert("Không thể tạo sơ đồ từ nội dung hiện tại.");
            }
          }

          alert(data.detail || "Lỗi khi tạo mindmap!");
          return;
        }

        // ✅ Nếu phản hồi OK thì vẽ sơ đồ
        renderMindmap(data);

        // 👇 Nếu GPT trả về sai định dạng JSON → fallback hỏi tiếp
        if (
          data.children?.[0]?.text?.includes("GPT trả về sai định dạng JSON") &&
          !searchOnWeb &&
          askModal.getAttribute("data-from-toolbar") === "true"
        ) {
          const confirmFallback = confirm("GPT không tạo được sơ đồ do thiếu dữ liệu. Bạn có muốn tìm thêm thông tin trên Internet để tạo sơ đồ không?");
          if (confirmFallback) {
            document.getElementById("ask-modal-search-web").checked = true;
            askModalSend.click();
            return;
          } else {
            return alert("Không thể tạo sơ đồ từ dữ liệu hiện tại.");
          }
        }

      } catch (err) {
        hideLoading("ask-modal-loading");
        askModalSend.disabled = false;
        askModalInput.disabled = false;
        alert("Lỗi mạng hoặc backend.");
      }
    });

    // Thêm sự kiện nhấn Enter trong textarea để gửi prompt và show loading
    askModalInput.addEventListener("keydown", function(e) {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        askModalSend.click();
      }
    });

    // Đóng modal khi bấm ra ngoài
    askModal.addEventListener("click", (e) => {
      if (e.target === askModal) askModal.style.display = "none";
    });
  }
});


function setBackgroundImage(container) {
  container.style.backgroundImage = "url('/static/assets/images/mindmap.png')";
  container.style.backgroundSize = "cover";
  container.style.backgroundRepeat = "no-repeat";
  container.style.backgroundPosition = "center";
}

function clearBackgroundImage(container) {
  container.style.backgroundImage = "none";
  container.style.backgroundColor = "#fff";
}

function openInputForm(format) {
  const container = document.getElementById("mindmapContainer");
  container.innerHTML = "";
  setBackgroundImage(container);
  currentMindmap = null;

  let formHTML = "";

  if (["pdf", "doc", "text", "ppt", "excel", "csv", "markdown", "audio", "image", "video"].includes(format)) {
    formHTML = `
      <div class="upload-box">
        <div class="upload-icon"><i data-lucide="upload-cloud"></i></div>
        <p class="upload-text">Tải lên tệp ${format.toUpperCase()}</p>
        <input type="file" id="uploadFile" accept="${getAcceptMime(format)}" />
        <button class="create-button" id="uploadBtn">Create</button>
        <div id="loading" class="loading-circle" style="display:none;"></div>
      </div>`;
  } else if (["youtube", "web"].includes(format)) {
    const placeholder = format === "youtube" ? "Nhập link YouTube..." : "Nhập link Website...";
    const btnId = format === "youtube" ? "youtubeBtn" : "webBtn";
    const inputId = format === "youtube" ? "youtubeUrl" : "webUrl";

    formHTML = `
      <div class="upload-box">
        <div class="upload-icon"><i data-lucide="link"></i></div>
        <p class="upload-text">${format === "youtube" ? "YouTube Video" : "Trang web cần tóm tắt"}</p>
        <div class="input-group">
          <input type="text" id="${inputId}" placeholder="${placeholder}" />
          <button class="create-button" id="${btnId}">Create</button>
        </div>
        <div id="loading" class="loading-circle" style="display:none;"></div>
      </div>`;
  } else {
    formHTML = `<p>Chức năng đang phát triển...</p>`;
  }

  container.innerHTML = formHTML;
  lucide.createIcons();

  if (format === "youtube") {
    document.getElementById("youtubeBtn").onclick = handleYoutubeUrl;
  } else if (format === "web") {
    document.getElementById("webBtn").onclick = handleWebUrl;
  } else {
    document.getElementById("uploadBtn").onclick = () => {
      const fileInput = document.getElementById("uploadFile");
      if (!fileInput.files.length) return alert("Bạn chưa chọn file!");
      const file = fileInput.files[0];
      uploadFileAndRenderMindmap(format, file);
    };
  }
}

function getAcceptMime(format) {
  const types = {
    pdf: "application/pdf",
    doc: ".doc,.docx,.txt",
    text: ".txt",
    ppt: ".ppt,.pptx",
    excel: ".xls,.xlsx",
    csv: ".csv",
    markdown: ".md",
    audio: "audio/*",
    video: "video/*",
    image: "image/*"
  };
  return types[format] || "*/*";
}

window.switchLayout = function () {
  if (!currentMindmap) return alert("Chưa có sơ đồ để chuyển layout!");
  const data = currentMindmap.get_data("node_tree");
  const children = data?.data?.children || [];

  if (isSplitLayout) {
    children.forEach(child => {
      delete child.direction;
      if (child.data) delete child.data.direction;
    });
  } else {
    children.forEach((child, i) => {
      const dir = i % 2 === 0 ? "left" : "right";
      child.direction = dir;
      if (!child.data) child.data = {};
      child.data.direction = dir;
    });
  }

  const container = document.getElementById("mindmapContainer");
  container.innerHTML = "";
  clearBackgroundImage(container);

  const newOptions = {
    container: "mindmapContainer",
    theme: themes[currentThemeIndex],
    editable: false,
    support_html: true,
    view: { hmargin: 100, vmargin: 50, line_width: 2, line_color: "#555" },
    layout: { mode: isSplitLayout ? "side" : "full" }
  };

  currentMindmap = new jsMind(newOptions);
  currentMindmap.layout.isside = (newOptions.layout.mode === "side");
  currentMindmap.show(data);
  isSplitLayout = !isSplitLayout;
};

function renderMindmap(mindmapData) {
  const container = document.getElementById("mindmapContainer");
  container.innerHTML = "";
  clearBackgroundImage(container);

  const options = {
    container: "mindmapContainer",
    theme: themes[currentThemeIndex],
    editable: false,
    support_html: true,
    view: { hmargin: 100, vmargin: 50, line_width: 2, line_color: "#555" },
    layout: { mode: "side" }  // mặc định vẽ phải
  };

  const mind = {
    meta: { name: "mindmap", author: "AI", version: "1.0" },
    format: "node_tree",
    data: buildJsMindNode(mindmapData, "root")
  };

  // Loại bỏ direction nếu đang ở mode side
  if (options.layout.mode === "side") {
    function removeDirectionRecursive(node) {
      delete node.direction;
      if (node.data) delete node.data.direction;
      if (node.children) node.children.forEach(removeDirectionRecursive);
    }
    removeDirectionRecursive(mind.data);
  }

  currentMindmap = new jsMind(options);
  currentMindmap.layout.isside = (options.layout.mode === "side");  // <-- thêm dòng này
  currentMindmap.show(mind);

  // ✅ Gán lại sự kiện cho nút "Vừa khung"
  document.getElementById("zoomFitBtn")?.addEventListener("click", window.zoomFit);
  // ✅ Hiện nút "MindMap Vạn Năng" sau khi vẽ sơ đồ thành công
  const askBtn = document.getElementById("openAskModalBtn");
  if (askBtn) askBtn.style.display = "inline-flex";
}

function buildJsMindNode(node, idPrefix, index = 1) {
  const nodeId = `${idPrefix}_${index}`;
  const jsNode = {
    id: nodeId,
    topic: node.text || node.root,
    data: {}
  };
  if (node.direction) jsNode.data.direction = node.direction;
  if (node.children?.length) {
    jsNode.children = node.children.map((child, i) =>
      buildJsMindNode(child, nodeId, i + 1)
    );
  }
  return jsNode;
}

window.changeTheme = function () {
  if (!currentMindmap) return;
  currentThemeIndex = (currentThemeIndex + 1) % themes.length;
  currentMindmap.set_theme(themes[currentThemeIndex]);
};

window.zoomIn = function () {
  if (currentMindmap) currentMindmap.view.zoomIn();
};

window.zoomOut = function () {
  if (currentMindmap) currentMindmap.view.zoomOut();
};

window.zoomReset = function () {
  if (currentMindmap) currentMindmap.view.setZoom(1);
};

window.zoomFit = function () {
  if (!currentMindmap || !currentMindmap.view) return;

  const container = document.getElementById("mindmapContainer");
  const content = currentMindmap.view.e_nodes;
  if (!container || !content) return;

  const containerRect = container.getBoundingClientRect();
  const contentRect = content.getBoundingClientRect();

  const scaleX = containerRect.width / contentRect.width;
  const scaleY = containerRect.height / contentRect.height;
  const zoom = Math.min(scaleX, scaleY) * currentMindmap.view.actualZoom;

  currentMindmap.view.setZoom(zoom);

  // Sau khi zoom, canh lại vị trí root ở giữa
  setTimeout(() => {
    currentMindmap.view._center_root?.();
  }, 100);
};

window.exportMindmap = async function () {
  if (!currentMindmap) return alert("Chưa có sơ đồ để xuất!");

  const mindData = currentMindmap.get_data("node_tree");
  const tree = mindData.data;

  function flattenTreeToText(node, level = 0) {
    let text = `${'  '.repeat(level)}• ${node.topic}\n`;
    if (node.children) {
      for (const child of node.children) {
        text += flattenTreeToText(child, level + 1);
      }
    }
    return text;
  }

  const textContent = flattenTreeToText(tree);

  const header = "MindMap\n\n";
  const blob = new Blob([header + textContent], {
    type: "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
  });

  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "mindmap.doc";
  a.click();
  URL.revokeObjectURL(url);
};

async function uploadFileAndRenderMindmap(format, file) {
  try {
    showLoading();
    const formData = new FormData();
    formData.append("file", file);
    const res = await fetch(`/api/mindmap/upload/${format}`, {
      method: "POST",
      body: formData
    });
    const data = await res.json();
    hideLoading();
    if (!res.ok) return alert(data.detail || "Lỗi khi tạo sơ đồ");
    if (data.root && data.children) {
      isSplitLayout = false;
      renderMindmap(data);

      // ✅ Gán lại nội dung đã extract để dùng cho MindMap Vạn Năng
      lastExtractedText = data.transcript || data.text || null;
      lastFileFormat = format;
    } else {
      alert("Không có dữ liệu sơ đồ để hiển thị.");
    }
  } catch (err) {
    hideLoading();
    alert("Lỗi mạng hoặc backend.");
    console.error(err);
  }
}

async function handleYoutubeUrl() {
  const url = document.getElementById("youtubeUrl").value.trim();
  if (!url) return alert("Bạn chưa nhập link!");
  try {
    showLoading();
    const res = await fetch(`/api/mindmap/url/youtube`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url })
    });
    const data = await res.json();
    hideLoading();
    if (!res.ok) return alert(data.detail || "Lỗi khi tạo sơ đồ");
    isSplitLayout = false;
    renderMindmap(data);
  } catch (err) {
    hideLoading();
    alert("Lỗi kết nối.");
  }
}

async function handleWebUrl() {
  const url = document.getElementById("webUrl").value.trim();
  if (!url) return alert("Bạn chưa nhập link!");
  try {
    showLoading();
    const res = await fetch(`/api/mindmap/url/web`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url })
    });
    const data = await res.json();
    hideLoading();
    if (!res.ok) return alert(data.detail || "Lỗi khi tạo sơ đồ");
    isSplitLayout = false;
    renderMindmap(data);
  } catch (err) {
    hideLoading();
    alert("Lỗi kết nối.");
  }
}

async function sendChat() {
  const input = document.getElementById("chat-input");
  const message = input.value.trim();
  if (!message) return;

  const chatBox = document.getElementById("chat-messages");

  // Thêm tin nhắn người dùng
  const userBubble = document.createElement("div");
  userBubble.className = "chat-message user";
  userBubble.innerText = message;
  chatBox.appendChild(userBubble);
  input.value = "";

  // Thêm hiệu ứng ba chấm typing
  const typingBubble = document.createElement("div");
  typingBubble.className = "chat-message bot typing";

  const indicator = document.createElement("div");
  indicator.className = "typing-indicator";
  indicator.innerHTML = `
    <span></span>
    <span></span>
    <span></span>
  `;
  typingBubble.appendChild(indicator);
  chatBox.appendChild(typingBubble);
  chatBox.scrollTop = chatBox.scrollHeight;

  try {
    const res = await fetch("/chatbot", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ prompt: message })
    });

    const data = await res.json();

    // Xóa typing
    chatBox.removeChild(typingBubble);

    const botBubble = document.createElement("div");
    botBubble.className = "chat-message bot";
    botBubble.innerHTML = marked.parse(data.response);
    chatBox.appendChild(botBubble);
    chatBox.scrollTop = chatBox.scrollHeight;
  } catch (error) {
    chatBox.removeChild(typingBubble);
    const errorBubble = document.createElement("div");
    errorBubble.className = "chat-message bot";
    errorBubble.innerText = "❌ Lỗi: Không thể kết nối chatbot.";
    chatBox.appendChild(errorBubble);
  }
}

function showLoading(id = "loading") {
  const loader = document.getElementById(id);
  if (loader) loader.style.display = "block";
}

function hideLoading(id = "loading") {
  const loader = document.getElementById(id);
  if (loader) loader.style.display = "none";
}

window.clearChat = function () {
  const chatBox = document.getElementById("chat-messages");
  if (chatBox) chatBox.innerHTML = "";
};
