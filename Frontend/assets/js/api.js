/* FreightX AI | API layer: every request goes to the FastAPI backend. */
(function(){
  var C=window.FREIGHTX_CONFIG,FX=window.FX=window.FX||{};
  async function req(method,path,body){
    var ctrl=new AbortController(),to=setTimeout(function(){ctrl.abort()},C.REQUEST_TIMEOUT_MS),s=FX.session.get();
    try{
      var res=await fetch(C.API_BASE_URL+path,{method:method,headers:Object.assign({'Content-Type':'application/json'},s&&s.token?{Authorization:'Bearer '+s.token}:{}),body:body!==undefined?JSON.stringify(body):undefined,signal:ctrl.signal});
      clearTimeout(to);return res;
    }catch(e){clearTimeout(to);var er=new Error('Cannot reach the FreightX AI server. Start the backend with: python -m uvicorn Backend.main:app --port 8000');var er=new Error('Cannot reach the FreightX AI server. Start the backend with: python -m uvicorn Backend.main:app --host 127.0.0.1 --port 8010');er.network=true;throw er}
  }
  async function call(method,path,body){
    var res=await req(method,path,body),data=null;try{data=await res.json()}catch(e){}
    if(!res.ok){var d=data&&data.detail,msg=typeof d==='string'?d:(Array.isArray(d)&&d[0]&&d[0].msg)||('Request failed ('+res.status+')'),er=new Error(msg);er.status=res.status;
      if(res.status===401&&path.indexOf('/auth/login')!==0){FX.session.clear();location.replace('auth.html')}throw er}
    return data}
  var q=function(o){var p=new URLSearchParams();Object.keys(o||{}).forEach(function(k){if(o[k]!==''&&o[k]!=null)p.set(k,o[k])});var s=p.toString();return s?'?'+s:''};
  FX.api={call:call,
    login:function(b){return call('POST','/auth/login',b)},register:function(b){return call('POST','/auth/register',b)},
    updateProfile:function(b){return call('PATCH','/auth/me',b)},changePassword:function(b){return call('POST','/auth/change-password',b)},
    usage:function(f){return call('POST','/usage',{feature:f}).catch(function(){})},
    options:function(){return FX._opts||(FX._opts=call('GET','/meta/options'))},
    context:function(o){return call('GET','/context'+q(o))},predict:function(b){return call('POST','/predict',b)},
    summary:function(){return call('GET','/dashboard/summary')},predictions:function(){return call('GET','/predictions')},
    prediction:function(id){return call('GET','/predictions/'+id)},analytics:function(f){return call('GET','/analytics/user'+q(f))},modelInfo:function(){return call('GET','/model/info')},
    rlStatus:function(){return call('GET','/rl/status')},rlQueue:function(){return call('GET','/rl/queue')},feedback:function(id,b){return call('POST','/rl/feedback/'+id,b)},
    chat:function(b){return call('POST','/chat',b)},chatHistory:function(){return call('GET','/chat/history')},chatClear:function(){return call('DELETE','/chat/history')},
    news:function(f){return call('GET','/news'+q(f))},newsRefresh:function(){return call('POST','/news/refresh')},
    download:async function(path,filename){var res=await req('GET',path);if(!res.ok){var d=null;try{d=await res.json()}catch(e){}throw new Error((d&&d.detail)||'Download failed')}
      var b=await res.blob(),a=document.createElement('a');a.href=URL.createObjectURL(b);a.download=filename;document.body.appendChild(a);a.click();setTimeout(function(){URL.revokeObjectURL(a.href);a.remove()},500)},
    owner:{overview:function(){return call('GET','/owner/overview')},users:function(){return call('GET','/owner/users')},setStatus:function(id,s){return call('PATCH','/owner/users/'+id+'/status',{status:s})},
      userActivity:function(id){return call('GET','/owner/users/'+id+'/activity')},monitoring:function(){return call('GET','/owner/model-monitoring')},datasets:function(){return call('GET','/owner/datasets')},
      rl:function(){return call('GET','/owner/rl')},learn:function(){return call('POST','/owner/rl/learn')},analytics:function(){return call('GET','/owner/analytics')},
      sources:function(){return call('GET','/owner/data-sources')},logs:function(){return call('GET','/owner/logs')},config:function(){return call('GET','/owner/config')}}};
})();
