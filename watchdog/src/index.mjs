import {decideAuditRecovery} from "./audit-recovery.mjs";
// FatoVia independent watchdog: no Instagram credential or publishing code.
export function decide(state,policy,runs,now,gate){
  const t=now.getTime(), local=new Date(t-10800000), day=local.toISOString().slice(0,10), h=local.getUTCHours(), m=local.getUTCMinutes();
  const out=(reason,action="observe")=>({action,reason,day});
  if(policy.status!=="prepared"||policy.schema!==1||policy.max_total!==4||policy.max_daily!==2||JSON.stringify(policy.allowed_hours)!=="[9,17]"||policy.template_revision!=="didactic-v4")return out("policy_not_approved");
  if(day<policy.start_date||day>policy.end_date)return out("outside_pilot_dates");
  if(gate!=="true")return out("publication_gate_disabled");
  if(!Array.isArray(state.published)||!Array.isArray(state.pending)||!Array.isArray(policy.items)||!Array.isArray(runs))return out("invalid_snapshot");
  if((state.blackout_dates||[]).includes(day))return out("blackout");
  if(state.publishing)return out("transaction_requires_reconciliation","attention");
  const replacement=state.replacement_request||{};
  const extended=day==="2026-11-15"&&replacement.status==="deletion_verified";
  const slot=h>=9&&h<(extended?14:11)?9:h>=17&&h<19?17:0;
  if(!slot)return out("outside_window");
  if(h===slot&&m<20)return out("primary_schedule_grace");
  if(h===(slot===9?(extended?13:10):18)&&m>=50)return out("insufficient_window_time");
  const localDate=x=>new Date(Date.parse(x)-10800000).toISOString().slice(0,10);
  const localHour=x=>new Date(Date.parse(x)-10800000).getUTCHours();
  if(state.published.some(x=>!x.published_at||!Number.isFinite(Date.parse(x.published_at))||Date.parse(x.published_at)>t))return out("invalid_history","attention");
  const pilot=state.published.filter(x=>localDate(x.published_at)>=policy.start_date&&localDate(x.published_at)<=policy.end_date);
  const today=pilot.filter(x=>localDate(x.published_at)===day);
  if(pilot.length>=policy.max_total||today.length>=policy.max_daily)return out("quota_reached");
  if(today.some(x=>{const q=localHour(x.published_at);return slot===9?q>=9&&q<14:q>=17&&q<19}))return out("slot_already_published");
  if(today.some(x=>t-Date.parse(x.published_at)<3*3600000))return out("minimum_gap");
  if(!state.pending.some(x=>x.status==="ready"&&x.template_revision===policy.template_revision&&policy.items.some(p=>p.id===x.id&&p.version===x.version)&&!state.published.some(p=>p.id===x.id&&p.version===x.version)&&(slot!==9||h<11||x.id===replacement.id&&x.version===replacement.version&&extended)))return out("no_eligible_candidate");
  if(runs.some(r=>r.status!=="completed"))return out("workflow_active");
  const attempts=runs.filter(r=>r.event!=="push"&&r.created_at&&localDate(r.created_at)===day&&localHour(r.created_at)>=slot&&localHour(r.created_at)<(slot===9?(extended?14:11):19));
  if(attempts.filter(r=>r.event==="workflow_dispatch").length>=2||attempts.length>=4)return out("retry_budget_reached","attention");
  if(attempts.some(r=>r.conclusion==="failure"||r.conclusion==="timed_out"||r.conclusion==="action_required"||r.conclusion==="startup_failure"))return out("failure_requires_diagnosis","attention");
  if(attempts.some(r=>t-Date.parse(r.updated_at||r.created_at)<15*60000))return out("recent_attempt_cooldown");
  return out("missed_or_unfulfilled_slot","dispatch");
}

