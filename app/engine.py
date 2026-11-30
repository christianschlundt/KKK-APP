"""Bounded deterministic planning. No LLM. Weight/volume packing via HiGHS MILP."""
from itertools import product,combinations,combinations_with_replacement
from collections import Counter
from math import prod
import numpy as np
from scipy.optimize import milp, Bounds, LinearConstraint
from scipy.sparse import lil_matrix
NEUTRAL={'white','black','grey','gray','navy','beige','weiß','weiss','schwarz','grau','dunkelblau'}
def style_score(opt,occ):
    colors={i.get('color','').lower() for i in opt}-{''}; patterns=sum(i.get('pattern','unknown') in ('stripe','check','print') for i in opt)
    return 3*sum(i.get('preference',0) for i in opt)-4*max(0,len(colors-NEUTRAL)-1)-3*max(0,patterns-1)+2*sum(i.get('style')==occ.get('style') and occ.get('style')!='any' for i in opt)
def candidates(items,dress,occ=None):
    occ=occ or {}; groups={k:[] for k in ('top','bottom','shoes','dress','outer')}; temp=occ.get('temperature')
    for i in items:
        if i['category'] not in groups or not i.get('wearable',True) or (dress=='formal' and not i.get('formal')): continue
        if temp is not None and not i.get('min_temp',-30)<=temp<=i.get('max_temp',50): continue
        if occ.get('style','any')!='any' and i.get('style','any') not in ('any',occ['style']): continue
        groups[i['category']].append(i)
    # Bounded deterministic prefilter; disclose heuristic, no global outfit optimum.
    for k in groups: groups[k]=sorted(groups[k],key=lambda i:(-i.get('preference',0),i['grams'],i['id']))[:16]
    need_outer=occ.get('rain',False) or (temp is not None and temp<12)
    outer=[i for i in groups['outer'] if not occ.get('rain') or i.get('rainproof')] if need_outer else [None]
    for opt in (*product(groups['top'],groups['bottom'],groups['shoes']),*product(groups['dress'],groups['shoes'])):
        for layer in outer: yield list(opt)+([layer] if layer else [])
def plan(items,occasions,laundry_days=(),unavailable=None,reserve_formal=False):
    used=set(); counts=Counter(); last_day=None; result={}; unavailable=unavailable or {}
    for idx,occ in sorted(enumerate(occasions),key=lambda p:(p[1].get('day',0),p[0])):
        day=occ.get('day',0)
        if last_day is not None and any(last_day<d<=day for d in laundry_days): counts.clear()
        last_day=day
        allowed=[i for i in items if i['id'] not in unavailable or (unavailable[i['id']] is not None and day>=unavailable[i['id']])]
        allowed=[i for i in allowed if counts[i['id']]<i.get('wears',30)]
        def score(opt):
            new=[i for i in opt if i['id'] not in used]
            next_wash=min((d for d in laundry_days if d>day),default=10000)
            future_formal=sum(o['dress']=='formal' and day<=o.get('day',0)<next_wash and (o.get('day',0),j)>(day,idx) for j,o in enumerate(occasions)) if reserve_formal and occ['dress']!='formal' else 0
            scarce=sum(i.get('formal',False) and i.get('wears',30)-counts[i['id']]<=future_formal for i in opt)
            return (len(new)*5+sum(i['grams'] for i in new)/500-style_score(opt,occ)+scarce*1000,len(new),tuple(i['id'] for i in opt))
        choice=min(candidates(allowed,occ['dress'],occ),key=score,default=[]); ids=[i['id'] for i in choice]; used.update(ids); counts.update(ids)
        result[idx]={'occasion':occ['name'],'dress':occ['dress'],'day':day,'ids':ids,'gap':not bool(ids),'style_score':style_score(choice,occ)}
    return [result[i] for i in range(len(occasions))]
def ordered_dimensions(row):
    dims = row.get('dimensions_cm')
    return sorted(dims) if dims else None

