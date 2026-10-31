(function(){
  // ---- side-view bulk carrier ----
  var svg=document.getElementById('shipSvg');
  var h='<defs><linearGradient id="hl" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#34495f"/><stop offset=".55" stop-color="#1b2c3f"/><stop offset="1" stop-color="#0f1b2a"/></linearGradient>'+
   '<linearGradient id="sp" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#cfd9e3"/></linearGradient>'+
   '<linearGradient id="bt" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#c9402f"/><stop offset="1" stop-color="#8e2a20"/></linearGradient>'+
   '<linearGradient id="hc" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5d7b97"/><stop offset="1" stop-color="#3b556e"/></linearGradient></defs>';
  // hull (waterline at y=118)
  h+='<path d="M22 80H470Q500 80 522 60L508 104Q484 122 440 124H44Q24 122 22 104Z" fill="url(#hl)"/>';
  h+='<path d="M22 108H455Q488 108 505 104L498 114Q474 124 440 125H44Q24 123 22 112Z" fill="url(#bt)"/>';           // red boot-topping
  h+='<path d="M22 80H470Q497 80 516 64" stroke="#e8eef3" stroke-width="2.4" fill="none"/>';                         // sheer line
  h+='<path d="M22 100H470" stroke="rgba(255,255,255,.12)" stroke-width="1"/>';
  for(var i=0;i<14;i++)h+='<rect x="'+(60+i*30)+'" y="86" width="2" height="9" fill="rgba(255,255,255,.07)"/>';
  h+='<text x="388" y="97" font-family="Arial" font-size="9" font-weight="700" fill="#e8eef3" letter-spacing="1.5">FREIGHTX</text>';
  // draft marks
  for(var d=0;d<5;d++)h+='<rect x="470" y="'+(96+d*4)+'" width="6" height="1.500" fill="#e8eef3" opacity=".8"/>';
  // hatch covers with coal heaps and deck cranes
  for(var k=0;k<6;k++){var x=132+k*56;h+='<rect x="'+x+'" y="68" width="46" height="12" rx="2" fill="url(#hc)"/><rect x="'+(x+2)+'" y="65" width="42" height="4" rx="1" fill="#2c3f52"/>';
    h+='<path d="M'+(x+4)+' 66Q'+(x+23)+' 52 '+(x+42)+' 66Z" fill="#14191f"/>';}
  for(var c=0;c<3;c++){var cx=158+c*112;h+='<rect x="'+(cx-2)+'" y="48" width="4" height="32" fill="#d9e2ea"/><path d="M'+cx+' 50L'+(cx+44)+' 20" stroke="#d9e2ea" stroke-width="3" stroke-linecap="round"/><path d="M'+cx+' 50L'+(cx-26)+' 30" stroke="#b9c6d2" stroke-width="2" stroke-linecap="round"/><circle cx="'+cx+'" cy="50" r="3.500" fill="#f4b942"/><path d="M'+(cx+44)+' 20V44" stroke="#8da0b1" stroke-width="1"/>';}
  // forecastle, bow mast
  h+='<path d="M470 80V66H500L516 64Q508 78 496 80Z" fill="#3b556e"/><rect x="482" y="46" width="3" height="20" fill="#d9e2ea"/><path d="M483 47l14 4-14 4z" fill="#e63946"/>';
  // accommodation block and funnel
  h+='<rect x="34" y="30" width="86" height="50" rx="2.500" fill="url(#sp)"/><rect x="40" y="18" width="62" height="14" rx="2" fill="url(#sp)"/><rect x="46" y="8" width="38" height="12" rx="2" fill="#e6edf3"/>';
  h+='<rect x="38" y="44" width="78" height="1.500" fill="#b6c4d0"/><rect x="38" y="58" width="78" height="1.500" fill="#b6c4d0"/>';
  for(var r=0;r<3;r++)for(var w=0;w<7;w++)h+='<rect x="'+(42+w*10.5)+'" y="'+(34+r*14)+'" width="6.500" height="5" rx="1" fill="#27465f"/><rect x="'+(42+w*10.5)+'" y="'+(34+r*14)+'" width="6.500" height="2" fill="rgba(255,255,255,.3)"/>';
  h+='<rect x="48" y="11" width="34" height="5" rx="1" fill="#1f5774"/>';
  h+='<path d="M92 30V10H112V30Z" fill="#e8eef3"/><rect x="92" y="14" width="20" height="6" fill="#176B87"/><rect x="92" y="20" width="20" height="3" fill="#63C7D9"/><rect x="90" y="8" width="24" height="3" fill="#10243A"/>';
  h+='<rect x="64" y="-6" width="2.500" height="16" fill="#d9e2ea"/><circle cx="65" cy="-7" r="2.500" fill="#e63946"/><path d="M52 4H80" stroke="#d9e2ea" stroke-width="2"/>';
  h+='<g class="navl"><circle cx="503" cy="68" r="11" fill="#3dff8a" opacity=".28"/><circle cx="503" cy="68" r="3" fill="#7dffb0"/><circle cx="65" cy="-7" r="12" fill="#fff" opacity=".3"/><circle cx="65" cy="-7" r="3" fill="#fff"/>';for(var q=0;q<6;q++)h+='<circle cx="'+(155+q*56)+'" cy="58" r="7" fill="#ffe9a0" opacity=".3"/><circle cx="'+(155+q*56)+'" cy="58" r="2" fill="#fff6c8"/>';h+='<path d="M30 86H470" stroke="#ffd978" stroke-width="1" opacity=".35"/></g>';
  svg.innerHTML=h;
  svg.setAttribute('viewBox','0 -12 540 150');

  // ---- layered ocean waves ----
  function waveSvg(id,o){var el=document.getElementById(id);if(!el)return;var W=1600,H=100,pts=[],n=160;
    for(var i=0;i<=n;i++){var x=i/n*W,y=o.base+o.a1*Math.sin(x/W*Math.PI*2*o.f1+o.p)+o.a2*Math.sin(x/W*Math.PI*2*o.f2+o.p*2.3)+o.a3*Math.sin(x/W*Math.PI*2*o.f3+o.p*.7);pts.push([x,y])}
    var d='M0 '+H+' L'+pts.map(function(p){return p[0].toFixed(1)+' '+p[1].toFixed(2)}).join(' L')+' L'+W+' '+H+' Z',crest='M'+pts.map(function(p){return p[0].toFixed(1)+' '+p[1].toFixed(2)}).join(' L');
    el.setAttribute('viewBox','0 0 '+W+' '+H);var gid='g'+id;
    el.innerHTML='<defs><linearGradient id="'+gid+'" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="'+o.c1+'"/><stop offset=".55" stop-color="'+o.c2+'"/><stop offset="1" stop-color="'+o.c3+'"/></linearGradient></defs><path d="'+d+'" fill="url(#'+gid+')" opacity="'+o.op+'"/><path d="'+crest+'" fill="none" stroke="'+o.foam+'" stroke-width="'+o.fw+'" stroke-linecap="round" opacity="'+o.fo+'"/>'+
      (o.dots?'<g fill="#fff" opacity=".35">'+pts.filter(function(p,i){return i%9===3}).map(function(p){return '<ellipse cx="'+(p[0]+4).toFixed(0)+'" cy="'+(p[1]+3).toFixed(1)+'" rx="'+(5+Math.random()*7).toFixed(1)+'" ry="1.100"/>'}).join('')+'</g>':'')}
  waveSvg('wl1',{base:30,a1:5,a2:3,a3:1.6,f1:4,f2:9,f3:17,p:.4,c1:'#58b4c7',c2:'#1e7893',c3:'#0b3d58',op:.85,foam:'rgba(255,255,255,.55)',fw:1,fo:.5,dots:true});
  waveSvg('wl2',{base:34,a1:7,a2:3.4,a3:1.8,f1:3,f2:8,f3:15,p:1.7,c1:'#2b8aa5',c2:'#0f526f',c3:'#06263d',op:.92,foam:'rgba(255,255,255,.65)',fw:1.4,fo:.55,dots:true});
  waveSvg('wl3',{base:30,a1:10,a2:4.4,a3:2.2,f1:2,f2:6,f3:13,p:2.9,c1:'#1a6c8a',c2:'#0a3f5c',c3:'#04192b',op:.9,foam:'rgba(255,255,255,.85)',fw:2,fo:.7,dots:true});
  waveSvg('wl4',{base:36,a1:12,a2:5,a3:2.4,f1:1.5,f2:5,f3:11,p:4.1,c1:'#0e4d6c',c2:'#06283f',c3:'#03111e',op:.96,foam:'rgba(190,236,244,.9)',fw:2.4,fo:.75,dots:false});

  // ---- Indian time, date and day / night view ----
  var hero0=document.getElementById('hero'),stars=document.getElementById('stars');
  for(var si=0;si<170;si++){var st=document.createElement('i'),sz=Math.random()<.12?2.6:Math.random()<.45?1.6:1;st.style.cssText='left:'+(Math.random()*100).toFixed(1)+'%;top:'+(Math.random()*96).toFixed(1)+'%;width:'+sz+'px;height:'+sz+'px;--d:'+(2+Math.random()*4).toFixed(1)+'s;--w:'+(Math.random()*4).toFixed(1)+'s';stars.appendChild(st)}
  var TZ='Asia/Kolkata',hf=new Intl.DateTimeFormat('en-GB',{timeZone:TZ,hour:'numeric',hour12:false});
  function istHour(){var p=hf.formatToParts(new Date()).filter(function(x){return x.type==='hour'})[0];return (+p.value)%24}
  function auto(){var h=istHour();return h>=19||h<5}   // night from 7 pm to 5 am Indian time
  var pref=null;try{pref=sessionStorage.getItem('fx2_hero_pref')}catch(e){}
  var MOON='<svg class="ic" width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg>',SUN='<svg class="ic" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>';
  function apply(){var night=pref?pref==='night':auto(),b=document.getElementById('modeBtn');hero0.classList.toggle('night',night);b.innerHTML=night?SUN:MOON;b.setAttribute('aria-pressed',night);var lb=night?'Switch to day view':'Switch to night view';b.setAttribute('aria-label',lb);b.title=lb+(pref?' (manual; double-click for automatic)':' (automatic from Indian time)')}
  document.getElementById('modeBtn').addEventListener('click',function(){var night=hero0.classList.contains('night');pref=night?'day':'night';try{sessionStorage.setItem('fx2_hero_pref',pref)}catch(e){}apply()});
  document.getElementById('modeBtn').addEventListener('dblclick',function(){pref=null;try{sessionStorage.removeItem('fx2_hero_pref')}catch(e){}apply()});
  function tick(){var d=new Date();document.getElementById('clkT').textContent=d.toLocaleTimeString('en-IN',{timeZone:TZ,hour:'2-digit',minute:'2-digit',second:'2-digit',hour12:true}).toUpperCase()+' IST';document.getElementById('clkD').textContent=d.toLocaleDateString('en-IN',{timeZone:TZ,weekday:'short',day:'numeric',month:'short',year:'numeric'});}
  tick();apply();setInterval(tick,1000);setInterval(function(){if(!pref)apply()},30000);

  var hero=document.getElementById('hero');
  function reveal(skip){hero.classList.add('sailed');if(skip)hero.classList.add('skipped')}
  var ship=hero.querySelector('.ship');
  ship.addEventListener('animationend',function(e){if(e.animationName==='sail')reveal()});
  setTimeout(reveal,6200); // safety net if the animation event never fires
  document.getElementById('skipAnim').addEventListener('click',function(){reveal(true)});
  if(window.matchMedia('(prefers-reduced-motion: reduce)').matches)reveal(true);

  // If a session exists, send people straight to their dashboard.
  try{
    var s=JSON.parse(localStorage.getItem('fx2_session')||'null');
    if(s&&s.user){
      var dest=s.user.role==='owner'?'owner.html':'dashboard.html';
      document.getElementById('getStarted').setAttribute('href',dest);
      document.querySelectorAll('[data-auth-link]').forEach(function(a){a.setAttribute('href',dest);if(a.textContent.trim()==='Sign in')a.textContent='Open dashboard'});
    }
  }catch(e){}
})();
