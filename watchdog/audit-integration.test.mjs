import test from "node:test";import assert from "node:assert/strict";import {superviseAudit} from "./src/index.mjs";
const day="2026-12-24",now=new Date(day+"T14:05:00Z"),hash="a".repeat(64),ref="c".repeat(40),slug="synthetic";
const issue={date:day,author:"Muse",publish_allowed:false,pieces:[{slug,day,format:"carousel",problems:[],publish_allowed:false}]};
const proof={day,slug,manifest_sha256:hash,row_sha256:"b".repeat(64),schema:1,run_id:123,publish_allowed:false};
const retry={day,slug,manifest_sha256:hash,schema:1,publish_allowed:false,recorded_at:day+"T13:00:00Z",next_retry_at:day+"T13:30:00Z"};
const env={GITHUB_TOKEN:"offline_test",AUDIT_RECOVERY_MODE:"active",WATCHDOG_MODE:"active"};
const path=folder=>"data/"+folder+"/"+day+"/"+slug+".json";
const policy={status:"approved",max_spend_brl:0,editorial_desk:"Muse/Politizei"};
function mock(t,{receipt=retry,render=proof,review=null,changed=false,active=false,failDispatch=false}={}){
 let posts=[],reads=0,requests=[];
 t.mock.method(globalThis,"fetch",async(url,req)=>{
  const u=new URL(url),p=u.pathname.split("/Fatovia")[1]; requests.push({p,method:req.method});
  if(p==="/branches/main"){reads++;return Response.json({commit:{sha:changed&&reads>1?"d".repeat(40):ref}})}
  if(p==="/actions/workflows/muse-audit.yml/runs")return Response.json({workflow_runs:active||posts.length?[{status:"queued"}]:[]});
  if(p==="/actions/workflows/muse-audit.yml/dispatches"){posts.push(JSON.parse(req.body));return new Response(null,{status:failDispatch?503:204})}
  if(p.startsWith("/contents/")){assert.equal(u.searchParams.get("ref"),ref);
   const files={"data/multiformat_experiment.json":policy,["production/politizei/issues/"+day+".json"]:issue,[path("muse_audit_retries")]:receipt,[path("muse_proofs")]:render,[path("muse_reviews")]:review};
   const val=files[p.slice(10)];if(!val)return new Response(null,{status:404});
   return Response.json({encoding:"base64",content:Buffer.from(JSON.stringify(val)).toString("base64")})}
  throw Error("unexpected request "+p);
 });return {posts,requests};
}
test("existing watchdog observe then exact dispatch and queued suppression",async t=>{
 const m=mock(t);assert.equal((await superviseAudit({...env,AUDIT_RECOVERY_MODE:"observe"},now)).would_dispatch,true);
 assert.equal(m.posts.length,0);
 assert.equal((await superviseAudit(env,now)).action,"dispatch_requested");
 assert.deepEqual(m.posts,[{ref:"main",inputs:{day,slug,manifest_sha256:hash}}]);
 assert.equal((await superviseAudit(env,now)).reason,"audit_active");
 assert.equal(m.posts.length,1);
 assert(!m.requests.some(x=>x.p.includes("publish.yml")||x.p.includes("reel-factory")));
});
test("exact terminal review prevents request",async t=>{let m=mock(t,{review:{manifest_sha256:hash,decision:"approved",reviewer:"independent_media_auditor"}});assert.equal((await superviseAudit(env,now)).action,"observe");assert.equal(m.posts.length,0)});
test("stale receipt never enters workflow",async t=>{let m=mock(t,{render:{...proof,manifest_sha256:"e".repeat(64)}});assert.equal((await superviseAudit(env,now)).action,"observe");assert.equal(m.posts.length,0)});
test("fresh branch check protects against correction arriving concurrently",async t=>{let m=mock(t,{changed:true});assert.equal((await superviseAudit(env,now)).reason,"audit_state_changed");assert.equal(m.posts.length,0)});
test("dispatch failure accurately reported no publication",async t=>{let m=mock(t,{failDispatch:true});let r=await superviseAudit(env,now);assert.equal(r.action,"attention");assert.equal(r.stage,"audit_dispatch");assert.equal(m.posts.length,1)});
test("no activation unless explicit mode",async t=>{let m=mock(t);assert.equal((await superviseAudit({GITHUB_TOKEN:"offline_test"},now)).reason,"audit_recovery_disabled");assert.equal(m.requests.length,0)});

test("preview or observe master mode cannot dispatch an audit even with inherited active audit mode",async t=>{let m=mock(t);let result=await superviseAudit({...env,WATCHDOG_MODE:"observe"},now);assert.equal(result.action,"observe");assert.equal(result.would_dispatch,true);assert.equal(m.posts.length,0);});
