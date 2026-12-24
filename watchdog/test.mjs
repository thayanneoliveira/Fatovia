import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {decide,decideProduction,PRODUCTION_CAROUSEL_REVISION} from './src/index.mjs';
const cases=[
  [
    "missed",
    {
      "published": [],
      "pending": [
        {
          "id": "camara:1",
          "version": "v",
          "status": "ready",
          "template_revision": "didactic-v4"
        }
      ]
    },
    {
      "schema": 1,
      "status": "prepared",
      "start_date": "2026-11-15",
      "end_date": "2026-11-21",
      "max_total": 4,
      "max_daily": 2,
      "allowed_hours": [
        9,
        17
      ],
      "template_revision": "didactic-v4",
      "items": [
        {
          "id": "camara:1",
          "version": "v"
        }
      ]
    },
    [],
    "2026-11-16T12:20:00Z",
    "true",
    "dispatch"
  ],
  [
    "grace",
    {
      "published": [],
      "pending": [
        {
          "id": "camara:1",
          "version": "v",
          "status": "ready",
          "template_revision": "didactic-v4"
        }
      ]
    },
    {
      "schema": 1,
      "status": "prepared",
      "start_date": "2026-11-15",
      "end_date": "2026-11-21",
      "max_total": 4,
      "max_daily": 2,
      "allowed_hours": [
        9,
        17
      ],
      "template_revision": "didactic-v4",
      "items": [
        {
          "id": "camara:1",
          "version": "v"
        }
      ]
    },
    [],
    "2026-11-16T12:15:00Z",
    "true",
    "observe"
  ],
  [
    "open",
    {
      "published": [],
      "pending": [
        {
          "id": "camara:1",
          "version": "v",
          "status": "ready",
          "template_revision": "didactic-v4"
        }
      ],
      "publishing": {
        "id": "camara:1"
      }
    },
    {
      "schema": 1,
      "status": "prepared",
      "start_date": "2026-11-15",
      "end_date": "2026-11-21",
      "max_total": 4,
      "max_daily": 2,
      "allowed_hours": [
        9,
        17
      ],
      "template_revision": "didactic-v4",
      "items": [
        {
          "id": "camara:1",
          "version": "v"
        }
      ]
    },
    [],
    "2026-11-16T12:20:00Z",
    "true",
    "attention"
  ],
  [
    "paused",
    {
      "published": [],
      "pending": [
        {
          "id": "camara:1",
          "version": "v",
          "status": "ready",
          "template_revision": "didactic-v4"
        }
      ]
    },
    {
      "schema": 1,
      "status": "paused",
      "start_date": "2026-11-15",
      "end_date": "2026-11-21",
      "max_total": 4,
      "max_daily": 2,
      "allowed_hours": [
        9,
        17
      ],
      "template_revision": "didactic-v4",
      "items": [
        {
          "id": "camara:1",
          "version": "v"
        }
      ]
    },
    [],
    "2026-11-16T12:20:00Z",
    "true",
    "observe"
  ],
  [
    "disabled",
    {
      "published": [],
      "pending": [
        {
          "id": "camara:1",
          "version": "v",
          "status": "ready",
          "template_revision": "didactic-v4"
        }
      ]
    },
    {
      "schema": 1,
      "status": "prepared",
      "start_date": "2026-11-15",
      "end_date": "2026-11-21",
      "max_total": 4,
      "max_daily": 2,
      "allowed_hours": [
        9,
        17
      ],
      "template_revision": "didactic-v4",
      "items": [
        {
          "id": "camara:1",
          "version": "v"
        }
      ]
    },
    [],
    "2026-11-16T12:20:00Z",
    "false",
    "observe"
  ],
  [
    "busy",
    {
      "published": [],
      "pending": [
        {
          "id": "camara:1",
          "version": "v",
          "status": "ready",
          "template_revision": "didactic-v4"
        }
      ]
    },
    {
      "schema": 1,
      "status": "prepared",
      "start_date": "2026-11-15",
      "end_date": "2026-11-21",
      "max_total": 4,
      "max_daily": 2,
      "allowed_hours": [
        9,
        17
      ],
      "template_revision": "didactic-v4",
      "items": [
        {
          "id": "camara:1",
          "version": "v"
        }
      ]
    },
    [
      {
        "status": "queued"
      }
    ],
    "2026-11-16T12:20:00Z",
    "true",
    "observe"
  ],
  [
    "failure",
    {
      "published": [],
      "pending": [
        {
          "id": "camara:1",
          "version": "v",
          "status": "ready",
          "template_revision": "didactic-v4"
        }
      ]
    },
    {
      "schema": 1,
      "status": "prepared",
      "start_date": "2026-11-15",
      "end_date": "2026-11-21",
      "max_total": 4,
      "max_daily": 2,
      "allowed_hours": [
        9,
        17
      ],
      "template_revision": "didactic-v4",
      "items": [
        {
          "id": "camara:1",
          "version": "v"
        }
      ]
    },
    [
      {
        "status": "completed",
        "event": "schedule",
        "created_at": "2026-11-16T12:12:00Z",
        "conclusion": "failure"
      }
    ],
    "2026-11-16T12:30:00Z",
    "true",
    "attention"
  ],
  [
    "duplicate",
    {
      "published": [
        {
          "id": "camara:2",
          "version": "v",
          "published_at": "2026-11-16T09:15:00-03:00"
        }
      ],
      "pending": [
        {
          "id": "camara:1",
          "version": "v",
          "status": "ready",
          "template_revision": "didactic-v4"
        }
      ]
    },
    {
      "schema": 1,
      "status": "prepared",
      "start_date": "2026-11-15",
      "end_date": "2026-11-21",
      "max_total": 4,
      "max_daily": 2,
      "allowed_hours": [
        9,
        17
      ],
      "template_revision": "didactic-v4",
      "items": [
        {
          "id": "camara:1",
          "version": "v"
        }
      ]
    },
    [],
    "2026-11-16T12:20:00Z",
    "true",
    "observe"
  ],
  [
    "expired",
    {
      "published": [],
      "pending": [
        {
          "id": "camara:1",
          "version": "v",
          "status": "ready",
          "template_revision": "didactic-v4"
        }
      ]
    },
    {
      "schema": 1,
      "status": "prepared",
      "start_date": "2026-11-15",
      "end_date": "2026-11-21",
      "max_total": 4,
      "max_daily": 2,
      "allowed_hours": [
        9,
        17
      ],
      "template_revision": "didactic-v4",
      "items": [
        {
          "id": "camara:1",
          "version": "v"
        }
      ]
    },
    [],
    "2026-11-22T12:20:00Z",
    "true",
    "observe"
  ],
  [
    "fallback",
    {
      "published": [],
      "pending": [
        {
          "id": "camara:1",
          "version": "v",
          "status": "ready",
          "template_revision": "didactic-v4"
        }
      ]
    },
    {
      "schema": 1,
      "status": "prepared",
      "start_date": "2026-11-15",
      "end_date": "2026-11-21",
      "max_total": 4,
      "max_daily": 2,
      "allowed_hours": [
        9,
        17
      ],
      "template_revision": "didactic-v4",
      "items": [
        {
          "id": "camara:1",
          "version": "v"
        }
      ]
    },
    [],
    "2026-11-16T21:25:00Z",
    "true",
    "dispatch"
  ],
  [
    "cooldown",
    {
      "published": [],
      "pending": [
        {
          "id": "camara:1",
          "version": "v",
          "status": "ready",
          "template_revision": "didactic-v4"
        }
      ]
    },
    {
      "schema": 1,
      "status": "prepared",
      "start_date": "2026-11-15",
      "end_date": "2026-11-21",
      "max_total": 4,
      "max_daily": 2,
      "allowed_hours": [
        9,
        17
      ],
      "template_revision": "didactic-v4",
      "items": [
        {
          "id": "camara:1",
          "version": "v"
        }
      ]
    },
    [
      {
        "status": "completed",
        "event": "workflow_dispatch",
        "created_at": "2026-11-16T12:16:00Z",
        "updated_at": "2026-11-16T12:19:00Z",
        "conclusion": "success"
      }
    ],
    "2026-11-16T12:20:00Z",
    "true",
    "observe"
  ],
  [
    "budget",
    {
      "published": [],
      "pending": [
        {
          "id": "camara:1",
          "version": "v",
          "status": "ready",
          "template_revision": "didactic-v4"
        }
      ]
    },
    {
      "schema": 1,
      "status": "prepared",
      "start_date": "2026-11-15",
      "end_date": "2026-11-21",
      "max_total": 4,
      "max_daily": 2,
      "allowed_hours": [
        9,
        17
      ],
      "template_revision": "didactic-v4",
      "items": [
        {
          "id": "camara:1",
          "version": "v"
        }
      ]
    },
    [
      {
        "status": "completed",
        "event": "workflow_dispatch",
        "created_at": "2026-11-16T12:21:00Z",
        "conclusion": "success"
      },
      {
        "status": "completed",
        "event": "workflow_dispatch",
        "created_at": "2026-11-16T12:38:00Z",
        "conclusion": "success"
      }
    ],
    "2026-11-16T13:20:00Z",
    "true",
    "attention"
  ]
];
for(const [name,s,p,r,t,g,expected] of cases)test(name,()=>assert.equal(decide(s,p,r,new Date(t),g).action,expected));

