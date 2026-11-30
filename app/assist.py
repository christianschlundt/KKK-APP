"""Deterministic follow-up questions and user-supplied shopping comparisons."""
from datetime import date
from itertools import combinations
from . import engine

def questions(draft):
    q=[]
    if not draft.get('destination'):q.append('Wohin geht die Reise?')
    if not draft.get('start') or not draft.get('end'):q.append('Wann beginnt und endet die Reise?')
    elif date.fromisoformat(draft['end'])<date.fromisoformat(draft['start']):q.append('Bitte korrigiere den Reisezeitraum.')
    if not draft.get('occasions'):q.append('Welche Aktivitäten und Dresscodes sind geplant?')
    q.extend(['Welche Taschen, Leergewichte und Gepäckgrenzen gelten für Hin- und Rückflug?','Welche Teile müssen mit, und wann kannst du waschen?'])
    return {'questions':q,'billable_calls':0}

def compare(items, products, budget):
    def looks(rows):
        return {tuple(sorted(i['id'] for i in o)) for o in engine.candidates(rows,'casual') if engine.style_score(o,{})>=-3}
    baseline=looks(items); rankings=[]
    for group in [*( (p,) for p in products),*combinations(products,2)]:
        cost=sum(p['price_cents'] for p in group)
        if cost>budget:continue
        new=looks(items+[{**p['item'],'id':'candidate-'+str(p['index'])} for p in group])-baseline
        rankings.append({'products':[p['index'] for p in group],'cost_cents':cost,'new_looks':len(new),'examples':[list(x) for x in sorted(new)[:5]]})
    return {'baseline':len(baseline),'rankings':sorted(rankings,key=lambda x:(-x['new_looks'],x['cost_cents'],x['products']))[:5],'billable_calls':0,'note':'Nutzerangaben; keine Live-Preise, keine Passformgarantie; begrenzte regelbasierte Kandidaten.'}
