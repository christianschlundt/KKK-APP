import json
from datetime import date,timedelta
import pytest
from app import travel,engine,storage,weather
from test_v04 import env,client

@pytest.fixture
def trip():
    c=client();ids=[]
    for name,cat in [('Hemd','top'),('Shirt','top'),('Hose','bottom'),('Schuhe','shoes'),('Buch','other')]:
        r=c.post('/api/items',json={'name':name,'category':cat,'grams':200,'source':'measured','wearable':cat!='other'});assert r.status_code==200;ids.append(r.json()['id'])
    start=date.today();end=start+timedelta(days=2)
    body={'destination':'Paris','start':str(start),'end':str(end),'occasions':[{'name':'Stadt','day':0},{'name':'Museum','day':2}], 'bags':[{'id':'h','kind':'hand','limit':5000,'tare':1000}], 'stations':[{'name':'Paris','first_day':0,'last_day':0},{'name':'Lyon','first_day':1,'last_day':2}]}
    r=c.post('/api/trips',json=body);assert r.status_code==200,r.text
    return c,r.json(),ids,body

def test_change_and_reapprove(trip):
    c,t,ids,_=trip;u='/api/trips/'+t['id'];assert c.post(u+'/approve',json={'ids':[]}).status_code==200
    alternatives=c.get(u+'/alternatives/1').json();assert len(alternatives)==2
    new=next(o for o in alternatives if o['ids']!=t['outfits'][0]['ids']);r=c.post(u+'/outfit/1',json={'ids':new['ids']});assert r.status_code==200,r.text;v=r.json();assert not v['trip']['approved'];assert v['trip']['outfits'][0]['ids']==new['ids'];assert not v['trip']['actual'];assert 'packing' not in v['trip'];assert not v['packing_preview']['unplaced'];assert c.post(u+'/approve',json={'ids':[]}).status_code==200
@pytest.mark.parametrize('which', ['bad','duplicate','other','missing'])
def test_bad_outfit(trip,which):
    c,t,ids,_=trip; choices={'bad':['x','y'],'duplicate':[ids[0],ids[0]],'other':[ids[0],ids[4]],'missing':[ids[0],ids[2]]};assert c.post('/api/trips/'+t['id']+'/outfit/1',json={'ids':choices[which]}).status_code==400

def test_worn_utensil(trip):
    c,t,ids,b=trip;assert c.post('/api/trips',json={**b,'worn':[ids[4]]}).status_code==400
    p=engine.packing(t['items_snapshot'],t['bags'],[ids[4]],worn=[ids[4]]);assert ids[4] in p['assigned'] and not p['worn']
def test_copy(trip):
    c,t,_,_=trip;u='/api/trips/'+t['id'];r=c.post(u+'/clone',json={'start':'2027-02-01','end':'2027-02-03'});assert r.status_code==200,r.text;v=r.json();assert v['id']!=t['id'] and not v['approved'];assert len(c.get('/api/state').json()['trips'])==2
    assert c.post(u+'/clone',json={'start':'2027-02-01','end':'2027-02-01'}).status_code==400

def mock_weather(monkeypatch,mode='ok'):
    calls=[]
    def forecast(q):
        calls.append(q); days=[{'date':str(q.start+timedelta(days=j)),'min_c':20,'max_c':24,'rain_probability_pct':0} for j in range((q.end-q.start).days+1)]
        if mode=='bad':days[0]['min_c']=None
        if mode=='partial':days.pop()
        return {'source':'mock','days':days}
    monkeypatch.setattr(weather,'forecast',forecast);return calls

def coords():return [{'index':0,'latitude':48.86,'longitude':2.35},{'index':1,'latitude':45.76,'longitude':4.84}]
def test_station_weather(trip,monkeypatch):
    c,t,_,_=trip;calls=mock_weather(monkeypatch);u='/api/trips/'+t['id'];c.post(u+'/approve',json={'ids':[]});r=c.post(u+'/station-weather',json={'confirmed':True,'coordinates':coords()});assert r.status_code==200,r.text;v=r.json();assert not v['approved'];assert len(calls)==2;assert all(o['temperature']==22 for o in v['occasions']);assert len(v['weather_sources'])==2
@pytest.mark.parametrize('mode',['bad','partial'])
def test_weather_atomic(trip,monkeypatch,mode):
    c,t,_,_=trip;mock_weather(monkeypatch,mode);assert c.post('/api/trips/'+t['id']+'/station-weather',json={'confirmed':True,'coordinates':coords()}).status_code==409;assert c.get('/api/state').json()['trips'][0]==t