import {supervise, REVISION} from './src/index.mjs';
const T="github_pat_example_test_only";
const NOW=new Date("2026-11-27T16:05:00Z"); // 13h05 BRT, no publication
test("missing token produces precise stage and does not fetch",async()=>{
  const r=await supervise({},NOW);
  assert.equal(r.stage,"credential");
  assert.equal(r.reason,"missing_github_secret");
});
test("malformed token produces safe reason",async()=>{
  const r=await supervise({GITHUB_TOKEN:"not a token"},NOW);
  assert.equal(r.reason,"invalid_token_format");
});
test("read-only commissioning works outside normal windows",async()=>{
  const original=globalThis.fetch;
  const fixture=[null,prodState,prodPolicy];
  const calls=[];
  globalThis.fetch=async(url,opts)=>{
    calls.push({url,method:opts.method});
    const data=url.includes("/branches/")?{commit:{sha:"a".repeat(40)}}:
      url.includes("/contents/data/state.json")?{encoding:"base64",content:Buffer.from(JSON.stringify(fixture[1])).toString("base64")}:
      url.includes("/contents/data/multiformat_experiment.json")?{encoding:"base64",content:Buffer.from(JSON.stringify(fixture[2])).toString("base64")}:
      url.includes("/variables/")?{value:"true"}:{workflow_runs:[]};
    return Response.json(data);
  };
  try{
    const r=await supervise({GITHUB_TOKEN:T},NOW);
    assert.equal(r.revision,REVISION);
    assert.equal(r.github_read,"ok");
    assert.equal(r.reason,"outside_window");
    assert.equal(calls.length,5);
    assert(calls.every(x=>x.method==="GET"));
    const eligible=await supervise({GITHUB_TOKEN:T},new Date("2026-11-27T11:30:00Z"));
    assert.equal(eligible.would_dispatch,true);
    assert(calls.every(x=>x.method==="GET"));
  }finally{globalThis.fetch=original;}
});
test("HTTP status identifies denied variables endpoint without exposing response",async()=>{
  const original=globalThis.fetch;
  globalThis.fetch=async(url)=>{
    if(url.includes("/branches/"))return Response.json({commit:{sha:"a".repeat(40)}});
    if(url.includes("/variables/"))return new Response("fake secret "+T,{status:403});
    if(url.includes("/contents/"))return Response.json({encoding:"base64",content:"e30="});
    return Response.json({workflow_runs:[]});
  };
  try{
    const r=await supervise({GITHUB_TOKEN:T},NOW);
    assert.equal(r.stage,"publication_gate");
    assert.equal(r.reason,"github_http_403");
    assert(!JSON.stringify(r).includes(T));
  }finally{globalThis.fetch=original;}
});
test("network failure is classified without raw exception",async()=>{
  const original=globalThis.fetch;
  globalThis.fetch=async()=>{throw new TypeError("raw private error "+T);};
  try{
    const r=await supervise({GITHUB_TOKEN:T},NOW);
    assert.equal(r.stage,"branch");
    assert.equal(r.reason,"fetch_type_error");
    assert(!JSON.stringify(r).includes(T));
  }finally{globalThis.fetch=original;}
});

