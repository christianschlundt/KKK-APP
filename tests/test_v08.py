import json
from app import ai,storage
from test_v04 import env,image
from test_v05 import setup,mock,body

def test_scene_distinct(setup,monkeypatch):
    c,tid=setup;calls=mock(monkeypatch);url='/api/image-preview/'+tid
    for n in (1,2):assert c.post(url,json=body(task='gallery',units=9,scene=n)).status_code==200
    assert len(calls)==2
    assert c.post(url,json=body(task='gallery',units=9,scene=2)).json()['cached']
    assert len(calls)==2

def test_avatar_scene_invalid(setup,monkeypatch):
    c,tid=setup;calls=mock(monkeypatch)
    assert c.post('/api/image-preview/'+tid,json=body(scene=2)).status_code==409
    assert not calls

def clothing_photo(c):
    ident=c.get('/api/state').json()['items'][0]['id'];return c.post('/api/photos',json={'item':ident,'base64':image()}).json()['id']

def allow_refs(monkeypatch):
    monkeypatch.setenv('CLOTHING_REFS_ENABLED','1');r=ai.registry();r[0]['clothing_refs_included']=True;monkeypatch.setenv('AI_MODELS_JSON',json.dumps(r))

def test_refs_require_review(setup,monkeypatch):
    c,tid=setup;clothing_photo(c);calls=mock(monkeypatch);monkeypatch.setenv('CLOTHING_REFS_ENABLED','1')
    assert c.post('/api/image-preview/'+tid,json=body(use_clothes=True)).status_code==409;assert not calls

def test_refs_and_delete(setup,monkeypatch):
    c,tid=setup;photo=clothing_photo(c);allow_refs(monkeypatch);calls=mock(monkeypatch);url='/api/image-preview/'+tid
    r=c.post(url,json=body(use_clothes=True));assert r.status_code==200,r.text;assert r.json()['reference_count']==1
    assert len(calls[0]['messages'][0]['content'])==3
    assert c.post(url,json=body(use_clothes=True)).json()['cached'];assert len(calls)==1
    assert c.post('/api/photos/'+photo+'/delete',json={'ids':[]}).status_code==200
    assert 'image_base64' not in c.get('/api/privacy/copy').text
    assert c.post(url,json=body(use_clothes=True)).status_code==409;assert len(calls)==1

def test_delete_photo_mid_call(setup,monkeypatch):
    c,tid=setup;photo=clothing_photo(c);allow_refs(monkeypatch)
    from app import privacy
    mock(monkeypatch,hook=lambda:privacy.delete_photo(photo))
    assert c.post('/api/image-preview/'+tid,json=body(use_clothes=True)).status_code==409
    assert 'image_base64' not in c.get('/api/privacy/copy').text
