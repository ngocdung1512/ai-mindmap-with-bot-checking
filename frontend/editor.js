// editor.js — Multi-layout mindmap (D3 + Cytoscape)
// build: 2025-08-28-02
console.log('[editor] build = 2025-08-28-02');

let currentData = null;
let currentLayout = 'classic';

let svg, gContent, gLinks, gNodes, zoom;
let cy = null;

const $  = s => document.querySelector(s);
const qs = new URLSearchParams(location.search);
const TPL_URL = qs.get('tpl')   || '';
const BG_URL  = qs.get('bg')    || '';
const TITLE_Q = qs.get('title') || '';

const normalize = s => (s||'').toLowerCase().replace(/_/g,'-');

const MM_LAYOUTS = new Set(['classic','all-left','all-right','balanced']);

function setBackground(url){ const el=$('#stage_bg'); if(el) el.style.background=url?`url("${url}") center/cover no-repeat`:''; }
function activateEngine(which){
  ['jm_canvas','svg_canvas','cy_canvas'].forEach(id=>{
    const el=document.getElementById(id); if(!el) return;
    el.classList.toggle('active', id===which);
  });
}

// ---------- helpers ----------
const deepClone = o => JSON.parse(JSON.stringify(o));
const countDesc = n => (!n?.children||!n.children.length) ? 1 : 1 + n.children.reduce((a,c)=>a+countDesc(c),0);

function arrayToTree(mind){
  const arr = Array.isArray(mind?.data) ? mind.data : [];
  if(!arr.length) return mind;
  const byId=new Map(); arr.forEach(it=>byId.set(it.id,{id:it.id,topic:it.topic,children:[]}));
  let root=null;
  arr.forEach(it=>{
    const node=byId.get(it.id);
    if(it.isroot || it.parentid==null || !byId.has(it.parentid)){ root=node; }
    else byId.get(it.parentid).children.push(node);
  });
  if(!root) root=byId.values().next().value;
  return {meta: mind.meta||{}, format:'node_tree', data: root};
}
function normalizeMindFormat(mind){
  if(mind?.format==='node_array' || Array.isArray(mind?.data)){ try { return arrayToTree(mind); } catch{} }
  return mind;
}

// text box
function drawNode(g, text){
  const maxLen=22, padX=12, padY=8;
  const words=(text||'').toString().split(/\s+/); const lines=[]; let line='';
  for(const w of words){ if((line+' '+w).trim().length>maxLen){ lines.push(line); line=w; } else line=(line?line+' ':'')+w; }
  lines.push(line);
  const t=g.append('text').attr('class','node-text').attr('text-anchor','middle')
    .attr('dominant-baseline','middle').style('font','13px sans-serif').style('fill','#111827');
  lines.forEach((l,i)=> t.append('tspan').text(l).attr('x',0).attr('dy', i?'1.2em':'0'));
  const bbox=t.node().getBBox();
  g.insert('rect','text').attr('class','node-rect')
    .attr('x',bbox.x-padX).attr('y',bbox.y-padY)
    .attr('width',bbox.width+padX*2).attr('height',bbox.height+padY*2)
    .attr('rx',8).attr('fill','#fff').attr('stroke','#2563eb').attr('stroke-width',1.2);
}

function setupSvg(){
  activateEngine('svg_canvas');
  const wrap=$('#svg_canvas'); wrap.innerHTML='';
  const W=wrap.clientWidth||1200, H=wrap.clientHeight||700;
  svg=d3.select(wrap).append('svg').attr('width',W).attr('height',H);
  gContent=svg.append('g').attr('class','content');
  gLinks  =gContent.append('g').attr('class','links');
  gNodes  =gContent.append('g').attr('class','nodes');
  zoom=d3.zoom().scaleExtent([0.3,3]).on('zoom',(ev)=> gContent.attr('transform',ev.transform));
  svg.call(zoom);
  return {W,H};
}
function fitSvg(margin=50){
  const wrap=$('#svg_canvas'), W=wrap.clientWidth, H=wrap.clientHeight;
  const box=gContent.node().getBBox();
  const dx=box.width+margin*2, dy=box.height+margin*2;
  const x=box.x-margin, y=box.y-margin;
  const scale=Math.min(W/dx, H/dy);
  const translate=[W/2 - scale*(x+box.width/2), H/2 - scale*(y+box.height/2)];
  svg.transition().duration(200).call(zoom.transform, d3.zoomIdentity.translate(translate[0],translate[1]).scale(scale));
}
const linkPath=(s,t)=>{ const curve=(t.x-s.x)*0.4; return `M${s.x},${s.y}C${s.x+curve},${s.y} ${t.x-curve},${t.y} ${t.x},${t.y}`; };