const prodPolicy={autonomy_contract:{carousel_narrative:{status:"enabled_after_ci",legacy_fallback:false}},status:"approved",max_spend_brl:0,start_date:"2026-11-18",daily_caps:{carousel:4,reel:1},pilot_transition:{authorized:true},owner_per_content_authorization:{decision:"authorized_by_owner_pending_operational_validation",max_spend_brl:0,daily_caps:{carousel:4,reel:1},carousel_ids:[],reel_ids:[],excluded_ids:["camara:9"]},criteria_authorization:{status:"enabled_after_ci",carousel:true},v6_authorization:{status:"enabled_after_ci",owner_profile_approved:true},approved_items:[{id:"reel:next",version:"v",format:"reel"}]};
const prodState={published:[],pending:[{id:"camara:8",version:"v",status:"ready",template_revision:PRODUCTION_CAROUSEL_REVISION}],reel_pending:[{id:"reel:next",version:"v",status:"ready",voice:"Algenib",visual_revision:"V6"}]};
for(const h of [8,11,14,17,20])test("production slot "+h,()=>assert.equal(decideProduction(prodState,prodPolicy,[],new Date(Date.UTC(2026,10,27,h+3,25)),"true").action,"dispatch"));
test("production min gap and no replay",()=>assert.equal(decideProduction({...prodState,published:[{published_at:"2026-11-27T16:48:00-03:00",format:"reel"}]},prodPolicy,[],new Date("2026-11-27T20:25:00Z"),"true").reason,"minimum_gap"));
test("production rejects excluded source",()=>assert.equal(decideProduction({...prodState,pending:[{...prodState.pending[0],id:"camara:9"}]},prodPolicy,[],new Date("2026-11-27T11:25:00Z"),"true").reason,"no_eligible_candidate"));
test("production requires explicit reel review",()=>assert.equal(decideProduction(prodState,{...prodPolicy,approved_items:[]},[],new Date("2026-11-27T17:25:00Z"),"true").reason,"no_eligible_candidate"));
test("production failure and transaction don't dispatch",()=>{const n=new Date("2026-11-27T11:25:00Z");assert.equal(decideProduction({...prodState,publishing:{id:"camara:8"}},prodPolicy,[],n,"true").reason,"transaction_requires_reconciliation");assert.equal(decideProduction(prodState,prodPolicy,[{status:"completed",event:"schedule",created_at:"2026-11-27T11:07:00Z",conclusion:"failure"}],n,"true").action,"attention")});

