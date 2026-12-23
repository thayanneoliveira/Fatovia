// Deploy as a standalone Apps Script owned ONLY by fatovia29@gmail.com.
// Configure Script Properties GITHUB_TOKEN (fine-grained, only Fatovia;
// Actions write, Contents read) and run installOnce. No mailbox write scope.
const ACCOUNT = 'fatovia29@gmail.com';
const SENDER = 'thayanne-muse@muse.ai';
const API = 'https://api.github.com/repos/thayanneoliveira/Fatovia';
function headers(p, name) {return (p.headers||[]).filter(h=>h.name.toLowerCase()===name).map(h=>h.value);}
function one(p, name) {const h=headers(p,name);if(h.length!==1)throw Error('header '+name);return h[0];}
function plains(p, out) {
  if(p.filename)throw Error('attachment');
  if(p.mimeType==='text/plain' && p.body && p.body.data) out.push(Utilities.newBlob(Utilities.base64DecodeWebSafe(p.body.data)).getDataAsString('UTF-8'));
  (p.parts||[]).forEach(x=>plains(x,out));
}
function shaHex(s) {return Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256,s,Utilities.Charset.UTF_8).map(x=>('0'+(x&255).toString(16)).slice(-2)).join('');}
function gh(url, token, method, payload) {
  return UrlFetchApp.fetch(API+url,{method:method||'get',followRedirects:false,muteHttpExceptions:true,
    headers:{Authorization:'Bearer '+token,Accept:'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28'},
    ...(payload?{contentType:'application/json',payload:JSON.stringify(payload)}:{})});
}
function relay() {
  const lock=LockService.getScriptLock(); if(!lock.tryLock(1000))return;
  try {
    if(Gmail.Users.getProfile('me').emailAddress!==ACCOUNT)throw Error('wrong mailbox');
    const props=PropertiesService.getScriptProperties(), token=props.getProperty('GITHUB_TOKEN');
    if(!token) throw Error('GITHUB_TOKEN not configured');
    const day=Utilities.formatDate(new Date(),'America/Sao_Paulo','yyyy-MM-dd');
    const list=Gmail.Users.Messages.list('me',{q:'from:'+SENDER+' to:'+ACCOUNT+' newer_than:1d {subject:ENTREGA subject:CORRECAO}',maxResults:40});
    const groups=Object.create(null);
    for (const entry of (list.messages||[]).reverse()) {
      const m=Gmail.Users.Messages.get('me',entry.id,{format:'full'}), p=m.payload;
      try {
        const auth=one(p,'authentication-results'), from=one(p,'from'), to=one(p,'to'), delivered=one(p,'delivered-to'), subject=one(p,'subject');
        if (!/^(?:\S.* <)?thayanne-muse@muse\.ai>?$/i.test(from)||to!==ACCOUNT||delivered!==ACCOUNT||
            !/^mx\.google\.com;/.test(auth)||!/\bdkim=pass\b[^;]*\bheader\.i=@muse\.ai(?:\s|;|$)/.test(auth)||
            !/\bspf=pass\b[^;]*\bsmtp\.mailfrom=thayanne-muse@muse\.ai(?:\s|;|$)/.test(auth)||
            !/\bdmarc=pass\b[^;]*\bheader\.from=muse\.ai(?:\s|;|$)/.test(auth))throw Error('authentication');
        const parts=[]; plains(p,parts); if(parts.length!==1)throw Error('MIME');
        const data=JSON.parse(parts[0]);
        if(data.edicao!==day||!['entrega','correcao'].includes(data.tipo))continue;
        if(typeof data.idempotency_key!=='string'||!/^[-A-Za-z0-9_.:]{1,160}$/.test(data.idempotency_key))throw Error('key');
        const k=data.idempotency_key;
        if(!groups[k])groups[k]=[];
        groups[k].push({data,envelope:{gmail_id:entry.id,from,to,delivered_to:delivered,auth,subject,body:parts[0]}});
      } catch(e) {console.warn('Muse Mail rejected header or schema',entry.id.slice(-6));}
    }
    for(const [key,items] of Object.entries(groups)){
      const tag='relay:'+shaHex(key), data=items[0].data;
      const prior=JSON.parse(props.getProperty(tag)||'{}');
      if (prior.done || (prior.next||0)>Date.now())continue;
      try{
        if(data.total_partes){
          const parts=new Set(items.map(i=>i.data.parte));
          if(parts.size!==data.total_partes)continue;
        }
        const receipt='data/muse_feedback/'+day+'/mail-'+shaHex(key)+'.json';
        const check=gh('/contents/'+receipt+'?ref=main',token);
        if(check.getResponseCode()===200){
          const current=JSON.parse(check.getContentText());
          const existing=JSON.parse(Utilities.newBlob(Utilities.base64Decode(current.content.replace(/\s/g,''))).getDataAsString('UTF-8'));
          if(existing.conteudo_sha256===data.conteudo_sha256 && existing.idempotency_key===key) {
            props.setProperty(tag,JSON.stringify({done:true,at:Date.now()}));continue;
          }
          throw Error('receipt conflict');
        }
        if(check.getResponseCode()!==404)throw Error('receipt lookup');
        const body=items.map(i=>i.envelope);
        const envelope=JSON.stringify(data.total_partes?body:body[0]);
        if(Utilities.newBlob(envelope).getBytes().length>60000)throw Error('payload too large');
        if((prior.attempts||0)>=6)continue;
        const resp=gh('/actions/workflows/muse-mail.yml/dispatches',token,'post',{ref:'main',inputs:{message:envelope}});
        if(resp.getResponseCode()!==204)throw Error('dispatch '+resp.getResponseCode());
        props.setProperty(tag,JSON.stringify({next:Date.now()+15*60*1000,at:Date.now(),attempts:(prior.attempts||0)+1}));
      } catch(e) {
        props.setProperty(tag,JSON.stringify({next:Date.now()+30*60*1000,at:Date.now(),attempts:(prior.attempts||0)}));
        console.warn('Muse Mail pending',shaHex(key).slice(-6));
      }
    }
    for(const [key,value] of Object.entries(props.getProperties())){
      if(key.startsWith('relay:') && JSON.parse(value).at<Date.now()-3*86400000)props.deleteProperty(key);
    }
  } finally {lock.releaseLock();}
}
function installOnce() {
  if(Gmail.Users.getProfile('me').emailAddress!==ACCOUNT)throw Error('wrong mailbox');
  if(!PropertiesService.getScriptProperties().getProperty('GITHUB_TOKEN'))throw Error('configure token');
  if(!ScriptApp.getProjectTriggers().some(t=>t.getHandlerFunction()==='relay'))ScriptApp.newTrigger('relay').timeBased().everyMinutes(5).create();
  relay();
}
