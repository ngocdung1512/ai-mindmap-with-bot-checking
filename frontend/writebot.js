// WriteBot - Unified AI Writing Assistant
(function() {
  // DOM elements
  const toolTabs = document.getElementById('toolTabs');
  const modeTabs = document.getElementById('modeTabs');
  const sliderContainer = document.getElementById('sliderContainer');
  const synonymsSlider = document.getElementById('synonymsSlider');
  const languageSelect = document.getElementById('languageSelect');
  const languageControls = document.getElementById('languageControls');
  const sourceLanguage = document.getElementById('sourceLanguage');
  const targetLanguage = document.getElementById('targetLanguage');
  const actionBtn = document.getElementById('actionBtn');
  const inputText = document.getElementById('inputText');
  const outputText = document.getElementById('outputText');
  const inputStats = document.getElementById('inputStats');
  const inputTitle = document.getElementById('inputTitle');
  const outputTitle = document.getElementById('outputTitle');
  const clearBtn = document.getElementById('clearBtn');
  const copyBtn = document.getElementById('copyBtn');
  const downloadBtn = document.getElementById('downloadBtn');
  const loadingIndicator = document.getElementById('loadingIndicator');

  // State management
  let currentTool = 'paraphrase';
  let currentMode = 'standard';
  let currentLength = 1;
  
  // Store modes for each tool
  const toolModes = {
    paraphrase: 'standard',
    summarize: 'paragraph', 
    translate: 'neutral'
  };

  // Tool configurations
  const toolConfigs = {
    paraphrase: {
      title: 'Viết lại',
      inputTitle: 'Nhập văn bản',
      outputTitle: 'Kết quả',
      buttonText: 'Viết lại',
      modes: [
        { value: 'standard', label: 'Chuẩn' },
        { value: 'fluency', label: 'Trôi chảy' },
        { value: 'formal', label: 'Trang trọng' },
        { value: 'academic', label: 'Học thuật' },
        { value: 'simple', label: 'Đơn giản' },
        { value: 'creative', label: 'Sáng tạo' },
        { value: 'expand', label: 'Mở rộng' },
        { value: 'shorten', label: 'Rút gọn' }
      ],
      showSlider: true,
      sliderLabel: 'Từ đồng nghĩa',
      sliderMin: 0,
      sliderMax: 4,
      sliderValue: 2
    },
    summarize: {
      title: 'Tóm tắt',
      inputTitle: 'Nhập văn bản',
      outputTitle: 'Kết quả',
      buttonText: 'Tóm tắt',
      modes: [
        { value: 'paragraph', label: 'Đoạn văn' },
        { value: 'bullets', label: 'Gạch đầu dòng' },
        { value: 'custom', label: 'Tùy chỉnh' }
      ],
      showSlider: true,
      sliderLabel: 'Độ dài tóm tắt',
      sliderMin: 0,
      sliderMax: 2,
      sliderValue: 1
    },
    translate: {
      title: 'Dịch',
      inputTitle: 'Nhập văn bản',
      outputTitle: 'Kết quả',
      buttonText: 'Dịch',
      modes: [
        { value: 'neutral', label: 'Trung tính' },
        { value: 'formal', label: 'Trang trọng' },
        { value: 'casual', label: 'Thân mật' }
      ],
      showSlider: false,
      showLanguageSelect: false,
      showLanguageControls: true
    }
  };

  // Initialize the application
  function init() {
    setupEventListeners();
    updateUI();
    updateStats();
  }

  // Setup all event listeners
  function setupEventListeners() {
    // Tool tab switching
    toolTabs.addEventListener('click', (e) => {
      const btn = e.target.closest('button[data-tool]');
      if (!btn) return;
      
      // Save current mode for current tool
      toolModes[currentTool] = currentMode;
      
      // Remove active class from all tool tabs first
      toolTabs.querySelectorAll('button').forEach(b => b.classList.remove('active'));
      
      // Set new current tool and add active class
      currentTool = btn.dataset.tool;
      btn.classList.add('active');
      
      // Restore mode for new tool
      currentMode = toolModes[currentTool];
      
      updateUI();
    });

    // Mode tab switching
    modeTabs.addEventListener('click', (e) => {
      const btn = e.target.closest('button[data-mode]');
      if (!btn || btn.dataset.tool !== currentTool) return;
      
      // Remove active class from all mode tabs first
      modeTabs.querySelectorAll('button').forEach(b => b.classList.remove('active'));
      
      // Set new current mode and add active class
      currentMode = btn.dataset.mode;
      toolModes[currentTool] = currentMode; // Save to state
      btn.classList.add('active');
    });

    // Slider change
    synonymsSlider.addEventListener('input', () => {
      currentLength = parseInt(synonymsSlider.value);
    });

    // Action button
    actionBtn.addEventListener('click', handleAction);

    // Clear button
    clearBtn.addEventListener('click', () => {
      inputText.value = '';
      outputText.textContent = '';
      updateStats();
    });

    // Copy button
    copyBtn.addEventListener('click', async () => {
      const text = outputText.textContent || '';
      if (!text) return;
      try {
        await navigator.clipboard.writeText(text);
        // Show feedback
        const originalText = copyBtn.textContent;
        copyBtn.textContent = 'Đã sao chép!';
        setTimeout(() => {
          copyBtn.textContent = originalText;
        }, 1000);
      } catch (err) {
        console.error('Failed to copy text:', err);
      }
    });

    // Download button
    downloadBtn.addEventListener('click', () => {
      const text = outputText.textContent || '';
      if (!text) return;
      
      const blob = new Blob([text], { type: 'text/plain;charset=utf-8' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${currentTool}.txt`;
      document.body.appendChild(a);
      a.click();
      URL.revokeObjectURL(url);
      a.remove();
    });

    // Input text change for stats
    inputText.addEventListener('input', updateStats);
  }

  // Update UI based on current tool
  function updateUI() {
    const config = toolConfigs[currentTool];
    
    // Update titles
    inputTitle.textContent = config.inputTitle;
    outputTitle.textContent = config.outputTitle;
    actionBtn.textContent = config.buttonText;

    // Update tool tabs
    toolTabs.querySelectorAll('button').forEach(btn => {
      btn.classList.remove('active');
      if (btn.dataset.tool === currentTool) {
        btn.classList.add('active');
      }
    });

    // Update mode tabs
    updateModeTabs();

    // Update slider visibility and configuration
    if (config.showSlider) {
      sliderContainer.style.display = 'flex';
      const sliderLabel = sliderContainer.querySelector('span');
      sliderLabel.textContent = config.sliderLabel;
      synonymsSlider.min = config.sliderMin;
      synonymsSlider.max = config.sliderMax;
      synonymsSlider.value = config.sliderValue;
      currentLength = config.sliderValue;
    } else {
      sliderContainer.style.display = 'none';
    }

    // Update language select visibility
    if (config.showLanguageSelect) {
      languageSelect.style.display = 'block';
    } else {
      languageSelect.style.display = 'none';
    }

    // Update language controls visibility (for translate)
    if (config.showLanguageControls) {
      languageControls.style.display = 'flex';
    } else {
      languageControls.style.display = 'none';
    }

    // Don't reset mode - keep current mode for this tool
  }

  // Update mode tabs based on current tool
  function updateModeTabs() {
    const config = toolConfigs[currentTool];
    
    // Hide all mode tabs first
    modeTabs.querySelectorAll('button').forEach(btn => {
      btn.style.display = 'none';
      btn.classList.remove('active');
    });

    // Show and configure relevant mode tabs
    config.modes.forEach((mode, index) => {
      const btn = modeTabs.querySelector(`button[data-mode="${mode.value}"][data-tool="${currentTool}"]`);
      if (btn) {
        btn.style.display = 'block';
        btn.textContent = mode.label;
        // Only set active for the current mode
        if (btn.dataset.mode === currentMode) {
          btn.classList.add('active');
        }
      }
    });
  }

  // Update input statistics
  function updateStats() {
    const text = inputText.value.trim();
    const words = text ? text.split(/\s+/).length : 0;
    const sentences = text ? (text.match(/[.!?]+\s|\n/g) || []).length + (text ? 1 : 0) : 0;
    inputStats.textContent = `${sentences} câu • ${words} từ`;
  }

  // Handle main action (paraphrase, summarize, or translate)
  async function handleAction() {
    const text = inputText.value.trim();
    if (!text) return;

    // Save current scroll position
    const scrollY = window.scrollY;

    // Show loading state
    actionBtn.disabled = true;
    actionBtn.textContent = 'Đang xử lý…';
    outputText.textContent = '';
    loadingIndicator.style.display = 'flex';

    try {
      let response;
      
      switch (currentTool) {
        case 'paraphrase':
          response = await fetch('/api/paraphrase', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              text,
              mode: currentMode,
              level: currentLength,
              language: languageSelect.value
            })
          });
          break;
          
        case 'summarize':
          response = await fetch('/api/summarize', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              text,
              mode: currentMode,
              length: currentLength
            })
          });
          break;
          
        case 'translate':
          response = await fetch('/api/translate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              text,
              source: sourceLanguage.value,
              target: targetLanguage.value,
              tone: currentMode
            })
          });
          break;
          
        default:
          throw new Error('Unknown tool');
      }

      const data = await response.json();
      
      if (!response.ok || data.error) {
        throw new Error(data.error || 'Request failed');
      }

      // Display result
      const result = data.result || data.summary || '';
      outputText.textContent = result;
      
    } catch (err) {
      outputText.textContent = 'Lỗi: ' + (err?.message || String(err));
    } finally {
      // Hide loading state
      actionBtn.disabled = false;
      actionBtn.textContent = toolConfigs[currentTool].buttonText;
      loadingIndicator.style.display = 'none';
      
      // Restore scroll position
      window.scrollTo(0, scrollY);
    }
  }

  // Initialize when DOM is loaded
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