import {factoryDecision} from "./src/index.mjs";
const factoryNow=new Date("2026-11-27T12:25:00Z");
const factoryState={published:[],reel_pending:[]};
const factoryPolicy={status:"approved",max_spend_brl:0,v6_authorization:{status:"enabled_after_ci",owner_profile_approved:true,max_spend_brl:0}};
test("factory missing schedule and verified cost gate",()=>assert.equal(factoryDecision(factoryState,factoryPolicy,[],factoryNow,"true").action,"dispatch"));
test("factory never runs on unverified cost",()=>assert.equal(factoryDecision(factoryState,factoryPolicy,[],factoryNow,"false").reason,"gemini_free_tier_unverified"));
test("factory one attempt daily",()=>assert.equal(factoryDecision(factoryState,factoryPolicy,[{status:"completed",event:"schedule",created_at:"2026-11-27T12:05:00Z",conclusion:"failure"}],factoryNow,"true").reason,"factory_attempt_already_recorded"));
test("factory does not render already queued reel",()=>assert.equal(factoryDecision({...factoryState,reel_pending:[{status:"ready"}]},factoryPolicy,[],factoryNow,"true").reason,"reel_already_queued"));
test("factory respects approved daily reel",()=>assert.equal(factoryDecision({...factoryState,published:[{format:"reel",published_at:"2026-11-27T08:30:00-03:00"}]},factoryPolicy,[],factoryNow,"true").reason,"reel_already_published"));

import {attestedFreeTier} from "./src/index.mjs";
const evidence={schema:1,status:"verified_free_tier",project:"FatoVia-TTS",billing:"not_configured_as_shown",max_spend_brl:0,model:"gemini-3.8-flash-tts",voice:"Algenib",key_suffix_sha256:"a".repeat(64)};
test("free evidence and veto",()=>{assert(attestedFreeTier(evidence));assert(!attestedFreeTier(evidence,"false"));assert(!attestedFreeTier({...evidence,status:"revoked"}));assert(!attestedFreeTier({...evidence,billing:"enabled"}));});

