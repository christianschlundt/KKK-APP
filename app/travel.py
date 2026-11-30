"""Deterministic trip editing and weather application, no language model."""
from datetime import date,timedelta
from collections import Counter
from . import engine,weather
from .schemas import WeatherQuery,Trip
class TravelError(ValueError):pass

def worn_valid(items,ids):
    by_id={i['id']:i for i in items}
    return all(i in by_id and by_id[i].get('wearable',True) and by_id[i]['category']!='other' for i in ids)

def outfits_valid(t,outfits):
    counts=Counter(); last=None; by_id={i['id']:i for i in t['items_snapshot']}
    for idx,occ in sorted(enumerate(t['occasions']),key=lambda p:(p[1].get('day',0),p[0])):
        day=occ.get('day',0)
        if last is not None and any(last<d<=day for d in t.get('laundry_days',[])):counts.clear()
        last=day; ids=outfits[idx]['ids']
        if not ids:continue
        if len(set(ids))!=len(ids) or not set(ids)<=set(by_id):raise TravelError('Outfit enthält unbekannte oder doppelte Teile.')
        if any(counts[i]>=by_id[i].get('wears',30) for i in ids):raise TravelError('Tragegrenze überschritten; Waschmöglichkeit oder andere Kombination wählen.')
        counts.update(ids)

def alternatives(t,number,limit=10):
    if not 1<=number<=len(t['occasions']):raise TravelError('Unbekannte Outfit-Nummer.')
    occ=t['occasions'][number-1];by_id={i['id']:i for i in t['items_snapshot']}
    used={i for j,o in enumerate(t['outfits']) if j!=number-1 for i in o['ids']}
    choices=[]
    for opt in engine.candidates(t['items_snapshot'],occ['dress'],occ):
        ids=[i['id'] for i in opt];score=engine.style_score(opt,occ)
        result={'occasion':occ['name'],'dress':occ['dress'],'day':occ.get('day',0),'ids':ids,'gap':False,'style_score':score}
        proposed=[*t['outfits']];proposed[number-1]=result
        try:outfits_valid(t,proposed)
        except TravelError:continue
        new=set(ids)-used; choices.append((len(new)*5+sum(by_id[i]['grams'] for i in new)/500-score,tuple(ids),result))
    choices.sort(key=lambda x:(x[0],x[1]));return [r for _,_,r in choices[:limit]]

def apply_outfit(t,number,ids):
    if not 1<=number<=len(t['occasions']):raise TravelError('Unbekannte Outfit-Nummer.')
    if len(set(ids))!=len(ids):raise TravelError('Doppelte Teile.')
    occ=t['occasions'][number-1];opt=next((x for x in engine.candidates(t['items_snapshot'],occ['dress'],occ) if set(i['id'] for i in x)==set(ids)),None)
    if opt is None:raise TravelError('Kombination passt nicht zu Kategorie, Anlass oder Wetter.')
    proposed=[*t['outfits']];proposed[number-1]={'occasion':occ['name'],'dress':occ['dress'],'day':occ.get('day',0),'ids':[i['id'] for i in opt],'gap':False,'style_score':engine.style_score(opt,occ)}
    outfits_valid(t,proposed); t['outfits']=proposed
    invalidate(t);return preview(t)

def replace_actual(trip, ids):
    trip['actual'] = list(dict.fromkeys(ids))
    retained = set(trip['actual'])
    overrides = {item: bag for item, bag in trip.get('actual_bags', {}).items() if item in retained}
    if overrides:
        trip['actual_bags'] = overrides
    else:
        trip.pop('actual_bags', None)

def invalidate(t):
    t['approved']=False;t['actual']=[];t.pop('packing',None);t.pop('actual_bags',None)

def preview(t):
    ids={i for o in t['outfits'] for i in o['ids']}|set(t.get('worn',[]))
    return engine.packing(t['items_snapshot'],t['bags'],ids,t['required'],t.get('worn',[]))

