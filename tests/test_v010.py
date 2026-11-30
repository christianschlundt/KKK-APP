import pytest
from test_v04 import env,client
from test_v05 import setup
from app import commands,ai
from scripts.preflight import checks

def payload(c,tid):
    t=c.get('/api/state').json()['trips'][0];return {'version':1,'trip':tid,'revision':commands.revision(t),'ids':list(t['packing']['assigned'])}
def test_offline_roundtrip(setup):
    c,tid=setup;r=c.get(f'/api/trips/{tid}/offline');assert r.status_code==200;assert 'attachment' in r.headers['content-disposition'];assert 'Packstatus als JSON speichern' in r.text
    p=payload(c,tid);assert p['revision'] in r.text;v=c.post('/api/offline/status',json=p).json();assert v['added'] and not v['applied'];assert not c.get('/api/state').json()['trips'][0]['actual'];assert c.post('/api/offline/status',json={**p,'confirmed':True}).json()['applied'];assert set(c.get('/api/state').json()['trips'][0]['actual'])==set(p['ids']);assert c.post('/api/offline/status',json={**p,'confirmed':True}).status_code==409;assert ai.usage()['calls']==0
@pytest.mark.parametrize('bad',[['foreign'],['foreign','foreign']])
def test_invalid_ids(setup,bad):
    c,tid=setup;assert c.post('/api/offline/status',json={**payload(c,tid),'ids':bad,'confirmed':True}).status_code==409

def test_cross_account(setup):
    from app.storage import create_account
    c,tid=setup;create_account('alice','long-enough-password');other=client('alice','long-enough-password');assert other.get(f'/api/trips/{tid}/offline').status_code==404;assert other.post('/api/offline/status',json=payload(c,tid)).status_code==404

def test_offline_escape(setup):
    from app.offline import page
    c,tid=setup;t=c.get('/api/state').json()['trips'][0];t['destination']='<script>alert(1)</script>';assert '<script>alert(1)</script>' not in page(t);assert '&lt;script&gt;' in page(t)

def test_preflight_valid():assert not checks({'DEMO_PASSWORD':'x'*16,'PUBLIC_ORIGIN':'https://example.test','DATA_DIR':'/data'})
@pytest.mark.parametrize('change',[{'PUBLIC_ORIGIN':'http://example.test'},{'SESSION_ONLY':'1'},{'EMAIL_VERIFY_ENABLED':'1'},{'AI_ENABLED':'1'},{'AI_CATALOG_ENABLED':'1'},{'WEATHER_ENABLED':'1'},{'IMAGE_AI_ENABLED':'1'},{'RECOVERY_EMAIL_ENABLED':'1'},{'APP_RATE_LIMIT_ENABLED':'0'},{'DATA_DIR':''}])
def test_preflight_fail(change):assert checks({'DEMO_PASSWORD':'x'*16,'PUBLIC_ORIGIN':'https://example.test','DATA_DIR':'/data',**change})