// Regression: production follows the exact revision required by Python.
test("watchdog production template equals publisher renderer revision",()=>{const python=readFileSync(new URL("../fatovia/carousel_guided.py",import.meta.url),"utf8");assert.equal(PRODUCTION_CAROUSEL_REVISION,python.match(/^REVISION\s*=\s*["']([^"']+)["']/m)?.[1]);});
test("guided recovery when first morning slot was fulfilled",()=>{const now=new Date("2026-11-28T20:25:00Z");const state={...prodState,published:[{id:"camara:old",version:"v",format:"carousel",published_at:"2026-11-28T08:20:31-03:00"}],pending:[{id:"camara:2658959",version:"312e525a513387",status:"ready",template_revision:PRODUCTION_CAROUSEL_REVISION}],reel_pending:[]};assert.equal(decideProduction(state,prodPolicy,[],now,"true").action,"dispatch");});
test("production does not recover retired template",()=>assert.equal(decideProduction({...prodState,pending:[{...prodState.pending[0],template_revision:"didactic-v4"}]},prodPolicy,[],new Date("2026-11-28T20:25:00Z"),"true").reason,"no_eligible_candidate"));
test("authorized civic candidate recovery uses same production template",()=>assert.equal(decideProduction({...prodState,pending:[{...prodState.pending[0],id:"civic:ipca"}]},prodPolicy,[],new Date("2026-11-28T20:25:00Z"),"true").action,"dispatch"));

test("uncertain item reserves original slot, never blocks unrelated item later",()=>{const hold={kind:"uncertain",resolution:null,held_at:"2026-11-29T08:35:00-03:00",transaction:{id:"camara:8",version:"v",format:"carousel",started_at:"2026-11-29T08:20:00-03:00"}};const s={...prodState,publication_holds:[hold],pending:[...prodState.pending,{...prodState.pending[0],id:"camara:123"}]};assert.equal(decideProduction(s,prodPolicy,[],new Date("2026-11-29T14:25:00Z"),"true").action,"dispatch");assert.equal(decideProduction({...s,pending:prodState.pending},prodPolicy,[],new Date("2026-11-29T20:25:00Z"),"true").reason,"no_eligible_candidate");assert.equal(decideProduction(s,prodPolicy,[],new Date("2026-11-29T11:35:00Z"),"true").reason,"slot_already_published");});
test("failed job with open transaction requests reconciliation only after cooldown",()=>{const s={...prodState,publishing:{id:"camara:8"}};const r=[{status:"completed",event:"workflow_dispatch",conclusion:"failure",created_at:"2026-11-29T11:20:00Z",updated_at:"2026-11-29T11:21:00Z"}];assert.equal(decideProduction(s,prodPolicy,r,new Date("2026-11-29T11:35:00Z"),"true").reason,"transaction_requires_reconciliation");assert.equal(decideProduction(s,prodPolicy,r,new Date("2026-11-29T11:25:00Z"),"true").reason,"recent_attempt_cooldown");});

test("production uses only guided carousels, without depending on Reel availability",()=>{
 const now=new Date("2026-11-28T11:25:00Z");
 const s={...prodState,reel_pending:[]};
 const legacy={...s,pending:[{...s.pending[0],template_revision:"premium-editorial-v1"}]};
 const disabled={...prodPolicy,autonomy_contract:{}};
 assert.equal(decideProduction(s,prodPolicy,[],now,"true").action,"dispatch");
 assert.equal(decideProduction(s,disabled,[],now,"true").reason,"no_eligible_candidate");
 assert.equal(decideProduction(legacy,prodPolicy,[],now,"true").reason,"no_eligible_candidate");
 assert.equal(decideProduction(legacy,{...prodPolicy,autonomy_contract:{carousel_narrative:{status:"enabled_after_ci",legacy_fallback:true}}},[],now,"true").reason,"no_eligible_candidate");
 assert.equal(decideProduction({...prodState,pending:legacy.pending},disabled,[],new Date("2026-11-28T17:25:00Z"),"true").action,"dispatch");
});