export const GUIDED_CAROUSEL_REVISION="guided-carousel-v2";
export const PRODUCTION_CAROUSEL_REVISION=GUIDED_CAROUSEL_REVISION;
export const ADAPTIVE_HANDOFF_REVISION="adaptive-chain-v2";
export function adaptiveEligible(item,approval,policy){
  if(!item.id?.startsWith("reel:editorial-camara-")&&item.manuscript_origin!=="adaptive-contextual-v1")return true;
  const s=item.adaptive_handoff,a=approval.adaptive_handoff;
  return policy.autonomy_contract?.adaptive_narrative?.handoff_revision===ADAPTIVE_HANDOFF_REVISION&&!!s&&!!a&&s.revision===ADAPTIVE_HANDOFF_REVISION&&s.guided_revision==="guided-narrative-v1"&&s.evidence_scheme==="numbered-source-spans-v1"&&policy.autonomy_contract?.adaptive_narrative?.evidence_scheme==="numbered-source-spans-v1"&&policy.autonomy_contract?.adaptive_narrative?.guided_revision==="guided-narrative-v1"&&policy.autonomy_contract?.adaptive_narrative?.perspective_policy==="contextual-counterpoint-v1"&&["id","version","script_sha256"].every(k=>s[k]===item[k])&&["plan_sha256","review_sha256","caption_sha256","source_sha256"].every(k=>/^[a-f0-9]{64}$/.test(s[k]||""))&&Object.keys(s).length===Object.keys(a).length&&Object.keys(s).every(k=>s[k]===a[k]);
}