// ---------- mindmap 2 phía ----------
function decideSides(root, layout){
  const ch=(root.children||[]).slice();
  const left=new Set(), right=new Set();
  if(layout==='all-left') ch.forEach(n=>left.add(n.id));
  else if(layout==='all-right') ch.forEach(n=>right.add(n.id));
  else if(layout==='balanced'){
    const arr=ch.map(n=>({n, w:countDesc(n)})).sort((a,b)=>b.w-a.w);
    let L=0,R=0; for(const it of arr){ if(L<=R){ left.add(it.n.id); L+=it.w; } else { right.add(it.n.id); R+=it.w; } }
  } else { ch.forEach((n,i)=> (i%2?right:left).add(n.id)); }
  return {left,right};
}
function hierarchyFrom(root, filter){ const copy=deepClone(root); copy.children=(root.children||[]).filter(c=>filter.has(c.id)); return d3.hierarchy(copy,d=>d.children); }
function renderMindmapTwoSides(root, layoutName){
  const {W,H}=setupSvg();
  const depthStep=160, verticalGap=62;

  const sides=decideSides(root, layoutName);
  const leftH=hierarchyFrom(root, sides.left);
  const rightH=hierarchyFrom(root, sides.right);

  const tree=d3.tree().nodeSize([verticalGap, depthStep]).separation((a,b)=> a.parent===b.parent?1:1.2);
  tree(leftH); tree(rightH);

  const cx=W/2, cy=H/2;
  const nodes=[], links=[];
  const push=(h, dir)=>{
    h.each(d=>{
      const x=cx + dir* d.depth*depthStep;
      const y=cy + (d.x - h.x);
      nodes.push({id:d.data.id||d.data.topic, label:d.data.topic, x, y});
      if(d.parent){
        const px=cx + dir* d.parent.depth*depthStep;
        const py=cy + (d.parent.x - h.x);
        links.push({source:{x:px,y:py}, target:{x,y}});
      }
    });
  };
  push(leftH,-1); push(rightH,1);

  // draw
  const L=gLinks.selectAll('path.link').data(links);
  L.enter().append('path').attr('class','link').attr('fill','none').attr('stroke','#9ca3af').attr('stroke-width',1.2)
    .attr('d',d=>linkPath(d.source,d.target));
  L.attr('d',d=>linkPath(d.source,d.target)); L.exit().remove();

  const N=gNodes.selectAll('g.node').data(nodes, d=>d.id);
  const E=N.enter().append('g').attr('class','node').attr('transform',d=>`translate(${d.x},${d.y})`);
  E.each(function(d){ drawNode(d3.select(this), d.label); });
  N.attr('transform',d=>`translate(${d.x},${d.y})`); N.exit().remove();

  fitSvg();
}