import {ADAPTIVE_HANDOFF_REVISION} from "./src/index.mjs";
test("adaptive handoff is same revision as Python and policy",()=>{
  const python=readFileSync(new URL("../fatovia/adaptive_contract.py",import.meta.url),"utf8");
  const policy=JSON.parse(readFileSync(new URL("../data/multiformat_experiment.json",import.meta.url),"utf8"));
  assert.equal(ADAPTIVE_HANDOFF_REVISION,python.match(/^CONTRACT="([^"]+)"/m)?.[1]);
  assert.equal(ADAPTIVE_HANDOFF_REVISION,policy.autonomy_contract.adaptive_narrative.handoff_revision);
});
test("adaptive reel without matching handoff is isolated, carousels still recover",()=>{
  const id="reel:editorial-camara-123",item={...prodState.reel_pending[0],id,script_sha256:"a".repeat(64),manuscript_origin:"adaptive-contextual-v1"};
  const approval={...prodPolicy.approved_items[0],id};
  const policy={...prodPolicy,autonomy_contract:{...prodPolicy.autonomy_contract,adaptive_narrative:{handoff_revision:ADAPTIVE_HANDOFF_REVISION,guided_revision:"guided-narrative-v1",evidence_scheme:"numbered-source-spans-v1",perspective_policy:"contextual-counterpoint-v1"}},approved_items:[approval]};
  const s={...prodState,reel_pending:[item]};
  assert.equal(decideProduction(s,policy,[],new Date("2026-11-27T17:25:00Z"),"true").reason,"no_eligible_candidate");
  assert.equal(decideProduction(s,policy,[],new Date("2026-11-27T14:25:00Z"),"true").action,"dispatch");
  const seal={revision:ADAPTIVE_HANDOFF_REVISION,guided_revision:"guided-narrative-v1",evidence_scheme:"numbered-source-spans-v1",id,version:item.version,script_sha256:item.script_sha256,plan_sha256:"b".repeat(64),review_sha256:"c".repeat(64),caption_sha256:"d".repeat(64),source_sha256:"e".repeat(64)};
  assert.equal(decideProduction({...s,reel_pending:[{...item,adaptive_handoff:seal}]},{...policy,approved_items:[{...approval,adaptive_handoff:seal}]},[],new Date("2026-11-27T17:25:00Z"),"true").action,"dispatch");
});

test("adaptive factory refuses divergent author budgets and still avoids repeat dispatches",()=>{
  const policy={...factoryPolicy,autonomy_contract:{adaptive_narrative:{guided_revision:"guided-narrative-v1",evidence_scheme:"numbered-source-spans-v1",perspective_policy:"contextual-counterpoint-v1",matrices:["perspectives","discovery","perception_reality","domino","investigation"],max_author_calls:2,author_models:["gemini-3.5-flash-lite","gemini-3.8-flash"]}}};
  assert.equal(factoryDecision(factoryState,policy,[],factoryNow,"true").action,"dispatch");
  assert.equal(factoryDecision(factoryState,{...policy,autonomy_contract:{adaptive_narrative:{...policy.autonomy_contract.adaptive_narrative,max_author_calls:3}}},[],factoryNow,"true").reason,"invalid_adaptive_author_budget");
  assert.equal(factoryDecision(factoryState,policy,[{event:"schedule",status:"completed",created_at:"2026-11-27T12:05:00Z",conclusion:"failure"}],factoryNow,"true").reason,"factory_attempt_already_recorded");
});

