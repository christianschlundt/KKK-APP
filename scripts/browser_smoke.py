"""Local development-container E2E, no paid requests. Requires Playwright + Chromium."""
import os,subprocess,sys,tempfile,time,socket
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
url=f'http://127.0.0.1:{port}';pw='browser-test-only-12345'
with tempfile.TemporaryDirectory() as tmp:
    env={**os.environ,'DATA_DIR':tmp,'DEMO_PASSWORD':pw,'PUBLIC_ORIGIN':url,'AI_ENABLED':'0','WEATHER_ENABLED':'0'}
    p=subprocess.Popen([sys.executable,'-m','uvicorn','app.main:app','--host','127.0.0.1','--port',str(port)],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for _ in range(100):
            try:
                with socket.create_connection(('127.0.0.1',port),timeout=.2):break
            except OSError:time.sleep(.1)
        with sync_playwright() as w:
            browser=w.chromium.launch(executable_path=os.getenv('CHROMIUM_BIN','/usr/bin/chromium'),args=['--no-sandbox']);ctx=browser.new_context(http_credentials={'username':'demo','password':pw},accept_downloads=True);page=ctx.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.goto(url);page.get_by_role('button',name='Beispielkleidung anlegen').click();page.locator('#items .pill').last.wait_for();assert page.locator('#items .pill').count()==6
            item_form = page.locator('#item')
            item_form.get_by_label('Bezeichnung').fill('Packbeutel')
            item_form.get_by_label('Kategorie').select_option('other')
            item_form.get_by_label('Gewicht (g)', exact=True).fill('329')
            item_form.get_by_label('Packmaß L × B × H (cm)').fill('30 × 22 × 4')
            item_form.get_by_role('button', name='Teil hinzufügen').click()
            expect(page.locator('#items .pill').filter(has_text='Packbeutel')).to_be_visible()

            form = page.locator('#trip-form')
            form.locator('#required-items').select_option(label='Packbeutel')
            form.locator('[name=destination]').fill('Paris')
            form.locator('[name=start]').fill('2027-01-01')
            form.locator('[name=end]').fill('2027-01-03')
            form.locator('[name=stations]').fill('0; 0; Paris\n1; 2; Lyon')
            form.locator('[name=formalday]').fill('2')
            form.locator('[name=extra_activities]').fill('1; Museum; casual')
            first_bag = form.get_by_role('group', name='Tasche 1')
            first_bag.get_by_label('Rückfluglimit (g)').fill('1000')
            first_bag.get_by_label('Innenmaß L × B × H (cm)').fill('50 × 20 × 10')
            form.get_by_role('group', name='Tasche 2').get_by_role('button', name='Tasche entfernen').click()
            expect(first_bag.get_by_role('button', name='Tasche entfernen')).to_be_disabled()
            form.get_by_role('button', name='Tasche hinzufügen').click()
            second_bag = form.get_by_role('group', name='Tasche 2')
            second_bag.get_by_label('Hinfluglimit (g)').fill('5500')
            second_bag.get_by_label('Leergewicht (g)').fill('300')
            second_bag.get_by_label('Rückfluglimit (g)').fill('300')
            second_bag.get_by_label('Innenmaß L × B × H (cm)').fill('35 × 25 × 10')
            form.get_by_role('button', name='Tasche hinzufügen').click()
            third_bag = form.get_by_role('group', name='Tasche 3')
            third_bag.get_by_label('Gepäckart').select_option('personal')
            third_bag.get_by_label('Hinfluglimit (g)').fill('1000')
            third_bag.get_by_label('Leergewicht (g)').fill('100')
            third_bag.get_by_label('Rückfluglimit (g)').fill('100')
            third_bag.get_by_label('Innenmaß L × B × H (cm)').fill('20 × 10 × 5')
            page.get_by_role('button', name='Outfitvorschlag berechnen').click()
            expect(page.get_by_text('Tag 0 · Paris · Stadtbummel', exact=False)).to_be_visible()
            expect(page.get_by_text('Tag 1 · Lyon · Museum', exact=False)).to_be_visible()
            expect(page.get_by_text('Tag 2 · Lyon · Abendessen', exact=False)).to_be_visible()
            page.get_by_role('button', name='Handgepäck-Vorschau').click()
            with page.expect_response(lambda response: response.url.endswith('/approve')) as approved:
                page.get_by_role('button', name='Outfits freigeben').click()
            plan = approved.value.json()
            measured = next(item['id'] for item in plan['items_snapshot'] if item['name'] == 'Packbeutel')
            assert plan['packing']['assigned'][measured] == 'hand-2'
            assert measured not in plan['packing']['dimensions_unchecked']
            page.get_by_role('button', name='Offline-Packliste speichern').wait_for()
            card = page.locator('.trip-card')
            for label in ('Handgepäck 1', 'Handgepäck 2', 'Persönlicher Gegenstand 1'):
                expect(card.get_by_role('heading', name=label, exact=True)).to_be_visible()
            for limit in (1000, 300, 100):
                expect(card.get_by_text(f'/ {limit} g · Leergewicht', exact=False)).to_be_visible()
            expect(card.locator('.notice').filter(has_text='über dem Limit').first).to_be_visible()
            card.get_by_role('button', name='Rückflug neu berechnen').click()
            expect(card.get_by_role('heading', name='Rückflug-Vorschau')).to_be_visible()
            expect(card.get_by_text('Für den Rückflug nicht untergebracht', exact=False)).to_be_visible()
            with page.expect_response(lambda r: '/actual/' in r.url and r.request.method == 'POST') as packed:
                page.locator('.trip-card input[type=checkbox]').first.check()
            assert packed.value.ok
            expect(page.locator('.trip-card input[type=checkbox]').first).to_be_enabled()
            actual_bag = card.locator('.pack-row select').first
            expect(actual_bag).to_be_enabled()
            target_bag = 'hand-2' if actual_bag.input_value() != 'hand-2' else 'hand-1'
            with page.expect_response(lambda response: '/actual/' in response.url and response.url.endswith('/bag')) as moved:
                actual_bag.select_option(target_bag)
            assert moved.value.ok and moved.value.json()['bag'] == target_bag
            expect(actual_bag).to_be_enabled()
            with page.expect_download() as downloaded:page.get_by_role('button',name='Offline-Packliste speichern').click()
            dest = Path(tmp) / 'offline.html'
            downloaded.value.save_as(dest)
            ctx.set_offline(True)
            offline = ctx.new_page()
            if os.getenv('OFFLINE_TEST_SET_CONTENT') == '1':
                # Managed Chromium may prohibit file:// while allowing the page itself.
                offline.set_content(dest.read_text(encoding='utf-8'))
            else:
                offline.goto(dest.as_uri())
            expect(offline.locator('h1')).to_have_text('Paris')
            expect(offline.get_by_role('heading', name='Handgepäck 2')).to_be_visible()
            expect(offline.get_by_text('Tatsächlich: Handgepäck', exact=False)).to_be_visible()
            expect(offline.get_by_text('/ 300 g · Leergewicht', exact=False)).to_be_visible()
            checkboxes = offline.locator('input[type=checkbox]')
            assert checkboxes.count() >= 3
            expect(checkboxes.first).to_be_checked()
            checkboxes.nth(1).check()
            with offline.expect_download() as edited:
                offline.get_by_role('button', name='Packstatus als JSON speichern').click()
            edited_path = Path(tmp) / 'packstatus.json'
            edited.value.save_as(edited_path)
            ctx.set_offline(False)
            page.get_by_text('Offline-Packstatus importieren', exact=True).click()
            page.locator('#offline-import input[type=file]').set_input_files(edited_path)
            page.get_by_role('button', name='Import prüfen').click()
            page.get_by_role('button', name='Import bestätigen').click()
            expect(page.locator('#offline-result')).to_have_text('Packstatus übernommen.')
            expect(page.locator('.trip-card input[type=checkbox]').nth(1)).to_be_checked()
            expect(card.locator('.pack-row select').first).to_have_value(target_bag)
            card.get_by_label('Bestand für Koffer Odyssee').select_option('actual')
            page.get_by_role('button', name='Koffer Odyssee 48 h').click()
            expect(card.locator('pre')).to_contain_text('Bestätigte Handgepäckbelegung · 48h')
            expect(card.locator('pre')).to_contain_text('verfügbare_Teile')
            page.get_by_role('button', name='Koffer Odyssee gesamte Reise').click()
            expect(card.locator('pre')).to_contain_text('Bestätigte Handgepäckbelegung · all')
            usage = page.locator('#usage')
            for output in ('Text', 'Bild', 'Audio'):
                expect(usage.get_by_text(f'{output} · Monat 0 / 0 · Heute 0 / 0')).to_be_visible()
            information = page.evaluate("async () => (await fetch('/api/privacy/information')).json()")
            assert information['account_scope']['inventory_items'] == 7
            assert information['account_scope']['trips'] == 1
            assert information['account_scope']['ai_reservations'] == 0
            assert information['controller'] is None
            expect(page.get_by_role('link', name='Kontobezogene Auskunft nach Art. 15 Abs. 1')).to_be_visible()
            expect(page.get_by_role('link', name='Datenkopie nach Art. 15 Abs. 3 inkl. Fotos')).to_be_visible()
            expect(page.locator('#status')).to_be_empty()
            page.set_viewport_size({'width': 390, 'height': 844})
            assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
            assert not errors, errors
            browser.close()
            mode = 'eingelesenes HTML' if os.getenv('OFFLINE_TEST_SET_CONTENT') == '1' else 'file://'
            print(f'Browser-E2E bestanden: Anmeldung, Inventar, mehrere Stationen, drei Taschen, Hin-/Rückfluglimits, Rückflug-Vorschau, Einzelmaße, Freigabe, tatsächliche Tasche, Packstatus, Offline-Rundlauf ({mode}), 48h/gesamte Reise mit Ist-Belegung, Mobilbreite.')
    finally:p.terminate();p.wait(timeout=10)
