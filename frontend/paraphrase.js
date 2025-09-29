// Paraphrase page interactions
(function () {
  const inputEl = document.getElementById('input');
  const outputEl = document.getElementById('output');
  const rephraseBtn = document.getElementById('rephrase');
  const clearBtn = document.getElementById('clear');
  const copyBtn = document.getElementById('copy');
  const exportBtn = document.getElementById('export');
  const modesEl = document.getElementById('modes');
  const synonymsEl = document.getElementById('synonyms');
  const languageEl = document.getElementById('language');

  let currentMode = 'standard';

  modesEl.addEventListener('click', (e) => {
    const btn = e.target.closest('button[data-mode]');
    if (!btn) return;
    currentMode = btn.dataset.mode;
    modesEl.querySelectorAll('button').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
  });

  clearBtn.addEventListener('click', () => {
    inputEl.value = '';
    outputEl.textContent = '';
  });

  copyBtn.addEventListener('click', async () => {
    const text = outputEl.textContent || '';
    if (!text) return;
    try { await navigator.clipboard.writeText(text); } catch {}
  });

  exportBtn.addEventListener('click', () => {
    const text = outputEl.textContent || '';
    const blob = new Blob([text], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'paraphrase.txt';
    document.body.appendChild(a);
    a.click();
    URL.revokeObjectURL(url);
    a.remove();
  });

  rephraseBtn.addEventListener('click', async () => {
    const text = inputEl.value.trim();
    if (!text) return;
    rephraseBtn.disabled = true;
    rephraseBtn.textContent = 'Processing…';
    outputEl.textContent = '';
    try {
      const res = await fetch('/api/paraphrase', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          text,
          mode: currentMode,
          level: Number(synonymsEl.value || 2),
          language: languageEl.value
        })
      });
      const data = await res.json();
      if (!res.ok || data.error) throw new Error(data.error || 'Request failed');
      outputEl.textContent = data.result || '';
    } catch (err) {
      outputEl.textContent = 'Lỗi: ' + (err?.message || String(err));
    } finally {
      rephraseBtn.disabled = false;
      rephraseBtn.textContent = 'Paraphrase';
    }
  });
})();