def fits_dimensions(item_edges, bag_edges):
    if item_edges is None or bag_edges is None:
        return True
    return all(edge <= limit for edge, limit in zip(item_edges, bag_edges))

def packing(items,bags,ids,required=(),worn=(),return_flight=False,preferred_assignment=None):
    by_id={i['id']:i for i in items}; selected=set(ids)|set(required); worn={i for i in set(worn)&selected if i in by_id and by_id[i].get('wearable',True) and by_id[i]['category']!='other'}; unknown=sorted(selected-set(by_id)); rows=[by_id[i] for i in sorted(selected-worn) if i in by_id]; n=len(rows); m=len(bags)
    remaining={b['id']:(b.get('return_limit') or b['limit'] if return_flight else b['limit'])-b['tare'] for b in bags}; volumes={b['id']:b.get('volume_ml') for b in bags}; assigned={}; status='optimal'
    item_edges = {row['id']: ordered_dimensions(row) for row in rows}
    bag_edges = {bag['id']: ordered_dimensions(bag) for bag in bags}
    if n and m:
        # Protect required and total counts before retaining placements and favoring cabin weight.
        mat=lil_matrix((n+2*m,n*m)); upper=np.array([1]*n+list(remaining.values())+[v if v is not None else 1e12 for v in volumes.values()],dtype=float); cost=[]; cap=[]
        preferred_assignment = preferred_assignment or {}
        hand_weight_bound = sum(i['grams'] for i in rows) + 1
        stay_bonus = hand_weight_bound if preferred_assignment else 0
        packed_bonus = n * stay_bonus + hand_weight_bound
        mandatory = (n + 1) * packed_bonus
        for k,i in enumerate(rows):
            for j,b in enumerate(bags):
                x=k*m+j; mat[k,x]=1; mat[n+j,x]=i['grams']; mat[n+m+j,x]=i.get('volume_ml') or 0
                score = packed_bonus
                if i['id'] in required:
                    score += mandatory
                if preferred_assignment.get(i['id']) == b['id']:
                    score += stay_bonus
                if b['kind'] in ('hand', 'personal'):
                    score += i['grams']
                cost.append(-score)
                cap.append(int(fits_dimensions(item_edges[i['id']], bag_edges[b['id']])))
        r=milp(np.array(cost,dtype=float),integrality=np.ones(n*m),bounds=Bounds(np.zeros(n*m),np.array(cap)),constraints=LinearConstraint(mat.tocsr(),-np.inf,upper),options={'time_limit':2.0,'mip_rel_gap':0.0})
        status='optimal' if r.status==0 else 'time_limit_or_solver_error'
        if r.x is not None:
            for k,i in enumerate(rows):
                for j,b in enumerate(bags):
                    if cap[k*m+j] and r.x[k*m+j]>.5 and remaining[b['id']]>=i['grams'] and (volumes[b['id']] is None or volumes[b['id']]>=(i.get('volume_ml') or 0)):
                        assigned[i['id']]=b['id']; remaining[b['id']]-=i['grams'];
                        if volumes[b['id']] is not None: volumes[b['id']]-=i.get('volume_ml') or 0
                        break
    elif n: status='no_bags'
    dimensions_unchecked = sorted(item for item, bag in assigned.items()
                                  if item_edges[item] is None or bag_edges[bag] is None)
    dimensions_too_large = sorted(item for item, edges in item_edges.items()
                                  if edges is not None and bag_edges and all(bag_edges.values())
                                  and not any(fits_dimensions(edges, limit) for limit in bag_edges.values()))
    return {'assigned':assigned,'worn':sorted(worn & set(by_id)),'unplaced':sorted((selected-worn-set(assigned))|set(unknown)),'remaining':remaining,'volume_remaining_ml':volumes,'volume_checked':bool(bags) and all(b.get('volume_ml') is not None for b in bags) and all(i.get('volume_ml') is not None for i in rows),'solver_status':status,
            'volume_note':'Volumensumme und Einzelmaße ergeben keine Aussage über die gemeinsame räumliche Anordnung.',
            'dimensions_unchecked':dimensions_unchecked,'dimensions_too_large':dimensions_too_large}
