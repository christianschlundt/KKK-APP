import pytest
from test_v04 import env
from test_v05 import setup
from app import ai

def test_command_preview_and_confirm(setup):
    c,tid=setup;url=f'/api/trips/{tid}/command-';text='Outfit 1: Hemd, Hose, Schuhe.'
    p=c.post(url+'preview',json={'text':text});assert p.status_code==200,p.text
    v=p.json();assert v['billable_calls']==0;assert c.get('/api/state').json()['trips'][0]['approved']
    r=c.post(url+'apply',json={'text':text,'revision':v['revision'],'confirmed':True});assert r.status_code==200,r.text;assert not r.json()['trip']['approved'];assert ai.usage()['calls']==0
    assert c.post(url+'apply',json={'text':text,'revision':v['revision'],'confirmed':True}).status_code==409
@pytest.mark.parametrize('text',['ändere mein outfit','Outfit 0: Hemd, Hose, Schuhe','Outfit 1: Nicht vorhanden, Hose, Schuhe','Outfit 1: Hemd, Hemd, Schuhe','Outfit 1: Hemd'])
def test_invalid_command(setup,text):
    c,tid=setup;assert c.post(f'/api/trips/{tid}/command-preview',json={'text':text}).status_code==400
    assert c.get('/api/state').json()['trips'][0]['approved'];assert ai.usage()['calls']==0

def test_command_needs_confirmation(setup):
    c,tid=setup;text='Outfit 1: hemd, hose, schuhe';url=f'/api/trips/{tid}/command-';p=c.post(url+'preview',json={'text':text}).json();assert c.post(url+'apply',json={'text':text,'revision':p['revision']}).status_code==400