// A receipt only asks the existing publisher to recheck its own gates.
// No synthetic pending item, authority or approval is written to the queue.
export function reviewedMuse(row,receipt,review,day,fmt,now){
  if(row?.day!==day||row.format!==fmt||row.publish_allowed!==false||
     !Array.isArray(row.problems)||row.problems.length||!/^[A-Za-z0-9_-]+$/.test(row.slug||""))return null;
  if(!/^[a-f0-9]{14}$/.test(receipt?.version||"")||!/^[a-f0-9]{64}$/.test(receipt?.manifest_sha256||"")||
     !Number.isSafeInteger(receipt.run_id)||receipt.run_id<=0||receipt.run_id!==review?.run_id||
     receipt.manifest_sha256!==review.manifest_sha256||review.decision!=="approved"||
     !["fatovia_supervisor","independent_media_auditor"].includes(review.reviewer))return null;
  const when=Date.parse(review.checked_at);
  if(!Number.isFinite(when)||when>now.getTime()||new Date(when-10800000).toISOString().slice(0,10)!==day)return null;
  const required=["facts","stage","caption","media","neutrality","brand"];
  if(fmt==="reel")required.push("audio","sync");
  if(!required.every(k=>review.criteria?.[k]===true))return null;
  return {id:(fmt==="reel"?"reel:":"")+"politizei-"+day+"-"+row.slug.toLowerCase(),version:receipt.version,format:fmt,day};
}
async function optionalFile(env,path,ref){
  try{return await file(env,"muse",path,ref);}
  catch(e){if(e.reason==="github_http_404")return null;throw e;}
}
async function receiptCandidates(env,ref,day,now){
  const issue=await optionalFile(env,"production/politizei/issues/"+day+".json",ref);
  if(issue?.date!==day||issue.author!=="Muse"||issue.publish_allowed!==false||!Array.isArray(issue.pieces))return [];
  const held=await optionalFile(env,"production/politizei/problems/"+day+".json",ref);
  const out=[];
  for(const row of issue.pieces.slice(0,5)){
    if(!["carousel","reel"].includes(row.format)||row.origin!==issue.source_sha256||!/^[A-Za-z0-9_-]+$/.test(row.slug||""))continue;
    if(held?.source_sha256===issue.source_sha256&&held.pieces?.[row.slug]?.problems?.length)continue;
    const path=day+"/"+row.slug+".json";
    const receipt=await optionalFile(env,"data/muse_ready/"+path,ref);
    if(!receipt)continue;
    const review=await optionalFile(env,"data/muse_reviews/"+path,ref);
    const item=reviewedMuse(row,receipt,review,day,row.format,now);
    if(item)out.push(item);
  }
  return out;
}
export function decideProduction(state,policy,runs,now,gate,muse=[]){
  const t=now.getTime(), local=new Date(t-10800000), day=local.toISOString().slice(0,10), h=local.getUTCHours(), m=local.getUTCMinutes();
  const out=(reason,action="observe")=>({action,reason,day});
  const caps=policy.daily_caps||{}, owner=policy.owner_per_content_authorization||{};
  if(!["approved","prepared_guarded"].includes(policy.status)||policy.max_spend_brl!==0||caps.carousel!==4||caps.reel!==1||owner.decision!=="authorized_by_owner_pending_operational_validation"||owner.max_spend_brl!==0||owner.daily_caps?.carousel!==4||owner.daily_caps?.reel!==1||policy.pilot_transition?.authorized!==true||day<policy.start_date)return out("production_policy_not_approved","attention");
  if(gate!=="true")return out("publication_gate_disabled");
  if(!Array.isArray(state.published)||!Array.isArray(state.pending)||!Array.isArray(state.reel_pending)||!Array.isArray(runs))return out("invalid_snapshot","attention");
  if((state.blackout_dates||[]).includes(day))return out("blackout");
  if(runs.some(r=>r.status!=="completed"))return out("workflow_active");
  if(policy.editorial_desk==="Muse/Politizei"){
    const localDate=x=>new Date(Date.parse(x)-10800000).toISOString().slice(0,10);
    if(state.published.some(x=>!Number.isFinite(Date.parse(x.published_at))||Date.parse(x.published_at)>t))
      return out("invalid_history","attention");
    const recent=runs.filter(r=>r.event!=="push"&&Number.isFinite(Date.parse(r.updated_at||r.created_at))&&t-Date.parse(r.updated_at||r.created_at)<20*60000);
    if(recent.length)return out("recent_attempt_cooldown");
    if(state.publishing)return out("transaction_requires_reconciliation","dispatch");
    const holds=state.publication_holds||[];
    if(!Array.isArray(holds)||holds.some(x=>!x.transaction||!Number.isFinite(Date.parse(x.transaction.started_at))||!Number.isFinite(Date.parse(x.held_at))||!["uncertain","prepublish"].includes(x.kind)))
      return out("invalid_publication_holds","attention");
    const unresolved=holds.filter(x=>x.resolution==null);
    const reservations=unresolved.filter(x=>x.kind==="uncertain").map(x=>({published_at:x.transaction.started_at,format:x.transaction.format||"carousel"}));
    const today=[...state.published,...reservations].filter(x=>localDate(x.published_at)===day);
    if(today.length>=5)return out("quota_reached");
    const reviewReady=muse.some(x=>{
      const fmt=x?.format;
      if(x?.day!==day||!["reel","carousel"].includes(fmt)||today.filter(p=>(p.format||"carousel")===fmt).length>=caps[fmt]||
         (owner.excluded_ids||[]).includes(x.id)||state.published.some(p=>p.id===x.id))return false;
      const related=unresolved.filter(a=>a.transaction.id===x.id);
      const exact=related.filter(a=>a.transaction.version===x.version);
      if(related.some(a=>a.kind==="uncertain")||exact.length>=2||exact.some(a=>localDate(a.held_at)>=day))return false;
      const permission=fmt==="reel"?policy.v6_authorization:policy.criteria_authorization;
      return permission?.status==="enabled_after_ci"&&permission.max_spend_brl===0&&
        (fmt==="reel"?permission.owner_profile_approved===true:permission.carousel===true&&policy.autonomy_contract?.carousel_narrative?.status==="enabled_after_ci");
    });
    if(!reviewReady)return out("no_eligible_candidate");
    const attempts=runs.filter(r=>r.event==="workflow_dispatch"&&Number.isFinite(Date.parse(r.created_at))&&t-Date.parse(r.created_at)<3600000);
    if(attempts.length>=2)return out("retry_budget_reached","attention");
    if(attempts.some(r=>["failure","timed_out","action_required","startup_failure"].includes(r.conclusion)))return out("failure_requires_diagnosis","attention");
    // Receipts only qualify recovery polling; publisher owns Meta eligibility.
    return out("publisher_poll_overdue","dispatch");
  }
  const fmt=({8:"carousel",11:"carousel",14:"reel",17:"carousel",20:"carousel"})[h];
  if(!fmt||m>40)return out("outside_window");
  if(m<20)return out("primary_schedule_grace");
  const localDate=x=>new Date(Date.parse(x)-10800000).toISOString().slice(0,10);
  const localHour=x=>new Date(Date.parse(x)-10800000).getUTCHours();
  if(state.published.some(x=>!x.published_at||!Number.isFinite(Date.parse(x.published_at))||Date.parse(x.published_at)>t))return out("invalid_history","attention");
  const attempts=runs.filter(r=>r.event!=="push"&&r.created_at&&Number.isFinite(Date.parse(r.created_at))&&localDate(r.created_at)===day&&localHour(r.created_at)===h);
  if(state.publishing){
    if(attempts.filter(r=>r.event==="workflow_dispatch").length>=2||attempts.length>=4)return out("retry_budget_reached","attention");
    if(attempts.some(r=>t-Date.parse(r.updated_at||r.created_at)<10*60000))return out("recent_attempt_cooldown");
    return out("transaction_requires_reconciliation","dispatch");
  }
  const holds=state.publication_holds||[];
  if(!Array.isArray(holds)||holds.some(x=>!x.transaction||!Number.isFinite(Date.parse(x.transaction.started_at))||!Number.isFinite(Date.parse(x.held_at))||!["uncertain","prepublish"].includes(x.kind)))return out("invalid_publication_holds","attention");
  const unresolved=holds.filter(x=>x.resolution==null);
  const reservations=unresolved.filter(x=>x.kind==="uncertain").map(x=>({published_at:x.transaction.started_at,format:x.transaction.format||"carousel"}));
  const today=[...state.published,...reservations].filter(x=>localDate(x.published_at)===day);
  if(today.length>=5||today.filter(x=>(x.format||"carousel")===fmt).length>=caps[fmt])return out("quota_reached");
  if(today.some(x=>localHour(x.published_at)===h))return out("slot_already_published");
  if(today.some(x=>t-Date.parse(x.published_at)<3*3600000))return out("minimum_gap");
  const ids=fmt==="reel"?owner.reel_ids:owner.carousel_ids;
  const eligible=(fmt==="reel"?state.reel_pending:state.pending).some(x=>{
    if(x.status!=="ready"||(owner.excluded_ids||[]).includes(x.id)||state.published.some(p=>p.id===x.id&&p.version===x.version))return false;
    if(policy.editorial_desk==="Muse/Politizei"&&!onEdition(x,fmt,day))return false;
    const related=unresolved.filter(a=>a.transaction.id===x.id);
    if(related.some(a=>a.kind==="uncertain"))return false;
    const exact=related.filter(a=>a.transaction.version===x.version);
    if(exact.length>=2||exact.some(a=>localDate(a.held_at)>=day))return false;
    if(fmt==="carousel")return (policy.autonomy_contract?.carousel_narrative?.status==="enabled_after_ci"&&x.template_revision===PRODUCTION_CAROUSEL_REVISION)&&((ids||[]).includes(x.id)||(policy.criteria_authorization?.status==="enabled_after_ci"&&policy.criteria_authorization?.carousel===true&&/^(?:camara:\d+|civic:(?:selic|ipca|emprego|energia))$/.test(x.id)));
    return (policy.approved_items||[]).some(p=>p.id===x.id&&p.version===x.version&&p.format==="reel"&&adaptiveEligible(x,p,policy))&&((ids||[]).includes(x.id)||(policy.v6_authorization?.status==="enabled_after_ci"&&policy.v6_authorization?.owner_profile_approved===true&&x.voice==="Algenib"&&x.visual_revision==="V6"));
  });
  const permission=fmt==="reel"?policy.v6_authorization:policy.criteria_authorization;
  const allowedMuse=policy.editorial_desk==="Muse/Politizei"&&permission?.status==="enabled_after_ci"&&permission.max_spend_brl===0&&
    (fmt==="reel"?permission.owner_profile_approved===true:permission.carousel===true&&policy.autonomy_contract?.carousel_narrative?.status==="enabled_after_ci")&&
    muse.some(x=>x.day===day&&x.format===fmt&&!(owner.excluded_ids||[]).includes(x.id)&&!state.published.some(p=>p.id===x.id)&&
      !unresolved.some(a=>a.transaction.id===x.id&&(a.kind==="uncertain"||a.transaction.version===x.version)));
  if(!eligible&&!allowedMuse)return out("no_eligible_candidate");
  if(attempts.some(r=>["failure","timed_out","action_required","startup_failure"].includes(r.conclusion)))return out("failure_requires_diagnosis","attention");
  if(attempts.filter(r=>r.event==="workflow_dispatch").length>=2||attempts.length>=4)return out("retry_budget_reached","attention");
  if(attempts.some(r=>t-Date.parse(r.updated_at||r.created_at)<10*60000))return out("recent_attempt_cooldown");
  return out("missed_or_unfulfilled_slot","dispatch");
}

