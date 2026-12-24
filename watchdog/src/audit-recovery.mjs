// Lab: read-only decision for the EXISTING watchdog. Dispatch is not approval.
// Caller must read all files against the same pinned main SHA.
const hex=/^[0-9a-f]{64}$/;
export function decideAuditRecovery({day,now,policy,issue,proofs=[],retries=[],reviews=[],runs=[]}){
  const no=reason=>({action:"observe",reason});
  if(policy?.status!=="approved" || policy?.max_spend_brl!==0 || policy?.editorial_desk!=="Muse/Politizei")
    return no("policy");
  if(issue?.date!==day || issue?.author!=="Muse" || issue?.publish_allowed!==false || !Array.isArray(issue?.pieces))
    return no("edition");
  if(![proofs,retries,reviews,runs].every(Array.isArray))return no("snapshot");
  const time=Date.parse(now);
  if(!Number.isFinite(time))return no("clock");
  if(runs.some(r=>r.status!=="completed"))return no("audit_active");
  const due=[];
  for(const r of retries){
    const p=proofs.find(x=>x.slug===r.slug&&x.day===day);
    if(!p || p.schema!==1 || r.schema!==1 || p.publish_allowed!==false || r.publish_allowed!==false ||
      r.day!==day || !hex.test(r.manifest_sha256||"") || p.manifest_sha256!==r.manifest_sha256 ||
      !Number.isSafeInteger(p.run_id) || !hex.test(p.row_sha256||"") || !issue.pieces.some(x=>x.slug===r.slug))continue;
    if(reviews.some(x=>x.manifest_sha256===r.manifest_sha256&&["approved","rejected"].includes(x.decision)&&["fatovia_supervisor","independent_media_auditor"].includes(x.reviewer)))continue;
    const next=Date.parse(r.next_retry_at);
    const previous=Date.parse(r.recorded_at);
    if(!Number.isFinite(next)||!Number.isFinite(previous)||next<=previous||next>time)continue;
    // A previous audit after eligibility without a new durable receipt is
    // an observable blocked stage, not a reason to loop blind calls.
    if(runs.some(x=>Date.parse(x.created_at)>=next && x.status==="completed" && x.conclusion==="success" && (["schedule","push"].includes(x.event)|| (x.event==="workflow_dispatch"&&x.display_title===("Recuperar "+day+" "+r.slug+" "+r.manifest_sha256))))) {
      due.push({slug:r.slug,manifest_sha256:r.manifest_sha256,unrecorded:true});continue;
    }
    due.push({slug:r.slug,manifest_sha256:r.manifest_sha256,unrecorded:false});
  }
  const ready=due.filter(x=>!x.unrecorded);
  if(ready.length)return {action:"dispatch",reason:"exact_retry_due",pieces:ready};
  if(due.length)return {action:"attention",reason:"audit_completed_without_terminal_or_new_retry",pieces:due};
  return no("no_exact_retry_due");
}