import {carouselAuthorDecision} from "./src/index.mjs";
const authorNow=new Date("2026-12-03T12:10:00Z");
const authorPolicy={status:"approved",max_spend_brl:0,autonomy_contract:{carousel_narrative:{status:"enabled_after_ci",legacy_fallback:false,max_spend_brl:0,max_author_calls_per_day:1}}};
test("missing carousel schedule starts only when free with no daily reservation",()=>{
 assert.equal(carouselAuthorDecision(authorPolicy,[],[],authorNow,"true").action,"dispatch");
 for (const status of ["reserved","completed","failed"])assert.equal(carouselAuthorDecision(authorPolicy,[{day:"2026-12-03",status}],[],authorNow,"true").reason,"carousel_author_already_reserved");
 assert.equal(carouselAuthorDecision(authorPolicy,[],[],authorNow,"false").reason,"gemini_free_tier_unverified");
 assert.equal(carouselAuthorDecision({ ...authorPolicy,autonomy_contract:{}},[],[],authorNow,"true").action,"attention");
 assert.equal(carouselAuthorDecision(authorPolicy,[],[],new Date("2026-12-03T13:10:00Z"),"true").action,"observe");
});
test("author cron recovery does not race a run or exceed bounded dispatch budget",()=>{
 const old={event:"workflow_dispatch",created_at:"2026-12-03T09:05:00Z",status:"completed"};
 assert.equal(carouselAuthorDecision(authorPolicy,[],[{...old,status:"in_progress"}],authorNow,"true").reason,"carousel_author_active");
 assert.equal(carouselAuthorDecision(authorPolicy,[],[old,{...old,created_at:"2026-12-03T09:15:00Z"}],authorNow,"true").reason,"carousel_author_dispatch_budget");
 assert.equal(carouselAuthorDecision(authorPolicy,[],[{...old,created_at:"2026-12-03T12:05:00Z"}],authorNow,"true").reason,"carousel_author_cooldown");
 assert.equal(carouselAuthorDecision(authorPolicy,null,[],authorNow,"true").action,"attention");
});
test("author can recover alongside an unchanged Reel decision",()=>{
 assert.equal(carouselAuthorDecision(authorPolicy,[],[],authorNow,"true").action,"dispatch");
 assert.equal(factoryDecision(factoryState,factoryPolicy,[],authorNow,"true").reason,"outside_factory_recovery_window");
 assert.equal(decideProduction(prodState,prodPolicy,[],new Date("2026-12-03T17:25:00Z"),"true").action,"dispatch");
});

import {onEdition} from './src/index.mjs';
test("Muse desk does not reassign copy when the legacy author misses a run",()=>{
  assert.equal(carouselAuthorDecision({...authorPolicy,editorial_desk:"Muse/Politizei"},[],[],authorNow,"true").reason,"politizei_external_editor");
});
test("only the matching BRT edition is eligible for recovery",()=>{
  const day="2026-12-19";
  const politizei={editor:"Muse",space:"Politizei",date:day,format:"reel",binding:"c".repeat(64),source_sha256:"a".repeat(64)};
  assert.equal(onEdition({politizei},"reel",day),true);
  assert.equal(onEdition({politizei},"reel","2026-12-20"),false);
  assert.equal(onEdition({guided_carousel:{politizei}},"carousel",day),false);
  assert.equal(onEdition({guided_carousel:{politizei:{...politizei,format:"carousel"}}},"carousel",day),true);
});

import {reviewedMuse} from './src/index.mjs';
test('Politizei: flexible Muse recovery only for a valid unpublished receipt and remaining quota',()=>{
 const day="2026-12-21", now=new Date(day+"T14:25:00-03:00");
 const policy=JSON.parse(readFileSync(new URL("../data/multiformat_experiment.json",import.meta.url)));
 const row={slug:"Test",publish_allowed:false,day,format:"reel",problems:[]};
 const receipt={manifest_sha256:"a".repeat(64),run_id:1,version:"b".repeat(14)};
 const review={...receipt,reviewer:"fatovia_supervisor",checked_at:day+"T11:00:00-03:00",decision:"approved",criteria:{facts:true,stage:true,caption:true,media:true,neutrality:true,brand:true,audio:true,sync:true}};
 const candidate=reviewedMuse(row,receipt,review,day,"reel",now);
 const snapshot={pending:[],reel_pending:[],published:[]};
 const decide=(p={},t=now)=>decideProduction({...snapshot,...p},policy,[],t,"true",[candidate]);
 assert.equal(decideProduction(snapshot,policy,[],now,"true").reason,"no_eligible_candidate");
 assert.equal(decide().action,"dispatch");
 assert.equal(decide({published:[{...candidate,version:"old",published_at:"2026-12-20T14:20:00-03:00"}]}).action,"observe");
 assert.equal(decide({published:[{format:"carousel",published_at:day+"T14:20:00-03:00"}]}).action,"dispatch");
 assert.equal(decide({published:[{id:"other-reel",format:"reel",published_at:day+"T14:20:00-03:00"}]}).action,"observe");
 assert.equal(decide({},new Date(day+"T15:50:00-03:00")).action,"dispatch");
 assert.equal(decide({publication_holds:[{kind:"uncertain",held_at:now.toISOString(),transaction:{...candidate,started_at:"2026-12-20T14:25:00-03:00"}}]}).action,"observe");
 for(const change of [{decision:"rejected"},{criteria:{...review.criteria,sync:false}},{manifest_sha256:"c".repeat(64)},{checked_at:"2026-12-20T12:00:00Z"}]){
  assert.equal(reviewedMuse(row,receipt,{...review,...change},day,"reel",now),null);
 }
});

