/* FreightX AI | tiny dependency-free SVG charts (work offline) */
(function(){
  var FXC=window.FXChart={};var NS='http://www.w3.org/2000/svg';
  var COL=['#176B87','#63C7D9','#10243A','#c9831a','#1f9d6b','#8aa4b8'];FXC.colors=COL;
  function tipFor(el){var t=el.querySelector('.ctip');if(!t){el.style.position='relative';t=document.createElement('div');t.className='ctip';t.hidden=true;el.appendChild(t)}return t}
  function nice(max){if(max<=0)return 1;var p=Math.pow(10,Math.floor(Math.log10(max)));var n=max/p;return (n<=1?1:n<=2?2:n<=2.5?2.5:n<=5?5:10)*p}
  function fmtT(v){return Math.abs(v)>=1e6?(v/1e6).toFixed(1)+'M':Math.abs(v)>=1e4?(v/1e3).toFixed(0)+'k':Math.abs(v)>=1000?(v/1e3).toFixed(1)+'k':(Math.round(v*10)/10)+''}

  FXC.line=function(el,o){var W=640,H=o.height||240,l=46,r=14,t=14,b=28,n=o.labels.length;
    if(!n){el.innerHTML='<div class="empty-s">No data for this selection.</div>';return}
    var all=[].concat.apply([],o.series.map(function(s){return s.values})).filter(function(v){return v!=null});var min=o.zero===false?Math.min.apply(null,all):0;var max=nice(Math.max.apply(null,all)*1.05);if(o.zero===false){var span=max-min;min=Math.max(0,min-span*.15)}
    var X=function(i){return l+(n===1?(W-l-r)/2:i*(W-l-r)/(n-1))},Y=function(v){return t+(H-t-b)*(1-(v-min)/((max-min)||1))};var fmt=o.fmt||fmtT;
    var s='<svg viewBox="0 0 '+W+' '+H+'" preserveAspectRatio="none" class="chart" role="img" aria-label="'+(o.title||'Line chart')+'">';
    for(var g=0;g<=4;g++){var v=min+(max-min)*g/4,y=Y(v);s+='<line x1="'+l+'" x2="'+(W-r)+'" y1="'+y+'" y2="'+y+'" style="stroke:var(--grid)"/><text x="'+(l-8)+'" y="'+(y+4)+'" text-anchor="end" class="ax">'+fmt(v)+'</text>'}
    var step=Math.ceil(n/7);for(var i=0;i<n;i+=step)s+='<text x="'+X(i)+'" y="'+(H-8)+'" text-anchor="middle" class="ax">'+o.labels[i]+'</text>';
    o.series.forEach(function(se,k){var c=se.color||COL[k%COL.length];var segs=[],cur=[];se.values.forEach(function(v,i){if(v==null){if(cur.length)segs.push(cur);cur=[]}else cur.push([i,v])});if(cur.length)segs.push(cur);
      segs.forEach(function(sg){var pts=sg.map(function(a){return X(a[0])+','+Y(a[1])}).join(' ');
        if(k===0&&o.area!==false&&sg.length>1){s+='<polygon points="'+X(sg[0][0])+','+(H-b)+' '+pts+' '+X(sg[sg.length-1][0])+','+(H-b)+'" fill="'+c+'" opacity=".09"/>'}
        s+=sg.length>1?'<polyline points="'+pts+'" fill="none" stroke="'+c+'" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round"'+(se.dash?' stroke-dasharray="5 4"':'')+'/>':'<circle cx="'+X(sg[0][0])+'" cy="'+Y(sg[0][1])+'" r="3" fill="'+c+'"/>'});
      if(o.band&&k===0){}});
    if(o.band){var bp=[];o.band.low.forEach(function(v,i){if(v!=null)bp.push(X(i)+','+Y(v))});var bh=[];o.band.high.forEach(function(v,i){if(v!=null)bh.push(X(i)+','+Y(v))});if(bp.length)s+='<polygon points="'+bp.join(' ')+' '+bh.reverse().join(' ')+'" fill="#63C7D9" opacity=".28"/>'}
    s+='<line class="cur" x1="0" x2="0" y1="'+t+'" y2="'+(H-b)+'" style="stroke:var(--muted)" stroke-dasharray="3 3" opacity="0"/><g class="dots"></g><rect class="hit" x="'+l+'" y="0" width="'+(W-l-r)+'" height="'+H+'" fill="transparent"/></svg>';
    var leg=o.series.length>1?'<div class="leg">'+o.series.map(function(se,k){return '<span><i style="background:'+(se.color||COL[k%COL.length])+'"></i>'+se.name+'</span>'}).join('')+'</div>':'';
    el.innerHTML=s+leg;var svg=el.querySelector('svg'),tip=tipFor(el),cur=svg.querySelector('.cur'),dots=svg.querySelector('.dots');
    svg.querySelector('.hit').addEventListener('mousemove',function(e){var bb=svg.getBoundingClientRect();var px=(e.clientX-bb.left)/bb.width*W;var i=Math.max(0,Math.min(n-1,Math.round((px-l)/((W-l-r)/Math.max(1,n-1)))));
      cur.setAttribute('x1',X(i));cur.setAttribute('x2',X(i));cur.setAttribute('opacity','1');
      dots.innerHTML=o.series.map(function(se,k){if(se.values[i]==null)return '';return '<circle cx="'+X(i)+'" cy="'+Y(se.values[i])+'" r="4" fill="var(--card-solid)" stroke="'+(se.color||COL[k%COL.length])+'" stroke-width="2"/>'}).join('');
      tip.hidden=false;tip.innerHTML='<b>'+o.labels[i]+'</b>'+o.series.map(function(se){return se.values[i]==null?'':'<div>'+(o.series.length>1?se.name+': ':'')+(o.tipFmt||fmt)(se.values[i])+'</div>'}).join('');
      var left=(X(i)/W)*bb.width;tip.style.left=Math.min(Math.max(left+12,0),bb.width-tip.offsetWidth-4)+'px';tip.style.top='8px'});
    svg.querySelector('.hit').addEventListener('mouseleave',function(){tip.hidden=true;cur.setAttribute('opacity','0');dots.innerHTML=''});
  };

  FXC.bar=function(el,o){var W=640,H=o.height||240,l=46,r=10,t=14,b=30,n=o.labels.length;
    if(!n){el.innerHTML='<div class="empty-s">No data for this selection.</div>';return}
    var max=nice(Math.max.apply(null,o.values)*1.05),fmt=o.fmt||fmtT,bw=(W-l-r)/n;var s='<svg viewBox="0 0 '+W+' '+H+'" preserveAspectRatio="none" class="chart" role="img" aria-label="'+(o.title||'Bar chart')+'">';
    for(var g=0;g<=4;g++){var v=max*g/4,y=t+(H-t-b)*(1-g/4);s+='<line x1="'+l+'" x2="'+(W-r)+'" y1="'+y+'" y2="'+y+'" style="stroke:var(--grid)"/><text x="'+(l-8)+'" y="'+(y+4)+'" text-anchor="end" class="ax">'+fmt(v)+'</text>'}
    var step=Math.ceil(n/(o.maxLabels||10));
    o.values.forEach(function(v,i){var h=(H-t-b)*v/max,x=l+i*bw+bw*.14,w=bw*.72;s+='<rect data-i="'+i+'" class="bar" x="'+x+'" y="'+(H-b-h)+'" width="'+w+'" height="'+Math.max(0,h)+'" rx="3" fill="'+((o.colors&&o.colors[i])||o.color||COL[0])+'"/>';if(i%step===0)s+='<text x="'+(x+w/2)+'" y="'+(H-10)+'" text-anchor="middle" class="ax">'+o.labels[i]+'</text>'});
    el.innerHTML=s+'</svg>';var tip=tipFor(el),svg=el.querySelector('svg');
    el.addEventListener('mousemove',function(e){var b=e.target.closest('.bar');if(!b){tip.hidden=true;return}var i=+b.dataset.i,bb=svg.getBoundingClientRect();tip.hidden=false;tip.innerHTML='<b>'+o.labels[i]+'</b><div>'+(o.tipFmt||fmt)(o.values[i])+'</div>';var x=e.clientX-el.getBoundingClientRect().left;tip.style.left=Math.min(x+12,bb.width-tip.offsetWidth-4)+'px';tip.style.top='8px'});
    el.addEventListener('mouseleave',function(){tip.hidden=true});
  };

  FXC.gbar=function(el,o){var W=640,H=o.height||250,l=46,r=10,t=14,b=34,n=o.labels.length,m=o.series.length,all=[].concat.apply([],o.series.map(function(s){return s.values}));
    var max=nice(Math.max.apply(null,all)*1.08),fmt=o.fmt||fmtT,bw=(W-l-r)/n,s='<svg viewBox="0 0 '+W+' '+H+'" preserveAspectRatio="none" class="chart" role="img" aria-label="'+(o.title||'Grouped bar chart')+'">';
    for(var g=0;g<=4;g++){var v=max*g/4,y=t+(H-t-b)*(1-g/4);s+='<line x1="'+l+'" x2="'+(W-r)+'" y1="'+y+'" y2="'+y+'" style="stroke:var(--grid)"/><text x="'+(l-8)+'" y="'+(y+4)+'" text-anchor="end" class="ax">'+fmt(v)+'</text>'}
    o.labels.forEach(function(lb,i){var gw=bw*.78,x0=l+i*bw+bw*.11,w=gw/m;o.series.forEach(function(se,k){var h=(H-t-b)*se.values[i]/max;s+='<rect class="bar" data-i="'+i+'" data-k="'+k+'" x="'+(x0+k*w+1)+'" y="'+(H-b-h)+'" width="'+(w-2)+'" height="'+Math.max(0,h)+'" rx="2.500" fill="'+(se.color||COL[k%COL.length])+'"/>'});s+='<text x="'+(l+i*bw+bw/2)+'" y="'+(H-14)+'" text-anchor="middle" class="ax">'+lb+'</text>'});
    el.innerHTML=s+'</svg><div class="leg">'+o.series.map(function(se,k){return '<span><i style="background:'+(se.color||COL[k%COL.length])+'"></i>'+se.name+'</span>'}).join('')+'</div>';var tip=tipFor(el),svg=el.querySelector('svg');
    el.addEventListener('mousemove',function(e){var b=e.target.closest('.bar');if(!b){tip.hidden=true;return}var i=+b.dataset.i,k=+b.dataset.k,bb=svg.getBoundingClientRect();tip.hidden=false;tip.innerHTML='<b>'+o.labels[i]+'</b><div>'+o.series[k].name+': '+(o.tipFmt||fmt)(o.series[k].values[i])+'</div>';var x=e.clientX-el.getBoundingClientRect().left;tip.style.left=Math.min(x+12,bb.width-tip.offsetWidth-4)+'px';tip.style.top='8px'});el.addEventListener('mouseleave',function(){tip.hidden=true});
  };
  FXC.scatter=function(el,o){var W=640,H=o.height||280,l=48,r=14,t=14,b=34,xs=o.x,ys=o.y,lo=Math.min(Math.min.apply(null,xs),Math.min.apply(null,ys)),hi=Math.max(Math.max.apply(null,xs),Math.max.apply(null,ys)),pad=(hi-lo)*.05;lo-=pad;hi+=pad;
    var X=function(v){return l+(W-l-r)*(v-lo)/(hi-lo)},Y=function(v){return t+(H-t-b)*(1-(v-lo)/(hi-lo))},fmt=o.fmt||fmtT,s='<svg viewBox="0 0 '+W+' '+H+'" preserveAspectRatio="none" class="chart" role="img" aria-label="'+(o.title||'Scatter')+'">';
    for(var g=0;g<=4;g++){var v=lo+(hi-lo)*g/4;s+='<line x1="'+l+'" x2="'+(W-r)+'" y1="'+Y(v)+'" y2="'+Y(v)+'" style="stroke:var(--grid)"/><text x="'+(l-8)+'" y="'+(Y(v)+4)+'" text-anchor="end" class="ax">'+fmt(v)+'</text><text x="'+X(v)+'" y="'+(H-16)+'" text-anchor="middle" class="ax">'+fmt(v)+'</text>'}
    s+='<line x1="'+X(lo)+'" y1="'+Y(lo)+'" x2="'+X(hi)+'" y2="'+Y(hi)+'" stroke="#c9831a" stroke-dasharray="5 4" stroke-width="1.500"/>';
    xs.forEach(function(x,i){s+='<circle cx="'+X(x)+'" cy="'+Y(ys[i])+'" r="3.200" fill="#176B87" fill-opacity=".55"><title>'+(o.xl||'Actual')+' '+fmt(x)+' / '+(o.yl||'Predicted')+' '+fmt(ys[i])+'</title></circle>'});
    el.innerHTML=s+'<text x="'+(W/2)+'" y="'+(H-2)+'" text-anchor="middle" class="ax">'+(o.xl||'Actual')+'</text></svg><div class="leg"><span><i style="background:#c9831a"></i>Perfect prediction</span><span><i style="background:#176B87"></i>Test shipments ('+xs.length+')</span></div>';
  };
  FXC.donut=function(el,o){var tot=o.items.reduce(function(a,b){return a+b.value},0);
    if(!tot){el.innerHTML='<div class="empty-s">No data for this selection.</div>';return}
    var R=70,r=46,cx=90,cy=90,a0=-Math.PI/2,s='<svg viewBox="0 0 180 180" class="donut" role="img" aria-label="'+(o.title||'Donut chart')+'">';
    o.items.forEach(function(it,k){var a1=a0+it.value/tot*Math.PI*2,lg=a1-a0>Math.PI?1:0,c=it.color||COL[k%COL.length];
      if(it.value/tot>.9999){s+='<circle cx="'+cx+'" cy="'+cy+'" r="'+((R+r)/2)+'" fill="none" stroke="'+c+'" stroke-width="'+(R-r)+'"/>'}
      else s+='<path d="M'+(cx+R*Math.cos(a0))+' '+(cy+R*Math.sin(a0))+'A'+R+' '+R+' 0 '+lg+' 1 '+(cx+R*Math.cos(a1))+' '+(cy+R*Math.sin(a1))+'L'+(cx+r*Math.cos(a1))+' '+(cy+r*Math.sin(a1))+'A'+r+' '+r+' 0 '+lg+' 0 '+(cx+r*Math.cos(a0))+' '+(cy+r*Math.sin(a0))+'Z" fill="'+c+'"><title>'+it.label+': '+it.value+' ('+Math.round(it.value/tot*100)+'%)</title></path>';a0=a1});
    s+='<text x="90" y="88" text-anchor="middle" class="dn">'+(o.center||tot)+'</text><text x="90" y="106" text-anchor="middle" class="ax">'+(o.centerLabel||'total')+'</text></svg>';
    el.innerHTML='<div class="dwrap">'+s+'<ul class="dleg">'+o.items.map(function(it,k){return '<li><i style="background:'+(it.color||COL[k%COL.length])+'"></i><span>'+it.label+'</span><b>'+Math.round(it.value/tot*100)+'%</b></li>'}).join('')+'</ul></div>';
  };

  FXC.hbars=function(el,o){var items=o.items;if(!items.length){el.innerHTML='<div class="empty-s">No data for this selection.</div>';return}
    var max=Math.max.apply(null,items.map(function(i){return i.value}))||1,fmt=o.fmt||fmtT;
    el.innerHTML='<ul class="hb">'+items.map(function(it,k){return '<li><div class="hb-t"><span>'+it.label+'</span><b>'+fmt(it.value)+'</b></div><div class="hb-b"><i style="width:'+Math.max(2,it.value/max*100)+'%;background:'+(it.color||o.color||COL[0])+'"></i></div>'+(it.sub?'<small>'+it.sub+'</small>':'')+'</li>'}).join('')+'</ul>';
  };

  FXC.signed=function(el,o){var items=o.items,max=Math.max.apply(null,items.map(function(i){return Math.abs(i.value)}))||1,fmt=o.fmt;
    el.innerHTML='<ul class="sg">'+items.map(function(it){var w=Math.abs(it.value)/max*50,pos=it.value>=0;return '<li><span class="sg-l">'+it.label+(it.sub?'<small>'+it.sub+'</small>':'')+'</span><div class="sg-b"><i style="'+(pos?'left:50%;':'right:50%;')+'width:'+w+'%;background:'+(pos?'#c94a4a':'#1f9d6b')+'"></i></div><b class="'+(pos?'up':'dn')+'">'+(pos?'+':'−')+fmt(Math.abs(it.value))+'</b></li>'}).join('')+'</ul>';
  };
})();
