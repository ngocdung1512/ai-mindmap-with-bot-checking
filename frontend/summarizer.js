(function(){
  const tabs = document.getElementById('tabs');
  const len = document.getElementById('len');
  const file = document.getElementById('file');
  const summarizeBtn = document.getElementById('summarize');
  const inputEl = document.getElementById('in');
  const outEl = document.getElementById('out');
  const statsEl = document.getElementById('stats');
  const clearBtn = document.getElementById('clear');
  const copyBtn = document.getElementById('copy');
  const downloadBtn = document.getElementById('download');

  let mode = 'paragraph';

  tabs.addEventListener('click', (e) => {
    const b = e.target.closest('button[data-mode]');
    if (!b) return;
    mode = b.dataset.mode;
    tabs.querySelectorAll('button').forEach(x=>x.classList.remove('active'));
    b.classList.add('active');
  });

  inputEl.addEventListener('input', () => updateStats());
  function updateStats(){
    const text = inputEl.value.trim();
    const words = text ? text.split(/\s+/).length : 0;
    const sentences = text ? (text.match(/[.!?]+\s|\n/g) || []).length + (text ? 1 : 0) : 0;
    statsEl.textContent = `${sentences} sentences • ${words} words`;
  }
  updateStats();

  file.addEventListener('change', async () => {
    const f = file.files?.[0];
    if(!f) return;
    summarizeBtn.disabled = true;
    summarizeBtn.textContent = 'Uploading…';
    try{
      const fd = new FormData();
      fd.append('file', f);
      const res = await fetch(`/api/summarize/upload?mode=${mode}&length=${Number(len.value||1)}`, { method:'POST', body: fd });
      const data = await res.json();
      if(!res.ok || data.error) throw new Error(data.error || 'Upload failed');
      outEl.textContent = data.summary || '';
    }catch(err){
      outEl.textContent = 'Lỗi: ' + (err?.message || String(err));
    }finally{
      summarizeBtn.disabled = false;
      summarizeBtn.textContent = 'Summarize';
    }
  });

  summarizeBtn.addEventListener('click', async () => {
    const text = inputEl.value.trim();
    if(!text) return;
    summarizeBtn.disabled = true;
    summarizeBtn.textContent = 'Summarizing…';
    outEl.textContent = '';
    try{
      const res = await fetch('/api/summarize',{
        method:'POST',
        headers:{'Content-Type':'application/json'},
        body: JSON.stringify({ text, mode, length: Number(len.value||1) })
      });
      const data = await res.json();
      if(!res.ok || data.error) throw new Error(data.error || 'Request failed');
      outEl.textContent = data.summary || '';
    }catch(err){
      outEl.textContent = 'Lỗi: ' + (err?.message || String(err));
    }finally{
      summarizeBtn.disabled = false;
      summarizeBtn.textContent = 'Summarize';
    }
  });

  clearBtn.addEventListener('click', ()=>{ inputEl.value=''; outEl.textContent=''; updateStats(); });
  copyBtn.addEventListener('click', async ()=>{ const t = outEl.textContent || ''; if(!t) return; try{ await navigator.clipboard.writeText(t);}catch{} });
  downloadBtn.addEventListener('click', ()=>{
    const text = outEl.textContent || '';
    const blob = new Blob([text], {type:'text/plain;charset=utf-8'});
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url; a.download = 'summary.txt'; document.body.appendChild(a); a.click(); URL.revokeObjectURL(url); a.remove();
  });
})();