const BASE="https://api.github.com/repos/thayanneoliveira/Fatovia";
const WORKFLOW="/actions/workflows/publish.yml";
export const REVISION="watchdog-production-v12";

class CheckError extends Error {
  constructor(stage,reason){super(reason);this.stage=stage;this.reason=reason;}
}
function fail(stage,reason){throw new CheckError(stage,reason);}
function result(error){
  return {revision:REVISION,action:"attention",stage:error instanceof CheckError?error.stage:"decision",reason:error instanceof CheckError?error.reason:"unexpected_internal_error"};
}
async function request(env,stage,path,method="GET",body){
  if(typeof env.GITHUB_TOKEN!=="string"||!env.GITHUB_TOKEN.trim())fail("credential","missing_github_secret");
  const token=env.GITHUB_TOKEN.trim();
  if(!/^[a-zA-Z0-9_]+$/.test(token))fail("credential","invalid_token_format");
  let response;
  try {
    response=await fetch(BASE+path,{method,redirect:"manual",headers:{
      "Authorization":"Bearer "+token,"Accept":"application/vnd.github+json",
      "User-Agent":"fatovia-watchdog/2","X-GitHub-Api-Version":"2022-11-28","Content-Type":"application/json","Cache-Control":"no-cache"
    },...(body?{body:JSON.stringify(body)}:{})});
  } catch(error) {
    // Never log the raw exception, URL, request headers or any token.
    fail(stage,error instanceof TypeError?"fetch_type_error":"fetch_failed");
  }
  if(!response.ok)fail(stage,"github_http_"+response.status);
  if(response.status===204)return null;
  try {return await response.json();} catch {fail(stage,"invalid_response_json");}
}
async function file(env,stage,path,ref){
  const obj=await request(env,stage,"/contents/"+path+"?ref="+encodeURIComponent(ref));
  if(!obj||obj.encoding!=="base64"||typeof obj.content!=="string")fail(stage,"unsupported_file_encoding");
  try {return JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(obj.content.replace(/\s/g,"")),x=>x.charCodeAt(0))));}
  catch {fail(stage,"invalid_file_json_or_base64");}
}

