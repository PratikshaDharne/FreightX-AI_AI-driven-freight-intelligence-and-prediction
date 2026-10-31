(function(){
  var $=FX.$,C=FREIGHTX_CONFIG;
  var s=FX.session.get();if(s&&s.user){location.replace(s.user.role==='owner'?'owner.html':'dashboard.html');return}
  FX.$$('.toggle').forEach(function(b){b.innerHTML=FX.icon('eye',18);b.onclick=function(){var i=$('#'+b.dataset.toggle),show=i.type==='password';i.type=show?'text':'password';b.innerHTML=FX.icon(show?'eyeoff':'eye',18);b.setAttribute('aria-label',show?'Hide password':'Show password')}});

  function show(which){var up=which==='up';$('#formIn').hidden=up;$('#formUp').hidden=!up;$('#tabIn').setAttribute('aria-selected',!up);$('#tabUp').setAttribute('aria-selected',up);document.title=(up?'Sign up':'Sign in')+' | FreightX AI';history.replaceState(null,'',up?'#signup':'#signin')}
  $('#tabIn').onclick=function(){show('in')};$('#tabUp').onclick=function(){show('up')};
  FX.$$('[data-go]').forEach(function(a){a.onclick=function(e){e.preventDefault();show(a.dataset.go)}});
  show(location.hash==='#signup'?'up':'in');

  function setErr(id,msg){var f=$('#'+id).closest('.field');f.classList.toggle('invalid',!!msg);var e=$('.err',f);if(e)e.textContent=msg||'';$('#'+id).setAttribute('aria-invalid',!!msg)}
  function alertBox(id,msg){var a=$('#'+id);a.hidden=!msg;a.textContent=msg||''}
  var EMAIL=/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
  function passIssues(p){var m=[];if(p.length<8)m.push('at least 8 characters');if(!/[a-z]/.test(p))m.push('a lowercase letter');if(!/[A-Z]/.test(p))m.push('an uppercase letter');if(!/\d/.test(p))m.push('a number');return m}
  $('#upPass').addEventListener('input',function(e){var p=e.target.value,miss=passIssues(p),sc=4-miss.length+(p.length>=12?1:0),m=$('.meter i');m.style.width=(p?sc/5*100:0)+'%';m.style.background=sc<=2?'#c94a4a':sc<=4?'#c9831a':'#1f9d6b';$('#strength').textContent=p?(miss.length?'Add '+miss.join(', ')+'.':'Strong password.'):'Use 8+ characters with upper and lower case letters and a number.'});


  function done(res){FX.session.set({token:res.access_token,user:res.user});location.href=res.user.role==='owner'?'owner.html':'dashboard.html'}

  $('#formIn').addEventListener('submit',async function(e){e.preventDefault();alertBox('inAlert','');
    var em=$('#inEmail').value.trim(),pw=$('#inPass').value,ok=true;
    setErr('inEmail',!em?'Enter your email.':!EMAIL.test(em)?'Enter a valid email address.':'');setErr('inPass',!pw?'Enter your password.':'');
    if(!em||!EMAIL.test(em)||!pw)return;var b=$('#inBtn');FX.btnBusy(b,true,'Signing in…');
    try{done(await FX.api.login({email:em,password:pw}))}catch(er){FX.btnBusy(b,false);alertBox('inAlert',er.network?'Cannot reach the server. Check that the backend is running.':er.message)}});

  $('#formUp').addEventListener('submit',async function(e){e.preventDefault();alertBox('upAlert','');
    var n=$('#upName').value.trim(),em=$('#upEmail').value.trim(),p=$('#upPass').value,p2=$('#upPass2').value,bad=false;
    var chk=[['upName',n.length<2?'Enter your full name.':''],['upEmail',!em?'Enter your email.':!EMAIL.test(em)?'Enter a valid email address.':''],['upPass',passIssues(p).length?'Password needs '+passIssues(p).join(', ')+'.':''],['upPass2',p2!==p?'Passwords do not match.':'']];
    chk.forEach(function(c){setErr(c[0],c[1]);if(c[1])bad=true});if(bad)return;
    var b=$('#upBtn');FX.btnBusy(b,true,'Creating account…');
    try{done(await FX.api.register({full_name:n,email:em,password:p}))}catch(er){FX.btnBusy(b,false);if(er.status===409)setErr('upEmail',er.message);else alertBox('upAlert',er.network?'Cannot reach the server. Check that the backend is running.':er.message)}});
})();