def rescue(items,occasions,actual,excluded=(),laundry_days=(),unavailable=None):
    return plan([i for i in items if i['id'] in actual and i['id'] not in excluded],occasions,laundry_days,unavailable)
def omit(items,outfits,removed):
    return {'affected':[o['occasion'] for o in outfits if removed in o['ids']],'saved_grams':next((i['grams'] for i in items if i['id']==removed),0)}
def souvenir(items,assignment,bag,extra,remaining):
    available=[i for i in items if assignment.get(i['id'])==bag and i['category'] in ('outer','top') and i.get('wearable',True)]
    choices=[[]]+[[i] for i in available]+[list(p) for p in combinations(available,2) if {i['category'] for i in p}=={'outer','top'}]
    choice=min(choices,key=lambda p:(max(0,extra-remaining-sum(i['grams'] for i in p)),len(p),sum(i['grams'] for i in p))) if extra>remaining else []
    relief=sum(i['grams'] for i in choice); return {'suggestion':choice[0]['id'] if choice else None,'suggestions':[i['id'] for i in choice],'relief_grams':relief,'overweight_grams':max(0,extra-remaining-relief),'verify_comfort_and_airline':True}
def kombi(items):
    baseline={tuple(sorted(i['id'] for i in opt)) for opt in candidates(items,'casual')}; possible=[]
    for a,b in combinations_with_replacement(('top','bottom','shoes','dress'),2):
        hyp=[{'id':f'new-{k}','category':c,'formal':False,'grams':200,'color':'navy','pattern':'plain'} for k,c in enumerate((a,b))]
        opts=[opt for opt in candidates(items+hyp,'casual') if any(i['id'].startswith('new-') for i in opt) and style_score(opt,{})>=-3]; new={tuple(sorted(i['id'] for i in opt)) for opt in opts}-baseline
        possible.append({'category':a,'categories':[a,b],'new_combinations':len(new),'examples':[list(x) for x in sorted(new)[:5]]})
    return sorted(possible,key=lambda x:(-x['new_combinations'],x['categories']))[:2]

def plan_with_bags(items,occasions,bags,required=(),worn=(),laundry_days=()):
    """Bounded repair of the outfit plan using actual bag assignment. No global optimum claimed."""
    required=set(required);worn=set(worn);by_id={i['id']:i for i in items}
    def evaluate(excluded,reserve_formal=False):
        outfits=plan([i for i in items if i['id'] not in excluded],occasions,laundry_days,reserve_formal=reserve_formal)
        ids={i for o in outfits for i in o['ids']}|worn
        p=packing(items,bags,ids,required,worn)
        missing=set(p['unplaced']);gaps=sum(o['gap'] or bool(missing.intersection(o['ids'])) for o in outfits)
        key=(len(missing&required),gaps,len(missing),sum(by_id[i]['grams'] for i in ids|required if i in by_id and i not in worn),-sum(o['style_score'] for o in outfits))
        return key,outfits,p
    best=evaluate(set()); initial=best[0]
    if any(o['gap'] for o in best[1]):
        alternate=evaluate(set(),True)
        if alternate[0]<best[0]:best=alternate
    if best[2]['unplaced']:
        selected={i for o in best[1] for i in o['ids']}-required-worn
        # At most six alternatives. No extra API calls, no recursive unbounded search.
        for ident in sorted(selected,key=lambda i:(-by_id[i]['grams'],i))[:6]:
            v=evaluate({ident})
            if v[0]<best[0]:best=v
    return {'outfits':best[1],'packing_preview':best[2],'improved':best[0]<initial,'method':'bounded packing-aware repair; not globally optimal'}
