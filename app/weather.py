"""Direct Open-Meteo forecast; bounded process cache; no LLM, no fabricated climate data."""
from datetime import date,timedelta
from urllib.parse import urlencode
from urllib.request import urlopen
import json,time,threading,os
cache={};lock=threading.Lock()
class WeatherError(Exception):pass
def forecast(q):
    if not q.confirmed or os.getenv('WEATHER_ENABLED','0')!='1':raise WeatherError('Wetterabruf deaktiviert oder nicht bestätigt.')
    today=date.today()
    if q.start>q.end or q.start<today or q.end>today+timedelta(days=15):raise WeatherError('Keine Prognose für diesen Zeitraum; bitte Wetterannahmen manuell eingeben.')
    key=(round(q.latitude,2),round(q.longitude,2),str(q.start),str(q.end))
    with lock:
        if key in cache and time.monotonic()-cache[key][0]<3600:return {**cache[key][1],'cached':True}
        # serialize to avoid duplicate calls and bound provider load
        params={'latitude':key[0],'longitude':key[1],'start_date':key[2],'end_date':key[3],'daily':'temperature_2m_min,temperature_2m_max,precipitation_probability_max','timezone':'auto'}
        try:
            with urlopen('https://api.open-meteo.com/v1/forecast?'+urlencode(params),timeout=10) as r:raw=json.loads(r.read(100000))
            d=raw['daily'];days=[{'date':day,'min_c':lo,'max_c':hi,'rain_probability_pct':p} for day,lo,hi,p in zip(d['time'],d['temperature_2m_min'],d['temperature_2m_max'],d['precipitation_probability_max'],strict=True)]
            if not days:raise ValueError()
        except Exception:raise WeatherError('Wetterdienst nicht verfügbar. Keine Werte erfunden.')
        result={'source':'Open-Meteo','kind':'forecast','days':days,'cached':False};
        if len(cache)>=128:cache.pop(next(iter(cache)))
        cache[key]=(time.monotonic(),result);return result

# Geocoding is opt-in and separate from the forecast cache. Do not retain free-text queries.
geo_cache={}
def locate(name,confirmed):
    if not confirmed or os.getenv('WEATHER_ENABLED','0')!='1':raise WeatherError('Ortssuche deaktiviert oder nicht bestätigt.')
    name=' '.join(name.split())
    if not 2<=len(name)<=120:raise WeatherError('Bitte Ortsname angeben.')
    import hashlib,math
    key=hashlib.sha256(name.casefold().encode()).hexdigest()
    with lock:
        if key in geo_cache and time.monotonic()-geo_cache[key][0]<3600:return {**geo_cache[key][1],'cached':True}
        try:
            with urlopen('https://geocoding-api.open-meteo.com/v1/search?'+urlencode({'name':name,'count':5,'language':'de','format':'json'}),timeout=10) as r:raw=json.loads(r.read(100001))
            rows=raw.get('results',[])
            if not isinstance(rows,list):raise ValueError()
            results=[]
            for row in rows[:5]:
                lat,lon=row['latitude'],row['longitude']
                if type(lat) not in (int,float) or type(lon) not in (int,float) or not -90<=lat<=90 or not -180<=lon<=180:raise ValueError()
                if not isinstance(row['name'],str):raise ValueError()
                results.append({'name':row['name'][:120],'country':str(row.get('country',''))[:120],'region':str(row.get('admin1',''))[:120],'latitude':lat,'longitude':lon})
        except Exception:raise WeatherError('Ortssuche nicht verfügbar. Koordinaten manuell eingeben.')
        v={'results':results,'source':'Open-Meteo Geocoding','cached':False,'billable_calls':0}
        if len(geo_cache)>=128:geo_cache.pop(next(iter(geo_cache)))
        geo_cache[key]=(time.monotonic(),v);return v
