import io,json,pytest
from test_v04 import env,client
from test_v02 import it,bag,occ
from app import engine,weather

def test_formal_reservation():
    rows=[it('f',g=100,wears=1),it('c',g=200),it('b','bottom'),it('s','shoes')];rows[1]['formal']=False
    occasions=[occ(day=0),{**occ(day=1),'dress':'formal'}]
    assert engine.plan(rows,occasions)[1]['gap']
    r=engine.plan_with_bags(rows,occasions,[bag()]);assert not any(o['gap'] for o in r['outfits']);assert 'c' in r['outfits'][0]['ids']

def test_geocode_cache(monkeypatch):
    weather.geo_cache.clear();monkeypatch.setenv('WEATHER_ENABLED','1');calls=[]
    def request(url,timeout):
        calls.append(url);return io.BytesIO(json.dumps({'results':[{'name':'Paris','country':'France','latitude':48.85,'longitude':2.35}]}).encode())
    monkeypatch.setattr(weather,'urlopen',request);c=client();q={'name':'Paris','confirmed':True};assert c.post('/api/weather/locate',json=q).json()['results'][0]['latitude']==48.85;assert c.post('/api/weather/locate',json=q).json()['cached'];assert len(calls)==1

def test_geocode_requires_consent(monkeypatch):
    monkeypatch.setenv('WEATHER_ENABLED','1');assert client().post('/api/weather/locate',json={'name':'Paris'}).status_code==409

def test_geocode_invalid(monkeypatch):
    weather.geo_cache.clear();monkeypatch.setenv('WEATHER_ENABLED','1');monkeypatch.setattr(weather,'urlopen',lambda *a,**k:io.BytesIO(b'{"results":[{"name":"X","latitude":999,"longitude":0}]}'));assert client().post('/api/weather/locate',json={'name':'Test','confirmed':True}).status_code==409