// ---------- D3: vertical / horizontal / radial / fishbone ----------
function renderTreeVertical(root){
  const {W,H}=setupSvg();
  const g=gContent, tree=d3.tree().size([W-80, H-120]), r=d3.hierarchy(root, d=>d.children); tree(r);
  const offsetX=40, offsetY=60;
  gLinks.selectAll('path').data(r.links()).enter().append('path')
    .attr('class','link').attr('d', d3.linkVertical().x(d=>d.x+offsetX).y(d=>d.y+offsetY))
    .attr('fill','none').attr('stroke','#9ca3af').attr('stroke-width',1.2);
  const nodes=gNodes.selectAll('g').data(r.descendants()).enter().append('g')
    .attr('transform', d=>`translate(${d.x+offsetX},${d.y+offsetY})`);
  nodes.each(function(d){ drawNode(d3.select(this), d.data.topic); });
  fitSvg(60);
}
function renderTreeHorizontal(root){
  const {W,H}=setupSvg();
  const g=gContent, tree=d3.tree().size([H-80, W-160]), r=d3.hierarchy(root, d=>d.children); tree(r);
  const offsetX=120, offsetY=40;
  gLinks.selectAll('path').data(r.links()).enter().append('path')
    .attr('class','link').attr('d', d3.linkHorizontal().x(d=>d.y+offsetX).y(d=>d.x+offsetY))
    .attr('fill','none').attr('stroke','#9ca3af').attr('stroke-width',1.2);
  const nodes=gNodes.selectAll('g').data(r.descendants()).enter().append('g')
    .attr('transform', d=>`translate(${d.y+offsetX},${d.x+offsetY})`);
  nodes.each(function(d){ drawNode(d3.select(this), d.data.topic); });
  fitSvg(60);
}
function renderRadial(root){
  const {W,H}=setupSvg();
  const radius=Math.min(W,H)/2 - 40;
  const r=d3.hierarchy(root,d=>d.children);
  d3.cluster().size([2*Math.PI, radius])(r);
  const cx=W/2, cy=H/2;
  const proj=(a,rad)=>[cx + rad*Math.cos(a-Math.PI/2), cy + rad*Math.sin(a-Math.PI/2)];
  gLinks.selectAll('path').data(r.links()).enter().append('path')
    .attr('class','link')
    .attr('d', d=>{
      const s=proj(d.source.x,d.source.y), t=proj(d.target.x,d.target.y);
      return `M${s[0]},${s[1]}L${t[0]},${t[1]}`;
    })
    .attr('fill','none').attr('stroke','#9ca3af').attr('stroke-width',1.2);
  const nodes=gNodes.selectAll('g').data(r.descendants()).enter().append('g')
    .attr('transform', d=>`translate(${proj(d.x,d.y).join(',')})`);
  nodes.each(function(d){ drawNode(d3.select(this), d.data.topic); });
  fitSvg(80);
}
function renderFishbone(root){
  const {W,H}=setupSvg();
  const g=gContent, cats=(root.children||[]), cx=100, cy=H/2, spine=Math.max(600, W-200);
  g.append('line').attr('class','link').attr('x1',cx).attr('y1',cy).attr('x2',cx+spine).attr('y2',cy)
    .attr('stroke','#9ca3af').attr('stroke-width',1.2);
  drawNode(g.append('g').attr('transform',`translate(${cx+spine+60},${cy})`), root.topic||'Result');
  const angle=Math.PI/6, gap=spine/(cats.length+1);
  cats.forEach((cat,i)=>{
    const x=cx+(i+1)*gap, up=i%2===0, len=140+countDesc(cat)*6;
    const dx=Math.cos(angle)*len, dy=Math.sin(angle)*len*(up?-1:1);
    g.append('line').attr('class','link').attr('x1',x).attr('y1',cy).attr('x2',x+dx).attr('y2',cy+dy)
      .attr('stroke','#9ca3af').attr('stroke-width',1.2);
    drawNode(g.append('g').attr('transform',`translate(${x+dx},${cy+dy})`), cat.topic||cat.id);
    const subs=cat.children||[], step=len/(subs.length+1);
    subs.forEach((n,k)=>{
      const t=(k+1)*step, sx=x+Math.cos(angle)*t, sy=cy+Math.sin(angle)*t*(up?-1:1);
      const rib=60+countDesc(n)*4, perp=up?angle+Math.PI/2:angle-Math.PI/2;
      const ex=sx+Math.cos(perp)*rib, ey=sy+Math.sin(perp)*rib;
      g.append('line').attr('class','link').attr('x1',sx).attr('y1',sy).attr('x2',ex).attr('y2',ey)
        .attr('stroke','#9ca3af').attr('stroke-width',1.2);
      drawNode(g.append('g').attr('transform',`translate(${ex},${ey})`), n.topic||n.id);
    });
  });
  fitSvg(60);
}

