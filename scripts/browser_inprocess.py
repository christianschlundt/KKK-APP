"""Chromium UI smoke with intercepted HTTP to FastAPI TestClient; no public network, no hosting test."""
import os,tempfile,base64
from pathlib import Path
from urllib.parse import urlsplit
from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright
from app.main import app
ORIGIN='https://kkk-test.invalid'
with tempfile.TemporaryDirectory() as tmp:
    os.environ.update(DATA_DIR=tmp,DEMO_PASSWORD='browser-test-only-12345',PUBLIC_ORIGIN=ORIGIN,AI_ENABLED='0',WEATHER_ENABLED='0',SESSIONS_ENABLED='0',SESSION_ONLY='0')
    with TestClient(app,headers={'Authorization':'Basic '+base64.b64encode(b'demo:browser-test-only-12345').decode(),'Origin':ORIGIN}) as c, sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM_BIN','/usr/bin/chromium'),args=['--no-sandbox']);page=browser.new_page(viewport={'width':390,'height':844});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        def dispatch(route):
            req=route.request;u=urlsplit(req.url)
            if u.scheme!='https' or u.netloc!='kkk-test.invalid':return route.abort()
            headers={k:v for k,v in req.headers.items() if k.lower() not in ('host','content-length','authorization')}
            r=c.request(req.method,u.path+('?' + u.query if u.query else ''),headers=headers,content=req.post_data_buffer)
            route.fulfill(status=r.status_code,headers={k:v for k,v in r.headers.items() if k.lower() not in ('content-length','content-encoding','transfer-encoding')},body=r.content)
        page.route('**/*',dispatch)
        page.goto(ORIGIN,timeout=10000)
        page.get_by_role('button',name='Beispielkleidung anlegen').click(timeout=5000);page.wait_for_function("document.querySelectorAll('#items .pill').length===6",timeout=10000)
        form=page.locator('#trip-form');form.locator('[name=destination]').fill('Paris');form.locator('[name=start]').fill('2027-01-01');form.locator('[name=end]').fill('2027-01-03');page.get_by_role('button',name='Outfitvorschlag berechnen').click();page.get_by_role('button',name='Outfits freigeben').click(timeout=10000);page.get_by_role('button',name='Offline-Packliste speichern').wait_for(timeout=10000)
        assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth'), 'mobile overflow';assert not errors,errors
        browser.close();print('Chromium UI smoke passed: inventory, travel, approval, mobile viewport; HTTP intercepted in-process (not live hosting).')