test("14h replay with real Muse receipt: absent primary, two supervisors, one recovery while first is visible",async(t)=>{
  const date="2026-12-21", now=new Date(date+"T14:25:00-03:00");
  const data=(p)=>JSON.parse(readFileSync(new URL("../"+p,import.meta.url)));
  const wf="/actions/workflows/publish.yml";
  const initial=data("data/state.json");
  const state={...initial,publishing:null,published:initial.published.filter(p=>p.published_at<date),publication_holds:[]};
  const ref="a".repeat(40);
  let dispatches=0, requests=[];
  t.mock.method(globalThis,"fetch",async(url,req)=>{
    const u=new URL(url), p=u.pathname.split("/Fatovia")[1];
    requests.push([p,req.method]);
    let body;
    if(p==="/branches/main")body={commit:{sha:ref}};
    else if(p==="/actions/variables/IG_PUBLISH_ENABLED")body={value:"true"};
    else if(p===wf+"/runs")body={workflow_runs:dispatches===0?[]:[{status:"queued"}]};
    else if(p===wf+"/dispatches"){
      assert.equal(req.method,"POST");
      assert.deepEqual(JSON.parse(req.body),{ref:"main"});
      dispatches++;
      return new Response(null,{status:204});
    } else if(p.startsWith("/contents/")){
      assert.equal(u.searchParams.get("ref"),ref);
      const key=p.slice("/contents/".length);
      try{body={encoding:"base64",content:Buffer.from(JSON.stringify(key==="data/state.json"?state:data(key))).toString("base64")};}
      catch(e){if(e.code!=="ENOENT")throw e;return new Response(null,{status:404});}
    } else throw new Error("unexpected request "+p);
    return Response.json(body);
  });
  const env={GITHUB_TOKEN:"offline_test",WATCHDOG_MODE:"active"};
  assert.equal((await supervise({...env,WATCHDOG_MODE:"observe"},now)).would_dispatch,true);
  assert.equal(dispatches,0);
  assert.equal((await supervise(env,now)).action,"dispatch_requested");
  assert.equal((await supervise(env,now,{repositoryGate:"true"})).reason,"workflow_active");
  assert.equal(dispatches,1);
  assert.equal((await supervise(env,new Date(date+"T15:25:00-03:00"))).reason,"workflow_active");
  assert.equal(requests.some(([p])=>p.includes("reel-factory")||p.includes("carousel-author")),false);
});

test("both supervisors may dispatch under stale shared history; workflow serializes the definitive Meta send",()=>{
  const workflow=readFileSync(new URL("../.github/workflows/publish.yml",import.meta.url),"utf8");
  assert.match(workflow,/group: fatovia-state\n  cancel-in-progress: false/);
  assert.match(workflow,/ref: main\n          persist-credentials: true/);
  assert.ok(workflow.indexOf("Persistir checkpoint definitivo")<workflow.indexOf("python -m fatovia.publisher publish_staged"));
  assert.equal(workflow.match(/python -m fatovia.publisher publish_staged/g)?.length,1);
  assert.match(workflow,/Conciliar transacao anterior sem novo POST/);
});

test("Muse watchdog polls ten minutes after each publisher poll without fixed hours",()=>{
 const worker=JSON.parse(readFileSync(new URL("../wrangler.jsonc",import.meta.url),"utf8"));
 const workflow=readFileSync(new URL("../.github/workflows/publish.yml",import.meta.url),"utf8");
 const deployed=JSON.parse(readFileSync(new URL("./wrangler.jsonc",import.meta.url),"utf8"));
 assert.deepEqual({...deployed,main:"watchdog/"+deployed.main},worker);
 assert.deepEqual(worker.triggers.crons,["17,37,57 * * * *"]);
 assert.match(workflow,/cron: "7,27,47 \* \* \* \*"/);
 assert.equal(worker.previews.vars.WATCHDOG_MODE,"observe");
 assert.equal(worker.previews.vars.AUDIT_RECOVERY_MODE,"observe");
});