export function onEdition(item,fmt,day){
  const meta=(fmt==="reel"?item:item.guided_carousel)?.politizei;
  return meta?.editor==="Muse"&&meta.space==="Politizei"&&meta.format===fmt&&meta.date===day
    &&/^[a-f0-9]{64}$/.test(meta.binding)&&/^[a-f0-9]{64}$/.test(meta.source_sha256);
}
export function factoryDecision(state,policy,runs,now,freeTier){
  const local=new Date(now.getTime()-10800000),day=local.toISOString().slice(0,10),h=local.getUTCHours(),m=local.getUTCMinutes();
  const out=(reason,action="observe")=>({reason,action,day,target:"reel_factory"});
  if(!(h===9&&m>=20||h===10))return out("outside_factory_recovery_window");
  if(policy.status!=="approved"||policy.max_spend_brl!==0||policy.v6_authorization?.status!=="enabled_after_ci"||policy.v6_authorization?.owner_profile_approved!==true||policy.v6_authorization?.max_spend_brl!==0)return out("factory_policy_not_approved","attention");
  if(!Array.isArray(state.reel_pending)||!Array.isArray(state.published)||!Array.isArray(runs))return out("invalid_factory_snapshot","attention");
  const narrative=policy.autonomy_contract?.adaptive_narrative;
  if(narrative&&(narrative.evidence_scheme!=="numbered-source-spans-v1"||narrative.guided_revision!=="guided-narrative-v1"||narrative.perspective_policy!=="contextual-counterpoint-v1"||JSON.stringify(narrative.matrices)!==JSON.stringify(["perspectives","discovery","perception_reality","domino","investigation"])||narrative.max_author_calls!==2||JSON.stringify(narrative.author_models)!==JSON.stringify(["gemini-3.5-flash-lite","gemini-3.8-flash"])))return out("invalid_adaptive_author_budget","attention");
  if(state.reel_pending.some(x=>x.status==="ready"&&(policy.editorial_desk!=="Muse/Politizei"||onEdition(x,"reel",day))))return out("reel_already_queued");
  if(state.published.some(x=>x.format==="reel"&&Number.isFinite(Date.parse(x.published_at))&&new Date(Date.parse(x.published_at)-10800000).toISOString().slice(0,10)===day))return out("reel_already_published");
  if((state.blackout_dates||[]).includes(day))return out("blackout");
  if(runs.some(r=>r.status!=="completed"))return out("factory_active");
  if(runs.some(r=>r.event!=="push"&&Number.isFinite(Date.parse(r.created_at))&&new Date(Date.parse(r.created_at)-10800000).toISOString().slice(0,10)===day))return out("factory_attempt_already_recorded");
  if(freeTier!=="true")return out("gemini_free_tier_unverified","attention");
  return out("factory_schedule_missed","dispatch");
}
export function attestedFreeTier(a,override=""){
  return !!(a&&a.schema===1&&a.status==="verified_free_tier"&&a.project==="FatoVia-TTS"&&a.billing==="not_configured_as_shown"&&a.max_spend_brl===0&&a.model==="gemini-3.8-flash-tts"&&a.voice==="Algenib"&&/^[a-f0-9]{64}$/.test(a.key_suffix_sha256||"")&&["","true"].includes(override));
}
function authorRecoveryWindow(now){
  const local=new Date(now.getTime()-10800000), h=local.getUTCHours(), m=local.getUTCMinutes();
  return (h===6&&m<=20)||(h===9&&m<=20)||(h===12&&m<=20);
}
export function carouselAuthorDecision(policy,jobs,runs,now,freeTier){
  const t=now.getTime(),localDay=x=>new Date(x-10800000).toISOString().slice(0,10),day=localDay(t);
  const out=(reason,action="observe")=>({action,reason,day,target:"carousel_author"});
  if(!authorRecoveryWindow(now))return out("outside_carousel_author_recovery_window");
  const gate=policy?.autonomy_contract?.carousel_narrative;
  if(policy?.status!=="approved"||policy?.max_spend_brl!==0||gate?.status!=="enabled_after_ci"||gate?.legacy_fallback!==false||gate?.max_spend_brl!==0||gate?.max_author_calls_per_day!==1)return out("carousel_author_policy_not_approved","attention");
  if(!Array.isArray(jobs)||!Array.isArray(runs)||jobs.some(x=>typeof x?.day!=="string")||runs.some(x=>!Number.isFinite(Date.parse(x?.created_at))))return out("invalid_carousel_author_snapshot","attention");
  if(policy.editorial_desk==="Muse/Politizei")return out("politizei_external_editor");
  if(jobs.some(x=>x.day===day))return out("carousel_author_already_reserved");
  if(runs.some(x=>x.status!=="completed"))return out("carousel_author_active");
  const attempts=runs.filter(x=>localDay(Date.parse(x.created_at))===day);
  if(attempts.filter(x=>x.event==="workflow_dispatch").length>=2)return out("carousel_author_dispatch_budget");
  if(attempts.some(x=>t-Date.parse(x.updated_at||x.created_at)<45*60000))return out("carousel_author_cooldown");
  if(freeTier!=="true")return out("gemini_free_tier_unverified","attention");
  return out("carousel_author_schedule_missed","dispatch");
}
export async function supervise(env,now=new Date(),{repositoryGate}={}){
  try {
    const mode=env.WATCHDOG_MODE==="active"?"active":"observe";
    // Cloudflare reads the repository variable via its existing scoped token.
    // The GitHub runner uses the same variable from the trusted Actions context.
    const gateRead=(stage)=>repositoryGate===undefined
      ? request(env,stage,"/actions/variables/IG_PUBLISH_ENABLED")
      : Promise.resolve({value:repositoryGate});
    const history=(stage)=>request(env,stage,WORKFLOW+"/runs?branch=main&per_page=100");
    const complete=(value,stage)=>{
      if(!Array.isArray(value?.workflow_runs))fail(stage,"invalid_snapshot");
      if(value.workflow_runs.length===100&&Date.parse(value.workflow_runs[99].created_at)>now.getTime()-86400000)
        fail(stage,"run_history_incomplete");
      return value.workflow_runs;
    };
    const branch=await request(env,"branch","/branches/main");
    const ref=branch?.commit?.sha;
    if(typeof ref!=="string"||! /^[a-f0-9]{40}$/i.test(ref))fail("branch","invalid_branch_response");
    const [state,policy,gate,runList]=await Promise.all([
      file(env,"state","data/state.json",ref),file(env,"policy","data/multiformat_experiment.json",ref),
      gateRead("publication_gate"),
      history("workflow_runs")
    ]);
    if(!gate||typeof gate.value!=="string")fail("publication_gate","invalid_gate_response");
    if(!state||!policy)fail("snapshot","invalid_snapshot");
    const runs=complete(runList,"workflow_runs");
    const checks={github_read:"ok",mode,gate_enabled:gate.value==="true"};
    let muse=[];
    let decision=decideProduction(state,policy,runs,now,gate.value);
    if(decision.reason==="no_eligible_candidate"&&policy.editorial_desk==="Muse/Politizei"){
      muse=await receiptCandidates(env,ref,decision.day,now);
      decision=decideProduction(state,policy,runs,now,gate.value,muse);
    }
    if(decision.action!=="dispatch")return {revision:REVISION,...decision,...checks};
    if(mode!=="active")return {revision:REVISION,...decision,...checks,action:"observe",would_dispatch:true};
    const latest=await request(env,"branch_recheck","/branches/main");
    if(latest?.commit?.sha!==ref)return {revision:REVISION,action:"observe",reason:"state_changed",...checks};
    // Recheck the independent gate immediately before dispatch; publisher still enforces it.
    const latestGate=await gateRead("gate_recheck");
    if(latestGate?.value!=="true")return {revision:REVISION,action:"observe",reason:"publication_gate_disabled",...checks,gate_enabled:false};
    const recent=complete(await history("workflow_runs_recheck"),"workflow_runs_recheck");
    decision=decideProduction(state,policy,recent,now,latestGate.value,muse);
    if(decision.action!=="dispatch")return {revision:REVISION,...decision,...checks};
    // This narrows the trigger race, but the serialized publisher and its
    // durable checkpoint remain the guarantees against duplicate Meta posts.
    await request(env,"dispatch",WORKFLOW+"/dispatches","POST",{ref:"main"});
    return {revision:REVISION,...decision,...checks,action:"dispatch_requested"};
  } catch(error){return result(error);}
}
// Lab integration: review recovery is distinct from Meta eligibility.
// No new cron, no publication or approval authority, one exact piece per pulse.
const AUDIT_FLOW="/actions/workflows/muse-audit.yml";
export async function superviseAudit(env,now=new Date()){
  const mode=env.AUDIT_RECOVERY_MODE==="active"&&env.WATCHDOG_MODE==="active"?"active":"observe";
  if(!["active","observe"].includes(env.AUDIT_RECOVERY_MODE))return {action:"observe",reason:"audit_recovery_disabled"};
  try {
    const day=new Date(now.getTime()-10800000).toISOString().slice(0,10);
    const branch=await request(env,"audit_branch","/branches/main");
    const ref=branch?.commit?.sha;
    if(!/^[a-f0-9]{40}$/.test(ref||""))fail("audit_branch","invalid_branch");
    const history=async()=>{const x=await request(env,"audit_runs",AUDIT_FLOW+"/runs?branch=main&per_page=100");
      if(!Array.isArray(x?.workflow_runs))fail("audit_runs","invalid_history");
      if(x.workflow_runs.length===100&&Date.parse(x.workflow_runs[99].created_at)>now.getTime()-86400000)fail("audit_runs","incomplete_history");
      return x.workflow_runs;};
    const [policy,issue,runs]=await Promise.all([file(env,"audit_policy","data/multiformat_experiment.json",ref),
      optionalFile(env,"production/politizei/issues/"+day+".json",ref),history()]);
    const proofs=[],retries=[],reviews=[];
    if(issue?.pieces?.length>5)fail("audit_issue","unexpected_piece_count");
    for(const row of (issue?.pieces||[])){
      if(!/^[A-Za-z0-9_-]{1,64}$/.test(row.slug||"")||row.problems?.length||row.publish_allowed!==false)continue;
      const p=day+"/"+row.slug+".json";
      const retry=await optionalFile(env,"data/muse_audit_retries/"+p,ref);
      if(!retry)continue;
      const proof=await optionalFile(env,"data/muse_proofs/"+p,ref);
      if(!proof)continue;
      const review=await optionalFile(env,"data/muse_reviews/"+p,ref);
      retries.push(retry);proofs.push(proof);if(review)reviews.push(review);
    }
    const snapshot={day,now,policy,issue,runs,proofs,retries,reviews};
    let decision=decideAuditRecovery(snapshot);
    if(decision.action!=="dispatch")return {...decision,target:"audit",mode};
    if(mode!=="active")return {...decision,action:"observe",would_dispatch:true,target:"audit",mode};
    const tip=await request(env,"audit_recheck","/branches/main");
    if(tip?.commit?.sha!==ref)return {action:"observe",reason:"audit_state_changed"};
    decision=decideAuditRecovery({...snapshot,runs:await history()});
    if(decision.action!=="dispatch")return {...decision,target:"audit",mode};
    const piece=decision.pieces[0];
    // Inputs identify the exact retry; the runner verifies the current
    // proof and due receipt again after checkout and serialization.
    await request(env,"audit_dispatch",AUDIT_FLOW+"/dispatches","POST",{ref:"main",inputs:{day,slug:piece.slug,manifest_sha256:piece.manifest_sha256}});
    return {action:"dispatch_requested",target:"audit",slug:piece.slug,mode};
  } catch(e){return {...result(e),target:"audit",mode};}
}
export default {
  async scheduled(event,env){
    const now=new Date();
    console.log(JSON.stringify(await supervise(env,now)));
    console.log(JSON.stringify(await superviseAudit(env,now)));
  },
  async fetch(){
    return new Response("FatoVia watchdog",{status:404,headers:{"Cache-Control":"no-store"}});
  }
};

