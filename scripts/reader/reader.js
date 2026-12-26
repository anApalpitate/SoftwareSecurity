'use strict';
const {chapters, images, routes} = JSON.parse(document.getElementById('library').textContent);
const $ = id => document.getElementById(id);
const all = (selector, root=document) => [...root.querySelectorAll(selector)];
const icon = name => `<svg aria-hidden="true"><use href="#i-${name}"/></svg>`;
const esc = str => str.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const questions = c => c.topics.flatMap(t => t.questions);
const bank = chapters.flatMap(questions);
const keys = chapters.map(c => c.id);
const storeKey = 'software-security.reader.v1';
// 笔记独立存储，滚动保存阅读进度时不会重写笔记。
const noteKey=id=>storeKey+'.note.'+id;
const favoritePrefix=storeKey+'.favorite.';
const favorites=new Set();
const noteItems=c=>c.topics.flatMap(t=>[t,...t.questions]);
const notes=new Map(), unsaved=new Set();
for(const {id} of chapters.flatMap(noteItems)){
  try {
    const text=localStorage.getItem(noteKey(id));
    if(text) notes.set(id,text);
  } catch { break; }
}
const types = {map:'思维导图与图解', core:'核心知识', explain:'详细讲解与实例', prompt:'习题题干',
  answer:'参考答案', analysis:'答题分析', contrast:'易混辨析', recap:'本章速记', ref:'教材出处'};
const defaults = Object.fromEntries(Object.keys(types).map(k => [k,
  ['core','prompt'].includes(k) ? 'open' : k === 'ref' ? 'hide' : 'fold']));
const states = {all:'全部', todo:'未掌握', done:'已掌握'};
const sources = {all:'全部题目', exam:'往年题', fall25:'2025 秋', fall24:'2024 秋', extra:'补充题'};
const reader = $('reader'), paper = $('paper'), nav = $('toc'), panel = $('panel');
// 手机目录是临时抽屉，独立于电脑端已保存的收起状态。
const compact = matchMedia('(max-width:800px), (max-width:960px) and (pointer:coarse)');
let drawerOpen = false;
let state = {ids:[keys[0]], status:'all', source:'all', collection:'all', marks:{}, prefs:{}, places:{}, collapsed:false};
function storageWarning(){
  $('notice').hidden=false;
  $('notice').textContent='当前浏览器无法保存进度或收藏，关闭页面前请留意。';
}
try {
  Object.assign(state, JSON.parse(localStorage.getItem(storeKey) || '{}'));
  for(const q of bank) if(localStorage.getItem(favoritePrefix+q.id)==='1') favorites.add(q.id);
} catch { storageWarning(); }
function save(){
  try { localStorage.setItem(storeKey, JSON.stringify(state)); }
  catch { storageWarning(); }
}
function scope(){ return chapters.filter(c => state.ids.includes(c.id)); }
function preferenceKey(){ return state.ids.length === 1 ? state.ids[0] : 'multi'; }
function options(){ return {...defaults, ...state.prefs[preferenceKey()]}; }
function filtered(){ return state.source !== 'all' || state.status !== 'all' || state.collection==='saved'; }
function clearFilters(){
  state.status=state.source=state.collection='all';
}
function matches(q){
  const s = state.source;
  if(state.collection==='saved' && !favorites.has(q.id)) return false;
  return (state.status === 'all' || Boolean(state.marks[q.id]) === (state.status === 'done')) &&
    (s === 'all' || (s === 'extra' ? q.extra : s === 'exam' ? q.years.length : q.years.includes('20'+s.slice(-2))));
}
const mastered = list => list.filter(q => state.marks[q.id]).length;
let prefs, visible, anchors=[], active='', frame=0, saveTimer;
const hidden = key => prefs[key] === 'hide';
const opened = key => prefs[key] === 'open';
const fragment = (id, title, kind, html) => hidden(kind) || !html ? '' :
  `<details class="fold ${kind}" id="${id}" data-kind="${kind}" ${opened(kind)?'open':''}>
    <summary>${title}${icon('down')}</summary><div class="copy">${html}</div></details>`;