def available_hand_items(trip, actual_only):
    hand_bags = {bag['id'] for bag in trip['bags'] if bag['kind'] in ('hand', 'personal')}
    assigned = trip['packing']['assigned']
    if actual_only:
        actual_bags = trip.get('actual_bags', {})
        assigned = {item: actual_bags.get(item, assigned[item]) for item in trip['actual'] if item in assigned}
    hand_items = {item for item, bag in assigned.items() if bag in hand_bags}
    return hand_items | set(trip.get('worn', []))

def return_preview(trip):
    outbound = trip['packing']
    assigned = outbound['assigned']
    worn = set(outbound.get('worn', []))
    selected = set(assigned) | worn
    packing = engine.packing(
        trip['items_snapshot'], trip['bags'], selected, set(trip['required']) & selected,
        worn, return_flight=True, preferred_assignment=assigned,
    )
    return {
        'basis': 'Freigegebene Hinflugbelegung und am Körper getragene Teile',
        'packing': packing,
        'moved': [
            {'item': item, 'from_bag': assigned[item], 'to_bag': bag}
            for item, bag in sorted(packing['assigned'].items()) if assigned[item] != bag
        ],
        'outbound_unplaced': outbound['unplaced'],
    }

def clone_body(t,start,end):
    fields={k:t[k] for k in ('destination','occasions','bags','required','worn','laundry_days','stations') if k in t}
    fields.update(start=start,end=end)
    # Old weather is not a forecast for the new trip.
    fields['occasions']=[{**o,'temperature':None,'rain':False} for o in fields['occasions']]
    try:return Trip.model_validate(fields)
    except ValueError as e:raise TravelError('Neue Reisedaten decken nicht alle übernommenen Tage ab.') from e

def station_forecasts(t,coords):
    start=date.fromisoformat(t['start']);end=date.fromisoformat(t['end'])
    stations=t.get('stations') or [{'name':t['destination'],'first_day':0,'last_day':(end-start).days}]
    if len(coords)!=len(stations) or {x.index for x in coords}!=set(range(len(stations))):raise TravelError('Für jede Station genau eine Koordinate angeben.')
    # No ambiguous weather assignment at overlaps.
    occupied=set()
    for st in stations:
        days=set(range(st['first_day'],st['last_day']+1))
        if days&occupied:raise TravelError('Stationstage überschneiden sich; Wetterzuordnung nicht eindeutig.')
        occupied.update(days)
    forecasts={};sources=[]
    for loc in sorted(coords,key=lambda x:x.index):
        st=stations[loc.index];a=start+timedelta(days=st['first_day']);b=start+timedelta(days=st['last_day'])
        f=weather.forecast(WeatherQuery(latitude=loc.latitude,longitude=loc.longitude,start=a,end=b,confirmed=True));sources.append({'station':st['name'],'from':str(a),'to':str(b),'source':f['source']})
        expected={str(a+timedelta(days=j)) for j in range((b-a).days+1)}
        if {d['date'] for d in f['days']}!=expected or len(f['days'])!=len(expected):raise TravelError('Unvollständige Wetterdaten; nichts geändert.')
        for d in f['days']:
            if any(type(d.get(k)) not in (int,float) for k in ('min_c','max_c','rain_probability_pct')) or not -60<=d['min_c']<=d['max_c']<=70 or not 0<=d['rain_probability_pct']<=100:raise TravelError('Ungültige Wetterdaten; nichts geändert.')
            forecasts[(date.fromisoformat(d['date'])-start).days]=d
    return forecasts,sources

def apply_weather(t,forecasts,sources):
    for occ in t['occasions']:
        day=occ.get('day',0)
        if day in forecasts:
            d=forecasts[day];occ['temperature']=round((d['min_c']+d['max_c'])/2,1);occ['rain']=d['rain_probability_pct']>=50
    t['weather_sources']=sources;t['weather_assumption']='Tagesmittel aus Min/Max; Regen ab 50%; nicht stündlich, nicht garantiert.'
    t['outfits']=engine.plan_with_bags(t['items_snapshot'],t['occasions'],t['bags'],t['required'],t.get('worn',[]),t.get('laundry_days',[]))['outfits'];invalidate(t)
