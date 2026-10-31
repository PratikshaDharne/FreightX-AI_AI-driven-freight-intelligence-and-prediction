/* FreightX AI | shared helpers: icons, session, toast, modal, formatting, app shell */
(function(){
  var C=window.FREIGHTX_CONFIG;var FX=window.FX=window.FX||{};
  var P={home:'<path d="M3 11l9-8 9 8M5 10v10h14V10"/>',calc:'<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M8 7h8M8 12h.01M12 12h.01M16 12h.01M8 16h.01M12 16h.01M16 16h.01"/>',chart:'<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',history:'<path d="M3 12a9 9 0 1 0 3-6.7M3 4v5h5M12 7v5l3 2"/>',cpu:'<rect x="6" y="6" width="12" height="12" rx="2"/><path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4"/>',user:'<circle cx="12" cy="8" r="4"/><path d="M4 21c1-4 4-6 8-6s7 2 8 6"/>',help:'<circle cx="12" cy="12" r="9"/><path d="M9.5 9a2.5 2.5 0 1 1 3.5 2.3c-.7.4-1 1-1 1.7M12 17h.01"/>',logout:'<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4M16 17l5-5-5-5M21 12H9"/>',users:'<circle cx="9" cy="8" r="3.5"/><path d="M2 20c.8-3.5 3.5-5 7-5s6.200 1.500 7 5M16 4.500a3.500 3.500 0 0 1 0 7M22 20c-.4-2.200-1.600-3.600-3.500-4.300"/>',pulse:'<path d="M3 12h4l3-8 4 16 3-8h4"/>',shield:'<path d="M12 3l8 3v6c0 4.500-3.300 7.800-8 9-4.700-1.200-8-4.500-8-9V6z"/><path d="M9 12l2 2 4-4"/>',logs:'<path d="M6 3h9l4 4v14H6zM14 3v5h5M9 13h7M9 17h7"/>',settings:'<circle cx="12" cy="12" r="3"/><path d="M19.400 15a1.700 1.700 0 0 0 .3 1.800l.1.100a2 2 0 1 1-2.800 2.800l-.1-.1a1.700 1.700 0 0 0-1.800-.3 1.700 1.700 0 0 0-1 1.500V21a2 2 0 1 1-4 0v-.1a1.700 1.700 0 0 0-1.100-1.500 1.700 1.700 0 0 0-1.800.3l-.1.100a2 2 0 1 1-2.800-2.800l.1-.1a1.700 1.700 0 0 0 .3-1.800 1.700 1.700 0 0 0-1.500-1H3a2 2 0 1 1 0-4h.1a1.700 1.700 0 0 0 1.500-1.100 1.700 1.700 0 0 0-.3-1.800l-.1-.1a2 2 0 1 1 2.800-2.800l.1.100a1.700 1.700 0 0 0 1.800.3H9a1.700 1.700 0 0 0 1-1.500V3a2 2 0 1 1 4 0v.1a1.700 1.700 0 0 0 1 1.500 1.700 1.700 0 0 0 1.800-.3l.1-.1a2 2 0 1 1 2.800 2.800l-.1.100a1.700 1.700 0 0 0-.3 1.800V9a1.700 1.700 0 0 0 1.500 1H21a2 2 0 1 1 0 4h-.1a1.700 1.700 0 0 0-1.500 1z"/>',download:'<path d="M12 3v12M7 10l5 5 5-5M4 21h16"/>',search:'<circle cx="11" cy="11" r="7"/><path d="M21 21l-4.300-4.300"/>',bell:'<path d="M6 8a6 6 0 1 1 12 0c0 7 3 8 3 8H3s3-1 3-8M10 21a2 2 0 0 0 4 0"/>',eye:'<path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',eyeoff:'<path d="M3 3l18 18M10.600 6.100A9.500 9.500 0 0 1 12 5c6 0 10 7 10 7a17 17 0 0 1-3 3.700M6.600 6.600A17 17 0 0 0 2 12s4 7 10 7a9.500 9.500 0 0 0 4-.9"/>',lock:'<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',menu:'<path d="M4 6h16M4 12h16M4 18h16"/>',x:'<path d="M6 6l12 12M18 6L6 18"/>',check:'<path d="M5 12l5 5 9-10"/>',ship:'<path d="M3 15h18l-3 5H6zM6 15v-4h5v4M11 15V8h5v7M16 11h3v4"/>',plus:'<path d="M12 5v14M5 12h14"/>',arrow:'<path d="M5 12h14M13 6l6 6-6 6"/>',alert:'<path d="M12 3l10 18H2zM12 10v5M12 18h.01"/>',db:'<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 1.700 3.600 3 8 3s8-1.300 8-3V5M4 12c0 1.700 3.600 3 8 3s8-1.300 8-3"/>',clock:'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',file:'<path d="M6 3h9l4 4v14H6zM14 3v5h5"/>',chat:'<path d="M21 12a8 8 0 0 1-11.600 7.100L4 20l1-4.600A8 8 0 1 1 21 12z"/>',news:'<path d="M4 5h13v14H6a2 2 0 0 1-2-2zM17 9h3v8a2 2 0 0 1-2 2M8 9h5M8 13h5"/>',agent:'<path d="M12 3a4 4 0 0 0-4 4v1a3 3 0 0 0-2 5 3 3 0 0 0 2 4 4 4 0 0 0 8 0 3 3 0 0 0 2-4 3 3 0 0 0-2-5V7a4 4 0 0 0-4-4zM12 3v18"/>',send:'<path d="M22 2L11 13M22 2l-7 20-4-9-9-4z"/>',info:'<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/>',refresh:'<path d="M20 11a8 8 0 0 0-14.900-3M4 4v4h4M4 13a8 8 0 0 0 14.900 3M20 20v-4h-4"/>',external:'<path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/>',globe:'<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"/>',brain:'<path d="M9 4a3 3 0 0 0-3 3 3 3 0 0 0-2 4 3 3 0 0 0 2 4 3 3 0 0 0 3 4h1V4zM15 4a3 3 0 0 1 3 3 3 3 0 0 1 2 4 3 3 0 0 1-2 4 3 3 0 0 1-3 4h-1V4z"/>'};
  FX.icon=function(n,s){s=s||18;return '<svg class="ic" width="'+s+'" height="'+s+'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+(P[n]||'')+'</svg>'};
  FX.esc=function(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})};
  FX.$=function(s,r){return (r||document).querySelector(s)};FX.$$=function(s,r){return Array.prototype.slice.call((r||document).querySelectorAll(s))};

  var nf=new Intl.NumberFormat('en-US');
  FX.fmt={
    num:function(n,d){return n==null||isNaN(n)?'—':new Intl.NumberFormat('en-US',{maximumFractionDigits:d==null?0:d,minimumFractionDigits:d==null?0:d}).format(n)},
    usd:function(n,d){return n==null||isNaN(n)?'—':'$'+new Intl.NumberFormat('en-US',{maximumFractionDigits:d==null?0:d,minimumFractionDigits:d==null?0:d}).format(n)},
    date:function(s){if(!s)return '—';var d=new Date(s);return isNaN(d)?'—':d.toLocaleDateString('en-GB',{day:'2-digit',month:'short',year:'numeric'})},
    dt:function(s){if(!s)return '—';var d=new Date(s);return isNaN(d)?'—':d.toLocaleDateString('en-GB',{day:'2-digit',month:'short',year:'numeric'})+', '+d.toLocaleTimeString('en-GB',{hour:'2-digit',minute:'2-digit'})},
    month:function(s){if(!s)return '—';var d=new Date(s+(s.length===7?'-01':''));return isNaN(d)?s:d.toLocaleDateString('en-GB',{month:'short',year:'numeric'})},
    ago:function(s){if(!s)return 'No activity yet';var m=Math.round((Date.now()-new Date(s))/60000);if(m<1)return 'Just now';if(m<60)return m+' min ago';var h=Math.round(m/60);if(h<24)return h+' h ago';var d=Math.round(h/24);return d+(d===1?' day ago':' days ago')}
  };

  FX.session={get:function(){try{return JSON.parse(localStorage.getItem('fx2_session')||'null')}catch(e){return null}},set:function(s){localStorage.setItem('fx2_session',JSON.stringify(s))},clear:function(){localStorage.removeItem('fx2_session')}};
  FX.logout=function(){FX.session.clear();location.href='index.html'};
  FX.guard=function(role){var s=FX.session.get();if(!s||!s.user){location.replace('auth.html');return null}
    if(role&&s.user.role!==role){location.replace(s.user.role==='owner'?'owner.html':'dashboard.html');return null}return s};

  FX.toast=function(msg,type){var box=FX.$('.toasts');if(!box){box=document.createElement('div');box.className='toasts';box.setAttribute('aria-live','polite');document.body.appendChild(box)}
    var t=document.createElement('div');t.className='toast '+(type||'info');t.textContent=msg;box.appendChild(t);setTimeout(function(){t.style.opacity='0';t.style.transition='opacity .3s';setTimeout(function(){t.remove()},300)},3600)};

  FX.modal=function(o){var back=document.createElement('div');back.className='modal-back';
    back.innerHTML='<div class="modal" role="dialog" aria-modal="true" aria-label="'+FX.esc(o.title)+'" style="'+(o.width?'width:min('+o.width+'px,100%)':'')+'"><div class="modal-h"><h3>'+FX.esc(o.title)+'</h3><button class="icon-btn" data-x aria-label="Close">'+FX.icon('x')+'</button></div><div class="modal-b">'+(o.body||'')+'</div>'+(o.actions?'<div class="modal-f"></div>':'')+'</div>';
    function close(){back.remove();document.removeEventListener('keydown',esc)}function esc(e){if(e.key==='Escape')close()}
    document.addEventListener('keydown',esc);
    back.addEventListener('click',function(e){if(e.target===back||e.target.closest('[data-x]'))close()});
    (o.actions||[]).forEach(function(a){var b=document.createElement('button');b.className='btn '+(a.cls||'btn-outline');b.textContent=a.label;b.onclick=function(){if(a.onClick){var r=a.onClick(close);if(r===false)return}if(a.close!==false)close()};FX.$('.modal-f',back).appendChild(b)});
    document.body.appendChild(back);var f=FX.$('input,select,button.btn',back);if(f&&o.focus!==false)f.focus();return {close:close,el:back}};
  FX.confirm=function(title,text,okLabel,danger){return new Promise(function(res){FX.modal({title:title,body:'<p>'+FX.esc(text)+'</p>',actions:[{label:'Cancel',onClick:function(){res(false)}},{label:okLabel||'Confirm',cls:danger?'btn-danger':'btn-primary',onClick:function(){res(true)}}]})})};

  FX.download=function(name,content,type){var b=new Blob([content],{type:type||'text/plain'});var a=document.createElement('a');a.href=URL.createObjectURL(b);a.download=name;document.body.appendChild(a);a.click();setTimeout(function(){URL.revokeObjectURL(a.href);a.remove()},500)};
  FX.csv=function(rows){return rows.map(function(r){return r.map(function(v){v=v==null?'':String(v);return /[",\n]/.test(v)?'"'+v.replace(/"/g,'""')+'"':v}).join(',')}).join('\n')};
  FX.initials=function(n){return String(n||'?').split(/\s+/).slice(0,2).map(function(w){return w[0]}).join('').toUpperCase()};
  FX.btnBusy=function(btn,on,label){if(on){btn.dataset.l=btn.innerHTML;btn.disabled=true;btn.innerHTML='<span class="spin"></span>'+(label||'Working…')}else{btn.disabled=false;btn.innerHTML=btn.dataset.l||btn.innerHTML}};
  FX.skeleton=function(n){var h='';for(var i=0;i<(n||3);i++)h+='<div class="skel" style="height:'+(i?70:28)+'px;margin-bottom:14px"></div>';return h};

  /* ---------- App shell (sidebar + topbar + hash router) ---------- */
  var SHIP='<svg class="sh" viewBox="0 0 52 40" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M4 24h44l-6 11H10z"/><path d="M14 24v-8h10v8M24 24V10h12v14M36 17h6v7"/></svg>';
  FX.loader=function(t){return '<div class="loader"><div class="sea">'+SHIP+'<div class="wavs"></div></div><span>'+(t||'Loading')+'\u2026</span></div>'};
  FX.hashQuery=function(){var q=(location.hash.split('?')[1]||'');var o={};q.split('&').forEach(function(p){if(p){var kv=p.split('=');o[kv[0]]=decodeURIComponent(kv[1]||'')}});return o};
  FX.mountApp=function(cfg){
    var s=cfg.session,u=s.user;var root=document.getElementById('app');
    function item(it){return '<a class="nav-i" href="#'+it.id+'" data-id="'+it.id+'">'+(it.img?'<img src="'+it.img+'" alt="">':FX.icon(it.icon,19))+'<span>'+FX.esc(it.label)+'</span>'+(it.isnew?'<em class="new">NEW</em>':'')+'</a>'}
    var side='<aside class="side" id="side"><div class="side-top"><img src="assets/img/logo.svg" width="36" height="36" alt="FreightX AI"><div><b>FreightX AI</b><small>'+FX.esc(cfg.badge)+'</small></div></div><nav class="side-nav">'+cfg.nav.map(item).join('')+'</nav><div class="side-bot">'+(cfg.navBottom||[]).map(item).join('')+'<button class="nav-i" id="logoutBtn">'+FX.icon('logout',19)+'<span>Log out</span></button></div></aside>';
    var fx='<div class="ocean-fx" aria-hidden="true"><div class="route-wrap"><svg class="route" viewBox="0 0 1900 150" preserveAspectRatio="none"><path d="M0 110 C 260 20, 520 150, 820 60 S 1300 120, 1900 40"/></svg><svg class="route-ship" viewBox="0 0 24 24" fill="currentColor"><path d="M2 15l2 5h16l2-5zM6 14V9h5v5M11 14V6h6v8"/></svg></div><div class="wv w1"></div><div class="wv w2"></div></div>';
    root.innerHTML='<div class="shell '+(cfg.theme==='owner'?'theme-owner':'')+'" id="shell">'+side+'<div class="scrim" id="scrim"></div><div class="main">'+fx+'<header class="top"><button class="icon-btn menu-btn" id="menuBtn" aria-label="Open menu">'+FX.icon('menu',22)+'</button><div class="top-t"><h1 id="pageTitle"></h1></div><div class="who"><div class="av">'+FX.esc(FX.initials(u.full_name))+'</div><div class="who-t"><b id="whoName">'+FX.esc(u.full_name)+'</b><small>'+(u.role==='owner'?'Owner':'User')+'</small></div></div></header><main class="view" id="view" tabindex="-1"></main></div></div>';
    var all=cfg.nav.concat(cfg.navBottom||[]),shell=FX.$('#shell');
    FX.$('#logoutBtn').onclick=FX.logout;
    var side_=FX.$('#side');function toggle(o){side_.classList.toggle('open',o);FX.$('#scrim').classList.toggle('on',o)}
    FX.$('#menuBtn').onclick=function(){toggle(true)};FX.$('#scrim').onclick=function(){toggle(false)};
    var token=0;
    function route(){var id=(location.hash||'').slice(1).split('?')[0];var it=all.filter(function(x){return x.id===id})[0]||cfg.nav[0];
      shell.dataset.tab=it.id;
      FX.$$('.nav-i[data-id]').forEach(function(a){a.classList.toggle('on',a.dataset.id===it.id);if(a.dataset.id===it.id)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current')});
      FX.$('#pageTitle').textContent=it.title||it.label;document.title=(it.title||it.label)+' | FreightX AI';toggle(false);
      var v=FX.$('#view');v.innerHTML=FX.loader(it.loading||'Loading');if(FX.api&&FX.api.usage&&cfg.track)FX.api.usage(it.label);
      var my=++token;var el=document.createElement('div');el.className='page';
      Promise.resolve(cfg.pages[it.id](el)).then(function(){if(my!==token)return;v.innerHTML='';v.appendChild(el);window.scrollTo(0,0)}).catch(function(err){if(my!==token)return;console.error(err);
        v.innerHTML='<div class="page"><div class="empty"><h3>'+(err.network?'The server is not reachable':'This page could not load')+'</h3><p>'+FX.esc(err.message||'Unexpected error')+'</p><button class="btn btn-primary" onclick="location.reload()">Try again</button></div></div>'});
    }
    window.addEventListener('hashchange',route);if(!location.hash)location.hash='#'+cfg.nav[0].id;else route();
    FX.refreshWho=function(name){FX.$('#whoName').textContent=name;FX.$('.av').textContent=FX.initials(name)};
  };
  /* side-view bulk carrier (inner SVG markup, viewBox "0 -12 540 150", waterline at y=118) */
  FX.shipArt=function(o){o=o||{};var id=o.id||'s'+Math.floor(Math.random()*1e6),h='<defs><linearGradient id="hl'+id+'" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#34495f"/><stop offset=".55" stop-color="#1b2c3f"/><stop offset="1" stop-color="#0f1b2a"/></linearGradient><linearGradient id="sp'+id+'" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#cfd9e3"/></linearGradient><linearGradient id="bt'+id+'" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#c9402f"/><stop offset="1" stop-color="#8e2a20"/></linearGradient><linearGradient id="hc'+id+'" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5d7b97"/><stop offset="1" stop-color="#3b556e"/></linearGradient></defs>';
    h+='<path d="M22 80H470Q500 80 522 60L508 104Q484 122 440 124H44Q24 122 22 104Z" fill="url(#hl'+id+')"/><path d="M22 108H455Q488 108 505 104L498 114Q474 124 440 125H44Q24 123 22 112Z" fill="url(#bt'+id+')"/><path d="M22 80H470Q497 80 516 64" stroke="#e8eef3" stroke-width="2.4" fill="none"/>';
    h+='<text x="388" y="97" font-family="Arial" font-size="9" font-weight="700" fill="#e8eef3" letter-spacing="1.500">FREIGHTX</text>';
    for(var k=0;k<6;k++){var x=132+k*56;h+='<rect x="'+x+'" y="68" width="46" height="12" rx="2" fill="url(#hc'+id+')"/><rect x="'+(x+2)+'" y="65" width="42" height="4" rx="1" fill="#2c3f52"/>';if(o.heap!==false)h+='<path class="heap" d="M'+(x+4)+' 66Q'+(x+23)+' 52 '+(x+42)+' 66Z" fill="'+(o.cargoColor||'#14191f')+'" style="transform-box:fill-box;transform-origin:50% 100%;transform:scaleY('+(o.fill==null?1:o.fill)+')"/>'}
    for(var c=0;c<3;c++){var cx=158+c*112;h+='<rect x="'+(cx-2)+'" y="48" width="4" height="32" fill="#d9e2ea"/><path d="M'+cx+' 50L'+(cx+44)+' 20" stroke="#d9e2ea" stroke-width="3" stroke-linecap="round"/><circle cx="'+cx+'" cy="50" r="3.500" fill="#f4b942"/>'}
    h+='<path d="M470 80V66H500L516 64Q508 78 496 80Z" fill="#3b556e"/><rect x="482" y="46" width="3" height="20" fill="#d9e2ea"/><path d="M483 47l14 4-14 4z" fill="#e63946"/>';
    h+='<rect x="34" y="30" width="86" height="50" rx="2.500" fill="url(#sp'+id+')"/><rect x="40" y="18" width="62" height="14" rx="2" fill="url(#sp'+id+')"/><rect x="46" y="8" width="38" height="12" rx="2" fill="#e6edf3"/>';
    for(var r=0;r<3;r++)for(var w=0;w<7;w++)h+='<rect x="'+(42+w*10.5)+'" y="'+(34+r*14)+'" width="6.500" height="5" rx="1" fill="#27465f"/>';
    h+='<rect x="48" y="11" width="34" height="5" rx="1" fill="#1f5774"/><path d="M92 30V10H112V30Z" fill="#e8eef3"/><rect x="92" y="14" width="20" height="6" fill="#176B87"/><rect x="92" y="20" width="20" height="3" fill="#63C7D9"/><rect x="90" y="8" width="24" height="3" fill="#10243A"/><rect x="64" y="-6" width="2.500" height="16" fill="#d9e2ea"/><circle cx="65" cy="-7" r="2.500" fill="#e63946"/>';
    return h};
  FX.pageHead=function(title,sub,actionsHtml){return '<div class="phead"><div><h2>'+FX.esc(title)+'</h2>'+(sub?'<p>'+FX.esc(sub)+'</p>':'')+'</div><div class="pact">'+(actionsHtml||'')+'</div></div>'};
  FX.kpi=function(label,value,sub,icon){return '<div class="kpi"><div class="kpi-i">'+FX.icon(icon||'chart',20)+'</div><div><span class="kpi-l">'+FX.esc(label)+'</span><b class="kpi-v">'+value+'</b>'+(sub?'<small class="kpi-s">'+sub+'</small>':'')+'</div></div>'};
  FX.statusBadge=function(s){var m={active:'ok',disabled:'bad',success:'ok',failed:'bad',warning:'warn',ok:'ok',error:'bad',info:'',degraded:'warn',unknown:'gray'};return '<span class="badge '+(m[s]==null?'gray':m[s])+'">'+FX.esc(s)+'</span>'};

  /* generic data table with search, sort, paging, optional checkboxes */
  FX.table=function(host,o){
    var st={q:'',sort:o.sort||null,dir:o.dir||'desc',page:1,sel:{}};var per=o.perPage||8;
    host.innerHTML='<div class="tbl-bar">'+(o.search!==false?'<div class="srch">'+FX.icon('search',16)+'<input type="search" placeholder="'+FX.esc(o.searchPlaceholder||'Search')+'" aria-label="Search"></div>':'')+'<div class="tbl-f"></div><div class="tbl-a"></div></div><div class="tbl-w"><table class="tbl"><thead></thead><tbody></tbody></table></div><div class="tbl-p"></div>';
    var thead=FX.$('thead',host),tbody=FX.$('tbody',host),pg=FX.$('.tbl-p',host);
    if(o.filters){var fh='';o.filters.forEach(function(f){st[f.key]='';fh+='<select data-f="'+f.key+'" aria-label="'+FX.esc(f.label)+'"><option value="">'+FX.esc(f.label)+'</option>'+f.options.map(function(x){return '<option>'+FX.esc(x)+'</option>'}).join('')+'</select>'});FX.$('.tbl-f',host).innerHTML=fh}
    function view(){var rows=o.rows.slice();var q=st.q.toLowerCase();
      if(q)rows=rows.filter(function(r){return o.searchText(r).toLowerCase().indexOf(q)>-1});
      (o.filters||[]).forEach(function(f){if(st[f.key])rows=rows.filter(function(r){return String(f.get(r))===st[f.key]})});
      if(st.sort){var c=o.cols.filter(function(c){return c.key===st.sort})[0];var g=c.sortVal||function(r){return r[c.key]};rows.sort(function(a,b){var x=g(a),y=g(b);var r=x>y?1:x<y?-1:0;return st.dir==='asc'?r:-r})}return rows}
    function render(){var rows=view();var pages=Math.max(1,Math.ceil(rows.length/per));if(st.page>pages)st.page=pages;var slice=rows.slice((st.page-1)*per,st.page*per);
      thead.innerHTML='<tr>'+(o.selectable?'<th class="ck"><input type="checkbox" id="ckAll" aria-label="Select all on page"></th>':'')+o.cols.map(function(c){var on=st.sort===c.key;return '<th'+(c.sortable===false?'':' class="sortable" data-s="'+c.key+'"')+'>'+FX.esc(c.label)+(on?(st.dir==='asc'?' ▲':' ▼'):'')+'</th>'}).join('')+'</tr>';
      tbody.innerHTML=slice.length?slice.map(function(r){var id=o.id(r);return '<tr>'+(o.selectable?'<td class="ck"><input type="checkbox" data-id="'+FX.esc(id)+'" '+(st.sel[id]?'checked':'')+' aria-label="Select row"></td>':'')+o.cols.map(function(c){return '<td>'+(c.render?c.render(r):FX.esc(r[c.key]))+'</td>'}).join('')+'</tr>'}).join(''):'<tr><td class="tbl-empty" colspan="'+(o.cols.length+(o.selectable?1:0))+'">'+(o.empty||'No results match your filters.')+'</td></tr>';
      pg.innerHTML='<span>'+rows.length+' result'+(rows.length===1?'':'s')+(o.selectable?' · '+Object.keys(st.sel).filter(function(k){return st.sel[k]}).length+' selected':'')+'</span><div><button class="btn btn-outline btn-sm" data-p="-1" '+(st.page<=1?'disabled':'')+'>Previous</button> <span class="pgn">Page '+st.page+' of '+pages+'</span> <button class="btn btn-outline btn-sm" data-p="1" '+(st.page>=pages?'disabled':'')+'>Next</button></div>';
      var all=FX.$('#ckAll',host);if(all){all.checked=slice.length>0&&slice.every(function(r){return st.sel[o.id(r)]})}
      if(o.onRender)o.onRender(host,st)}
    host.addEventListener('input',function(e){if(e.target.type==='search'){st.q=e.target.value;st.page=1;render()}});
    host.addEventListener('change',function(e){var t=e.target;if(t.dataset.f){st[t.dataset.f]=t.value;st.page=1;render()}else if(t.id==='ckAll'){view().slice((st.page-1)*per,st.page*per).forEach(function(r){st.sel[o.id(r)]=t.checked});render()}else if(t.dataset.id!==undefined&&t.type==='checkbox'){st.sel[t.dataset.id]=t.checked;render()}});
    host.addEventListener('click',function(e){var s=e.target.closest('[data-s]');if(s){var k=s.dataset.s;if(st.sort===k)st.dir=st.dir==='asc'?'desc':'asc';else{st.sort=k;st.dir='asc'}render();return}var p=e.target.closest('[data-p]');if(p){st.page+=+p.dataset.p;render()}});
    render();return {state:st,render:render,selected:function(){return o.rows.filter(function(r){return st.sel[o.id(r)]})},setRows:function(r){o.rows=r;render()}};
  };
})();