@pytest.mark.parametrize('confirm,coordinates',[(False,coords()),(True,coords()[:1]),(True,[coords()[0],coords()[0]])])
def test_weather_confirmation(trip,monkeypatch,confirm,coordinates):
    c,t,_,_=trip;calls=mock_weather(monkeypatch);assert c.post('/api/trips/'+t['id']+'/station-weather',json={'confirmed':confirm,'coordinates':coordinates}).status_code in (400,409);assert not calls

def test_outfit_wear_limit(trip):
    _,t,ids,_=trip;t['items_snapshot'][0]['wears']=1;t['outfits'][1]['ids']=[ids[0],ids[2],ids[3]]
    with pytest.raises(travel.TravelError):travel.apply_outfit(t,1,[ids[0],ids[2],ids[3]])

def test_multi_station_trip_with_separate_bag_limits(trip):
    c, _, _, body = trip
    bags = [
        {'id': 'small', 'kind': 'hand', 'limit': 1200, 'return_limit': 1000, 'tare': 1000},
        {'id': 'large', 'kind': 'hand', 'limit': 3000, 'return_limit': 100, 'tare': 100},
        {'id': 'personal', 'kind': 'personal', 'limit': 500, 'return_limit': 50, 'tare': 50},
    ]
    created = c.post('/api/trips', json={**body, 'bags': bags})
    assert created.status_code == 200
    trip_path = '/api/trips/' + created.json()['id']
    response = c.post(trip_path + '/approve', json={'ids': []})
    assert response.status_code == 200
    plan = response.json()
    assert plan['stations'] == body['stations']
    assert [outfit['day'] for outfit in plan['outfits']] == [0, 2]
    assert set(plan['packing']['assigned'].values()) <= {'small', 'large', 'personal'}
    assert not plan['packing']['unplaced']
    assert [bag['return_limit'] for bag in plan['bags']] == [1000, 100, 50]
    offline = c.get(trip_path + '/offline')
    assert offline.status_code == 200
    assert 'Handgepäck 2' in offline.text and 'Persönlicher Gegenstand 1' in offline.text
    assert 'Rückflug bei gleicher Belegung' in offline.text and 'über dem Limit' in offline.text

def test_return_preview_reassigns_bags_and_leaves_outbound_intact(trip):
    c, _, ids, body = trip
    carry_on = [
        {'id': 'h', 'kind': 'hand', 'limit': 3000, 'return_limit': 100, 'tare': 100},
        {'id': 'c', 'kind': 'checked', 'limit': 3000, 'return_limit': 1200, 'tare': 200},
    ]
    too_heavy = c.post('/api/items', json={'name': 'Requisit', 'category': 'other', 'grams': 4000,
                                          'source': 'measured'}).json()['id']
    response = c.post('/api/trips', json={**body, 'bags': carry_on, 'required': [ids[4], too_heavy]})
    assert response.status_code == 200
    tid = response.json()['id']
    url = f'/api/trips/{tid}'
    assert c.get(url + '/return-preview').status_code == 409
    saved = c.post(url + '/approve', json={'ids': []}).json()
    assert saved['packing']['assigned'][ids[4]] == 'h'
    before = c.get('/api/state').json()
    result = c.get(url + '/return-preview')
    assert result.status_code == 200
    data = result.json()
    assert data['packing']['assigned'][ids[4]] == 'c'
    assert {'item': ids[4], 'from_bag': 'h', 'to_bag': 'c'} in data['moved']
    assert data['outbound_unplaced'] == [too_heavy]
    assert too_heavy not in data['packing']['unplaced']
    assert c.get('/api/state').json() == before

    storage.create_account('alice', 'long-enough-password')
    assert client('alice', 'long-enough-password').get(url + '/return-preview').status_code == 404