function chart(m){
  if (!m || hidden('map')) return '';
  return fragment('map-'+m.key,icon('map')+esc(m.title),'map',
    `<button class="preview" data-zoom="${m.key}" aria-label="放大图解"><img src="${images[m.key]}" alt="${esc(m.title)}">${icon('zoom')}</button>
    <p>${esc(m.hint)}</p>`);
}
function tags(q){
  return q.years.map(y=>`<span class="tag y${y}">${icon('star')}${y} 秋</span>`).join('') +
    (q.extra?'<span class="tag extra">补充题</span>':'');
}
function noteButton(id){
  return `<button class="writeNote${notes.has(id)?' hasNote':''}" data-note="${id}" aria-controls="note-${id}" aria-expanded="false">
    ${icon('note')}<span>${notes.has(id)?'查看笔记':'写笔记'}</span></button>`;
}
function noteBox(id){
  return `<div class="noteBox" id="note-${id}" hidden></div>`;
}
function noteDot(id){
  return `<span class="noteDot" data-noted="${id}" role="img" aria-label="有笔记" title="有笔记" ${notes.has(id)?'':'hidden'}></span>`;
}
function question(q){
  const fields=['answer','analysis','ref'].filter(k=>q[k]&&!hidden(k));
  const actions=fields.map(k=>`<button class="${k}" data-show="${k}" aria-controls="${q.id}-${k}" aria-expanded="${opened(k)}">${types[k]}${icon('down')}</button>`).join('');
  const bodies=fields.map(k=>`<div class="copy result ${k}" id="${q.id}-${k}" ${opened(k)?'':'hidden'}><b class="resultName">${types[k]}</b>${q[k]}</div>`).join('');
  return `<section id="${q.id}" class="question" data-point>
    ${noteDot(q.id)}
    <label class="mark"><input type="checkbox" data-mark="${q.id}" ${state.marks[q.id]?'checked':''} aria-label="${q.num} 已掌握">已掌握</label>
    ${fragment(q.id+'-prompt',`<span class="number">${q.num}</span><strong>${esc(q.name)}</strong>${tags(q)}`,'prompt',q.prompt)}
    ${hidden('prompt')?`<div class="short"><span class="number">${q.num}</span>${tags(q)}</div>`:''}
    <div class="actions">${actions}
      <button class="favorite" data-favorite="${q.id}" aria-label="收藏习题 ${q.num}" aria-pressed="${favorites.has(q.id)}">
        ${icon('bookmark')}<span>${favorites.has(q.id)?'已收藏':'收藏'}</span>
      </button>
      ${noteButton(q.id)}</div>${noteBox(q.id)}${bodies}</section>`;
}
function topic(t){
  const title=`<span class="knum">${t.num}</span>${esc(t.name)}${noteDot(t.id)}`;
  return `<section id="${t.id}" class="topic" data-point>
    ${hidden('core')?`<h2>${title}</h2>`:fragment(t.id+'-core',title,'core',t.core)}
    ${chart(t.map)}
    <div class="topicTools">
      ${fragment(t.id+'-explain',icon('book')+types.explain,'explain',t.explain)}
      ${noteButton(t.id)}
    </div>
    ${noteBox(t.id)}
    ${fragment(t.id+'-ref',types.ref,'ref',t.ref)}
    ${t.questions.map(question).join('')}</section>`;
}
function chapter(c){
  const qs=questions(c);
  return `<article data-chapter="${c.id}">
    <div class="chapter" id="${c.id}" data-point>
      <div class="hero">
        <div class="eyebrow">第 ${String(c.n).padStart(2,'0')} 章</div>
        <h1>${esc(c.name)}</h1>
        <div class="meta"><span>${icon('layers')}${c.topics.length} 个知识点</span><span>${icon('file')}${qs.length} 道习题</span><span>${icon('star')}${qs.filter(q=>q.years.length).length} 道往年题</span></div>
        ${$('art').innerHTML}
      </div>
      ${filtered() || hidden('core')?'':c.intro}
      ${chart(c.map)}
    </div>
    ${c.topics.map(topic).join('')}
    <div class="end">
      ${fragment(c.id+'-contrast',icon('bulb')+'易混辨析','contrast',c.contrast)}
      ${fragment(c.id+'-recap',icon('layers')+'本章速记','recap',c.recap)}
      ${fragment(c.id+'-notes','教材与选题说明','ref',c.notes)}
      <div class="links"><button data-jump="${c.id}">回到章首</button>
      ${state.ids.length===1 && c.id!==keys.at(-1)?`<button data-next>下一章 ${icon('arrow')}</button>`:''}</div>
    </div></article>`;
}
function toc(c){
  return `<div class="tocGroup" data-chapter="${c.id}">${state.ids.length>1?`<button class="navChapter" data-jump="${c.id}">第 ${c.n} 章　${esc(c.name)}</button>`:''}
    ${c.topics.map(t=>`<div class="navTopic">
      <button class="topicLink" data-jump="${t.id}"><span>${t.num}</span>${esc(t.name)}${noteDot(t.id)}</button>
      ${t.questions.map(q=>`<button class="qLink" data-jump="${q.id}" data-years="${q.years.join(' ')}" title="${esc(q.name)}">
        <span class="dot">${icon('check')}</span><span class="qNo">${q.num}</span>
        <span class="qName">${hidden('prompt')?'习题':esc(q.name)}</span>
        ${noteDot(q.id)}
        <span class="savedIcon" aria-label="已收藏" ${favorites.has(q.id)?'':'hidden'}>${icon('bookmark')}</span>
        ${q.years.length?icon('star'):q.extra?'<span class="plus">+</span>':''}</button>`).join('')}
      </div>`).join('')}
    ${!hidden('recap')?`<button class="navRecap" data-jump="${c.id}-recap">${icon('layers')} 本章速记</button>`:''}</div>`;
}
function updateProgress(){
  const list=scope().flatMap(questions);
  const count=mastered(list);
  $('navTitle').textContent=state.ids.length===1?'本章目录':'复习目录';
  $('progress').textContent=`已掌握 ${count} / ${list.length}`;
  $('meter').max=list.length;
  $('meter').value=count;
  $('total').textContent=`${mastered(bank)} / ${bank.length}`;
  for(const e of all('.qLink',nav)) e.classList.toggle('done',!!state.marks[e.dataset.jump]);
}
function sidebar(){
  const open=compact.matches ? drawerOpen : !state.collapsed;
  document.body.classList.toggle('closed',!open);
  $('scrim').hidden=!(compact.matches && open);
  reader.inert=compact.matches && open;
  $('toggle').setAttribute('aria-expanded',String(open));
  $('toggle').setAttribute('aria-label',$('toggle').title=open?'收起目录':'展开目录');
}
function closeDrawer(){
  if(!drawerOpen) return;
  drawerOpen=false;
  sidebar();
}
function updatePdfLinks(root){
  // Pages 仅发布 HTML，PDF 沿用公开仓库里已有的文件。
  if(!location.hostname.endsWith('.github.io')) return;
  for(const link of all('a[href^="source/"], a[href^="output/pdf/"]',root)){
    link.href='https://github.com/anApalpitate/SoftwareSecurity/raw/refs/heads/main/'+link.getAttribute('href');
  }
}
function highlight(){
  frame=0;
  const edge=reader.getBoundingClientRect().top+65;
  const point=anchors.findLast(el=>el.getBoundingClientRect().top<=edge) || anchors[0];
  const key=point?.id || '';
  if(active===key) return;
  active=key;
  all('[aria-current]',nav).forEach(el=>el.removeAttribute('aria-current'));
  all('.current',nav).forEach(el=>el.classList.remove('current'));
  const link=nav.querySelector(`[data-jump="${key}"]`) || nav.querySelector('.topicLink');
  if(!link) return;
  link.setAttribute('aria-current','location');
  link.closest('.navTopic')?.classList.add('current');
  const y=link.offsetTop-nav.scrollTop;
  if(y<0 || y+link.offsetHeight>nav.clientHeight) nav.scrollTop=link.offsetTop-nav.clientHeight/3;
}
function position(){
  highlight();
  const el=$(active);
  return el ? {id:active,offset:reader.scrollTop-el.offsetTop} : null;
}
function scrollToPoint(top){
  // 章尾的题目也要能滚到阅读区上方。
  paper.style.paddingBottom='';
  const extra=top+reader.clientHeight-paper.offsetHeight;
  if(extra>0) paper.style.paddingBottom=(parseFloat(getComputedStyle(paper).paddingBottom)+extra)+'px';
  reader.scrollTop=top;
  highlight();
}
function restore(point){
  const el=point && $(point.id);
  scrollToPoint(el ? el.offsetTop+Math.min(point.offset,Math.max(0,el.offsetHeight-48)) : 0);
}
function remember(){
  clearTimeout(saveTimer);
  const p=position();
  if(p) state.places[state.ids.join(',')]=p;
  save();
}
function jump(id){
  const el=$(id);
  if(!el) return;
  if(el.tagName==='DETAILS') el.open=true;
  scrollToPoint(el.offsetTop-14);
}
function draw(point=null, refresh=true){
  prefs=options();
  if(refresh){
    visible=scope().map(c=>({...c,topics:c.topics.map(t=>({...t,
      questions:t.questions.filter(matches)})).filter(t=>t.questions.length)})).filter(c=>c.topics.length);
  }
  const first=scope()[0], num=visible.flatMap(questions).length;
  $('scopeName').textContent=state.ids.length===1?`第 ${first.n} 章　${first.name}`:
    state.ids.length===keys.length?'全部章节':`自选 ${state.ids.length} 章`;
  $('badge').textContent=filtered()?String(num):'';
  $('filter').classList.toggle('selected',filtered());
  const hint=[state.collection==='saved'?'我的收藏':'',state.status!=='all'?states[state.status]:'',state.source!=='all'?sources[state.source]:''].filter(Boolean);
  const bar=filtered()?`<div class="filterBar"><b>${hint.join(' · ')}　${num} 题</b>
    <button data-refresh>重新筛选</button><button data-reset>清除筛选</button></div>`:'';
  paper.innerHTML=bar+(num?visible.map(chapter).join(''):`<div class="empty"><h2>没有符合条件的习题</h2><p>试试其他题目来源，或清除筛选查看完整章节。</p></div>`);
  updatePdfLinks(paper);
  nav.innerHTML=visible.map(toc).join('');
  active='';
  anchors=all('[data-point]', paper);
  updateFavoriteCount();
  updateNoteCount();
  updateProgress();
  sidebar();
  restore(point);
  save();
}
function setScope(ids){
  remember();
  state.ids=ids;
  panel.close();
  draw(state.places[ids.join(',')]);
}

