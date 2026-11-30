export const policies=['exact_per_cost','exact_blind','surrogate_per_cost','surrogate_blind','cyclic','least_spend','entropy_per_cost'];
export function compare(data,budget,limit,scope){
 if(!Number.isFinite(budget)||budget<0||budget>256||!Number.isFinite(limit)||limit<0||limit>1||scope!=='all'&&!(scope in data.regimes))throw Error('Invalid budget review');
 const regimes=scope==='all'?Object.keys(data.regimes):[scope];
 return policies.map(policy=>{const views=regimes.map(regime=>{const saved=data.regimes[regime][policy],point=saved.cost_curve.filter(p=>p.cost<=budget).at(-1);if(!point)throw Error('Missing checkpoint');return {regime,checkpoint_cost:point.cost,mean_loss:point.mean_loss,trajectories:saved.trajectories,terminal_noncoverage:saved.noncoverage,terminal_noncoverage_upper95:saved.noncoverage_upper95,terminal_empty_sets:saved.empty_sets};});const worst_mean_loss=Math.max(...views.map(v=>v.mean_loss));return {policy,worst_mean_loss,meets:worst_mean_loss<=limit,views};});
}
export function packet(data,budget,limit,scope,decision,notes=''){
 if(!['inspect saved allocation','design prospective comparison','defer'].includes(decision))throw Error('Invalid decision');
 return {schema:'budget-allocation-review-v2',scope:'Retrospective screening on authored simulations; not a deployment guarantee or new experiment',budget,max_mean_loss:limit,regime_scope:scope,comparisons:compare(data,budget,limit,scope),reviewer_decision:decision,notes,study_sha256:data.study_sha256,primary:data.primary,bootstrap_interval95:data.bootstrap_interval95,limits:['Current-wealth sets can widen; no running-intersection smoothing','Terminal coverage is separate from earlier-budget loss','All six original controls retained; strongest primary comparison remains negative']};
}