// ---------- Cytoscape: force ----------
function mindToCy(root){
  const nodes=[], edges=[];
  (function walk(n){
    nodes.push({ data:{ id:n.id, label:n.topic||n.id }});
    (n.children||[]).forEach(c=>{ edges.push({ data:{ id:n.id+'-'+c.id, source:n.id, target:c.id }}); walk(c); });
  })(root);
  return {nodes,edges};
}
function renderForce(root){
  activateEngine('cy_canvas');
  const wrap=$('#cy_canvas'); wrap.innerHTML='';
  if(cy && cy.destroy) try{cy.destroy();}catch{}
  const els=mindToCy(root);
  cy = cytoscape({
    container: wrap,
    elements: [...els.nodes, ...els.edges],
    style: [
      { selector:'node', style:{
        'label':'data(label)','text-wrap':'wrap','text-max-width':'160px',
        'background-color':'#fff','border-color':'#2563eb','border-width':1.2,
        'font-size':'12px','color':'#111827','padding':'6px','shape':'round-rectangle'
      }},
      { selector:'edge', style:{
        'curve-style':'bezier','line-color':'#9ca3af',
        'target-arrow-shape':'triangle','target-arrow-color':'#9ca3af','width':1.1
      }}
    ],
    layout: { name:'cose', animate:false, padding:20 }
  });
  cy.ready(()=>cy.fit());
}

// ---------- render switch ----------
function render(){
  if(!currentData) return;
  const root=currentData.data||currentData;
  const lay=normalize(currentLayout);

  if(MM_LAYOUTS.has(lay))                 renderMindmapTwoSides(root, lay);
  else if(lay==='tree-vertical' || lay==='vertical-tree' || lay==='vertical')   renderTreeVertical(root);
  else if(lay==='tree-horizontal' || lay==='horizontal-tree' || lay==='horizontal') renderTreeHorizontal(root);
  else if(lay==='radial' || lay==='circular' || lay==='radial-/-circular')      renderRadial(root);
  else if(lay==='fishbone' || lay==='fishbone-/-ishikawa' || lay==='ishikawa')  renderFishbone(root);
  else if(lay==='force' || lay==='force-directed')                               renderForce(root);
  else                                                                           renderMindmapTwoSides(root,'classic');
}

// ---------- bootstrap & UI ----------
async function loadMind(url){ const r=await fetch(url,{cache:'no-store'}); if(!r.ok) throw new Error('Không tải được JSON'); return r.json(); }
function setTitle(mind){ const name=TITLE_Q || mind?.meta?.name || 'Mindmap'; $('#ed-title').textContent=name; document.title=`Editor | ${name}`; }

async function bootstrap(){
  if(!TPL_URL){ $('#ed-title').textContent='Thiếu tham số ?tpl'; return; }
  setBackground(BG_URL);
  $('#ed-title').textContent='Đang tải template...';
  try{
    currentData=normalizeMindFormat(await loadMind(TPL_URL));
    setTitle(currentData);
    render();
  }catch(e){
    console.error(e); $('#ed-title').textContent='Không tải được template.';
  }
}

function bindToolbar(){
  const sel=$('#layoutSelect');
  if(sel){ currentLayout = normalize(qs.get('layout')||sel.value||'classic'); sel.value=currentLayout.replace(/-/g,' ');
    sel.onchange=()=>{ currentLayout = normalize(sel.value); render(); };
  }

  $('#btn-zoom-in')?.addEventListener('click', ()=> {
    if(svg) svg.transition().call(zoom.scaleBy,1.12);
    else if(cy) { cy.zoom(cy.zoom()*1.12); cy.center(); }
  });
  $('#btn-zoom-out')?.addEventListener('click', ()=> {
    if(svg) svg.transition().call(zoom.scaleBy,1/1.12);
    else if(cy) { cy.zoom(cy.zoom()/1.12); cy.center(); }
  });
  $('#btn-zoom-reset')?.addEventListener('click', ()=> {
    if(svg){ const wrap=$('#svg_canvas'); svg.transition().call(zoom.transform, d3.zoomIdentity.translate(wrap.clientWidth/2, wrap.clientHeight/2).scale(1)); }
    else if(cy){ cy.fit(); }
  });
  $('#btn-center')?.addEventListener('click', ()=> render());

  $('#btn-export')?.addEventListener('click', ()=>{
    const blob=new Blob([JSON.stringify(currentData,null,2)],{type:'application/json'});
    const a=document.createElement('a'); a.href=URL.createObjectURL(blob);
    a.download=`${($('#ed-title').textContent||'mindmap').replace(/\s+/g,'_')}.json`; a.click(); URL.revokeObjectURL(a.href);
  });

  let rAF=null;
  window.addEventListener('resize', ()=>{ cancelAnimationFrame(rAF); rAF=requestAnimationFrame(()=> render()); });
}

document.addEventListener('DOMContentLoaded', async ()=>{ bindToolbar(); await bootstrap(); });