def test_actual_bag_moves_are_persistent_and_guarded(trip):
    from app import commands

    c, _, ids, body = trip
    bags = [{'id': x, 'kind': 'hand', 'limit': 3000, 'tare': 100} for x in ('a', 'b', 'c')]
    item = ids[4]
    tid = c.post('/api/trips', json={**body, 'bags': bags, 'required': [item]}).json()['id']
    c.post(f'/api/trips/{tid}/approve', json={'ids': []})
    snapshot = c.get('/api/state').json()
    saved = next(row for row in snapshot['trips'] if row['id'] == tid)
    planned = saved['packing']['assigned'][item]
    target, another = [bag['id'] for bag in bags if bag['id'] != planned]
    revision = snapshot['pack_plan_revisions'][tid]
    url = f'/api/trips/{tid}/actual/{item}'
    edit = {'plan_revision': revision, 'from_bag': planned, 'to_bag': target}
    assert c.post(url + '/bag', json=edit).status_code == 409
    assert c.post(url, json={'checked': True, 'plan_revision': revision}).json()['bag'] == planned

    snapshot = c.get('/api/state').json()
    offline_trip = next(row for row in snapshot['trips'] if row['id'] == tid)
    offline = {'version': 1, 'trip': tid, 'revision': commands.revision(offline_trip), 'ids': [item]}
    assert c.post('/api/offline/status', json=offline).status_code == 200

    assert c.post(url + '/bag', json=edit).json() == {'bag': target}
    assert c.post(url + '/bag', json=edit).json() == {'bag': target}
    assert c.post(url + '/bag', json={**edit, 'to_bag': another}).status_code == 409
    assert c.post(url + '/bag', json={**edit, 'to_bag': 'missing'}).status_code == 400
    assert c.post('/api/offline/status', json={**offline, 'confirmed': True}).status_code == 409

    current = c.get('/api/state').json()
    current_trip = next(row for row in current['trips'] if row['id'] == tid)
    assert current['pack_plan_revisions'][tid] == revision
    assert current_trip['packing']['assigned'][item] == planned
    assert current_trip['actual_bags'] == {item: target}
    storage.create_account('alice', 'long-enough-password')
    assert client('alice', 'long-enough-password').post(url + '/bag', json=edit).status_code == 404

    updated_offline = {**offline, 'revision': commands.revision(current_trip), 'confirmed': True}
    assert c.post('/api/offline/status', json=updated_offline).status_code == 200
    assert c.post(url, json={'checked': True, 'plan_revision': revision}).json()['bag'] == target
    assert c.post(url, json={'checked': False, 'plan_revision': revision}).json()['bag'] is None
    assert c.post(url, json={'checked': True, 'plan_revision': revision}).json()['bag'] == planned

def test_odyssey_uses_checked_items_and_their_actual_bags(trip):
    c, _, ids, body = trip
    bags = [{'id': kind, 'kind': kind, 'limit': 3000, 'tare': 100}
            for kind in ('hand', 'personal', 'checked')]
    worn = ids[2]
    shoes = ids[3]
    created = c.post('/api/trips', json={**body, 'bags': bags, 'worn': [worn]})
    assert created.status_code == 200
    tid = created.json()['id']
    url = f'/api/trips/{tid}'
    saved = c.post(url + '/approve', json={'ids': []}).json()
    plan = saved['packing']['assigned']
    revision = c.get('/api/state').json()['pack_plan_revisions'][tid]
    actual = {'mode': 'odyssey', 'duration': '48h', 'luggage_source': 'actual'}
    empty = c.post(url + '/simulate', json=actual).json()
    assert empty['available_ids'] == [worn]
    assert empty['outfits'][0]['gap']

    for item in plan:
        assert c.post(f'{url}/actual/{item}', json={'checked': True, 'plan_revision': revision}).status_code == 200
    packed = c.post(url + '/simulate', json=actual).json()
    assert {worn, shoes} <= set(packed['available_ids'])
    assert len(packed['outfits']) == 1 and not packed['outfits'][0]['gap']

    def move(source, target):
        return c.post(f'{url}/actual/{shoes}/bag', json={
            'plan_revision': revision, 'from_bag': source, 'to_bag': target,
        })

    assert move(plan[shoes], 'checked').status_code == 200
    full_trip = c.post(url + '/simulate', json={**actual, 'duration': 'all'}).json()
    assert shoes not in full_trip['available_ids']
    assert worn in full_trip['available_ids']
    assert len(full_trip['outfits']) == 2 and all(outfit['gap'] for outfit in full_trip['outfits'])
    planned = c.post(url + '/simulate', json={'mode': 'odyssey', 'duration': 'all'}).json()
    assert shoes in planned['available_ids']
    assert not any(outfit['gap'] for outfit in planned['outfits'])

    assert move('checked', 'personal').status_code == 200
    personal = c.post(url + '/simulate', json=actual).json()
    assert shoes in personal['available_ids']
    assert not personal['outfits'][0]['gap']