function dialog(name,title,html){
  closeDrawer();
  panel.className=name;
  $('panelTitle').textContent=title;
  $('options').innerHTML=html;
  panel.showModal();
}
function footer(actions){
  return `<div class="buttons">${actions}</div>`;
}
function updateNoteCount(){
  $('noteCount').textContent=notes.size || '';
  $('notebook').classList.toggle('hasError',unsaved.size>0);
  $('notebook').title=unsaved.size?'有笔记未保存，请先导出':'查看和导出笔记';
}
function noteStatus(id){
  if(unsaved.has(id)) return '保存失败，请在关闭前导出笔记';
  return notes.has(id)?'已保存到本机':'输入后自动保存到本机';
}
function toggleNote(id,open=$('note-'+id).hidden){
  const box=$('note-'+id), btn=paper.querySelector(`[data-note="${id}"]`);
  btn.setAttribute('aria-expanded',String(open));
  box.hidden=!open;
  if(!open){
    btn.focus({preventScroll:true});
    return;
  }
  if(!box.firstChild){
    box.innerHTML=`<textarea rows="4" placeholder="写下自己的理解、答题思路或容易漏掉的要点…" aria-label="我的笔记"></textarea>
      <div><span role="status"></span><button data-note-close="${id}" title="Ctrl + Enter">收起笔记</button></div>`;
    const input=box.querySelector('textarea');
    input.value=notes.get(id) || '';
    input.addEventListener('input',()=>{
      const text=input.value;
      if(text.trim()) notes.set(id,text);
      else notes.delete(id);
      try {
        if(notes.has(id)) localStorage.setItem(noteKey(id),text);
        else localStorage.removeItem(noteKey(id));
        unsaved.delete(id);
      } catch { unsaved.add(id); }
      btn.classList.toggle('hasNote',notes.has(id));
      for(const dot of all(`[data-noted="${id}"]`)) dot.hidden=!notes.has(id);
      btn.querySelector('span').textContent=notes.has(id)?'查看笔记':'写笔记';
      box.querySelector('[role=status]').textContent=noteStatus(id);
      updateNoteCount();
    });
    input.addEventListener('keydown',e=>{
      if(!e.isComposing && (e.key==='Escape' || (e.key==='Enter' && e.ctrlKey))){
        e.preventDefault();
        toggleNote(id,false);
      }
    });
  }
  box.querySelector('[role=status]').textContent=noteStatus(id);
  box.querySelector('textarea').focus({preventScroll:true});
  box.scrollIntoView({block:'nearest'});
}
function noteTitle(item){
  return (item.questions?'知识点 ':'习题 ')+item.num+'　'+item.name;
}
function showNotebook(){
  const groups=chapters.map(c=>{
    const rows=noteItems(c).filter(o=>notes.has(o.id));
    if(!rows.length) return '';
    return `<h3>第 ${c.n} 章　${esc(c.name)}</h3>`+rows.map(o=>
      `<button class="noteEntry" data-find="${o.id}"><b>${esc(noteTitle(o))}</b>
       <span>${esc(notes.get(o.id))}</span></button>`).join('');
  }).join('');
  dialog('notesPanel','我的笔记',groups?
    `<p class="hint">共 ${notes.size} 条 · 点击笔记回到原文。清空内容即可删除。</p>
     ${groups}${footer('<button id="exportNotes">导出全部笔记 (.md)</button>')}`:
    '<p class="hint">还没有笔记。在知识点或习题旁点击「写笔记」，记录你的想法。</p>');
}
function exportNotes(){
  const lines=['# 软件安全技术 · 我的笔记'];
  for(const c of chapters){
    const rows=noteItems(c).filter(o=>notes.has(o.id));
    if(!rows.length) continue;
    lines.push('## 第 '+c.n+' 章　'+c.name);
    for(const o of rows) lines.push('### '+noteTitle(o),notes.get(o.id).replace(/^/gm,'    '));
  }
  const url=URL.createObjectURL(new Blob([lines.join('\n\n')+'\n'],{type:'text/markdown;charset=utf-8'}));
  const link=document.createElement('a');
  link.href=url;
  link.download='软件安全技术-我的笔记.md';
  link.click();
  setTimeout(()=>URL.revokeObjectURL(url),30000);
}
function goToItem(id){
  panel.close();
  if(!$(id)){
    remember();
    if(!state.ids.includes(id.split('-')[0])) state.ids=[id.split('-')[0]];
    clearFilters();
    draw();
  }
  jump(id);
}
function updateFavoriteCount(){
  $('favoriteCount').textContent=favorites.size || '';
  $('favorites').setAttribute('aria-label','我的收藏，'+favorites.size+' 题');
}
function setFavorite(id,on){
  if(on) favorites.add(id);
  else favorites.delete(id);
  // 只更新当前标记，不重排筛选结果，也不收起已展开的答案或笔记。
  const button=$(id)?.querySelector('[data-favorite]');
  if(button){
    button.setAttribute('aria-pressed',String(on));
    button.querySelector('span').textContent=on?'已收藏':'收藏';
    nav.querySelector(`[data-jump="${id}"] .savedIcon`).hidden=!on;
  }
  updateFavoriteCount();
}
function toggleFavorite(id){
  const on=!favorites.has(id);
  setFavorite(id,on);
  try {
    if(on) localStorage.setItem(favoritePrefix+id,'1');
    else localStorage.removeItem(favoritePrefix+id);
  } catch { storageWarning(); }
}
window.addEventListener('storage',e=>{
  if(!e.key?.startsWith(favoritePrefix)) return;
  const id=e.key.slice(favoritePrefix.length);
  if(bank.some(q=>q.id===id)) setFavorite(id,e.newValue==='1');
});
function showFavorites(){
  const groups=chapters.map(c=>{
    const rows=questions(c).filter(q=>favorites.has(q.id));
    if(!rows.length) return '';
    return `<h3>第 ${c.n} 章　${esc(c.name)}</h3>`+rows.map(q=>
      `<button class="savedEntry" data-go="${q.id}">${icon('bookmark')}
        <span>${q.num}　${esc(q.name)}</span>${icon('arrow')}</button>`).join('');
  }).join('');
  dialog('notesPanel','我的收藏',groups?
    `<div class="savedTools">全书共 ${favorites.size} 题<button id="reviewSaved">复习全部收藏</button></div>${groups}`:
    '<p class="hint">点击习题下方的「收藏」标记重点题。所有章节的收藏都会出现在这里。</p>');
}
function chooseScope(){
  dialog('choose','复习范围',
    `<div class="scopeTools"><button data-all>全部章节</button><button id="multi">自选多章</button></div>
    <div id="chapterList">${chapters.map(c=>`<div>
      <button data-single="${c.id}" class="${state.ids.includes(c.id)?'chosen':''}">
        <span data-chapter="${c.id}">第 ${c.n} 章</span>${esc(c.name)}<small>${mastered(questions(c))} / ${questions(c).length}</small></button>
      <label hidden><input type="checkbox" name="chapter" value="${c.id}" ${state.ids.includes(c.id)?'checked':''}>第 ${c.n} 章　${esc(c.name)}</label>
      </div>`).join('')}</div>
    <div class="buttons" id="multiTools" hidden><button data-clear>清空选择</button><button class="primary" id="applyScope">应用范围</button></div>`);
}
function radios(name,labels){
  return Object.entries(labels).map(([value,label])=>`<label><input type="radio" name="${name}" value="${value}" ${state[name]===value?'checked':''}>${label}</label>`).join('');
}
function chooseFilter(){
  dialog('filterPanel','筛选习题',`<form id="filterForm">
    <fieldset><legend>收藏</legend>${radios('collection',{all:'不限',saved:'只看收藏'})}</fieldset>
    <fieldset><legend>掌握情况</legend>${radios('status',states)}</fieldset>
    <fieldset><legend>题目来源</legend>${radios('source',sources)}</fieldset>
    ${footer('<button type="button" data-reset>清除筛选</button><button class="primary">应用筛选</button>')}</form>`);
}
function settings(){
  resetKinds.clear();
  dialog('settingsPanel','显示设置',`<p class="hint">${state.ids.length===1?'本章独立保存设置':'跨章复习共用设置，不影响单章偏好'}</p>
    <form id="displayForm">${Object.entries(types).map(([k,name])=>`<div class="row"><b>${name}</b>
      ${['open','fold','hide'].map((v,i)=>`<label><input type="radio" name="${k}" value="${v}" aria-label="${name}${['展开','折叠','隐藏'][i]}" ${prefs[k]===v?'checked':''}>${['展开','折叠','隐藏'][i]}</label>`).join('')}</div>`).join('')}
    ${footer('<button type="button" data-set="open">全部展开</button><button type="button" data-set="fold">全部折叠</button><button type="button" data-set="default">恢复默认</button><button class="primary">应用</button>')}
    </form>`);
}
function zoom(key){
  const image=paper.querySelector(`[data-zoom="${key}"] img`);
  dialog('imagePanel',image?.alt || '全书总览',`<button class="zoom" title="点击切换原始大小"><img alt="图解" src="${images[key]}"></button>`);
}
function resetFilter(){
  clearFilters();
  panel.close();
  draw(position());
}
const resetKinds=new Set();
function applyPrefs(next){
  // 仅改变设置涉及的类别。保留其余模块在本次阅读中的开合状态。
  const point=position(), before=prefs;
  const toggles=all('details',paper).map(e=>[e.id,e.dataset.kind,e.open]);
  const expanded=all('[data-show]',paper).map(e=>[e.getAttribute('aria-controls'),e.dataset.show,e.ariaExpanded==='true']);
  state.prefs[preferenceKey()]=next;
  panel.close();
  draw(null,false);
  for(const [id,k,on] of toggles) if(!resetKinds.has(k) && next[k]===before[k] && $(id)) $(id).open=on;
  for(const [id,k,on] of expanded) if(!resetKinds.has(k) && next[k]===before[k] && $(id)){
    $(id).hidden=!on;
    paper.querySelector(`[aria-controls="${id}"]`).ariaExpanded=String(on);
  }
  restore(point);
}
function selected(){
  return all('input[name=chapter]:checked',panel).map(el=>el.value);
}
panel.addEventListener('submit',e=>{
  e.preventDefault();
  const data=Object.fromEntries(new FormData(e.target));
  if(e.target.id==='displayForm') applyPrefs(data);
  else {
    Object.assign(state,data);
    panel.close();
    draw();
  }
});
panel.addEventListener('click',e=>{
  const btn=e.target.closest('button');
  if(!btn){
    const r=panel.getBoundingClientRect();
    if(e.target===panel && (e.clientX<r.left || e.clientX>r.right || e.clientY<r.top || e.clientY>r.bottom)) panel.close();
    return;
  }
  if(btn.id==='close') panel.close();
  else if(btn.dataset.find){
    goToItem(btn.dataset.find);
    toggleNote(btn.dataset.find,true);
  }
  else if(btn.dataset.go) goToItem(btn.dataset.go);
  else if(btn.id==='reviewSaved'){
    remember();
    clearFilters();
    state.collection='saved';
    state.ids=[...keys];
    panel.close();
    draw();
  }
  else if(btn.id==='exportNotes') exportNotes();
  else if(btn.classList.contains('zoom')) btn.classList.toggle('full');
  else if(btn.hasAttribute('data-all')) setScope([...keys]);
  else if(btn.dataset.single) setScope([btn.dataset.single]);
  else if(btn.id==='multi'){
    const multi=$('multiTools').hidden;
    $('multiTools').hidden=!multi;
    btn.textContent=multi?'单章选择':'自选多章';
    all('[data-single]',panel).forEach(item=>item.hidden=multi);
    all('#chapterList label',panel).forEach(item=>item.hidden=!multi);
  }else if(btn.hasAttribute('data-clear')){
    all('input[name=chapter]',panel).forEach(el=>el.checked=false);
    $('applyScope').disabled=true;
  }else if(btn.id==='applyScope' && selected().length) setScope(selected());
  else if(btn.hasAttribute('data-reset')) resetFilter();
  else if(btn.dataset.set){
    for(const input of all('input[type=radio]',panel)){
      resetKinds.add(input.name);
      input.checked=input.value===(btn.dataset.set==='default'?defaults[input.name]:btn.dataset.set);
    }
  }
});
panel.addEventListener('change',e=>{
  if(e.target.name==='chapter') $('applyScope').disabled=!selected().length;
  if(e.target.form?.id==='displayForm') resetKinds.add(e.target.name);
});
$('scope').onclick=chooseScope;
$('favorites').onclick=showFavorites;
$('notebook').onclick=showNotebook;
$('filter').onclick=chooseFilter;
$('settings').onclick=settings;
$('overview').onclick=()=>zoom('overview');
$('scrim').onclick=closeDrawer;
document.addEventListener('keydown',e=>{
  if(e.key==='Escape' && drawerOpen){
    closeDrawer();
    $('toggle').focus();
  }
});
compact.addEventListener('change',()=>{
  drawerOpen=false;
  sidebar();
  active='';
  highlight();
});
$('toggle').onclick=()=>{
  if(compact.matches){
    drawerOpen=!drawerOpen;
    sidebar();
    active='';
    highlight();
    return;
  }
  const point=position();
  state.collapsed=!state.collapsed;
  sidebar();
  active='';
  restore(point);
  save();
};
nav.addEventListener('click',e=>{
  const btn=e.target.closest('[data-jump]');
  if(btn){
    closeDrawer();
    jump(btn.dataset.jump);
  }
});
paper.addEventListener('change',e=>{
  if(!e.target.dataset.mark) return;
  state.marks[e.target.dataset.mark]=e.target.checked;
  updateProgress();
  remember();
});
paper.addEventListener('click',e=>{
  const link=e.target.closest('a[href^="#"]');
  if(link){
    e.preventDefault();
    const id=link.hash.slice(1);
    if(!$(id)) resetFilter();
    jump(id);
    return;
  }
  const btn=e.target.closest('button');
  if(!btn) return;
  if(btn.dataset.favorite) toggleFavorite(btn.dataset.favorite);
  else if(btn.dataset.note) toggleNote(btn.dataset.note);
  else if(btn.dataset.noteClose) toggleNote(btn.dataset.noteClose,false);
  else if(btn.dataset.show){
    const body=$(btn.getAttribute('aria-controls'));
    body.hidden=!body.hidden;
    btn.ariaExpanded=String(!body.hidden);
  }else if(btn.dataset.zoom) zoom(btn.dataset.zoom);
  else if(btn.dataset.jump) jump(btn.dataset.jump);
  else if(btn.hasAttribute('data-next')) setScope([keys[keys.indexOf(state.ids[0])+1]]);
  else if(btn.hasAttribute('data-reset')) resetFilter();
  else if(btn.hasAttribute('data-refresh')) draw(position());
});
reader.addEventListener('scroll',()=>{
  if(!frame) frame=requestAnimationFrame(highlight);
  clearTimeout(saveTimer);
  saveTimer=setTimeout(remember,200);
},{passive:true});
window.addEventListener('pagehide',remember);
document.addEventListener('visibilitychange',()=>{
  if(document.hidden) remember();
});
window.addEventListener('resize',highlight);
updatePdfLinks($('sidebar'));
// README 的定向入口优先于上次筛选。入口只应用一次，刷新时按原有规则续读。
function openRoute(){
  const key=location.hash.slice(1);
  if(!Object.hasOwn(routes,key)) return false;
  if(anchors.length) remember();
  if(panel.open) panel.close();
  closeDrawer();
  state.ids=routes[key].ids;
  clearFilters();
  state.source=routes[key].source;
  history.replaceState(null,'',location.href.split('#')[0]);
  draw();
  return true;
}
window.addEventListener('hashchange',openRoute);
if(!openRoute()) draw(state.places[state.ids.join(',')]);
