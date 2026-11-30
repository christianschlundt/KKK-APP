"""One explicitly approved synthetic preview; no third-party person references.
Provider URLs accepted only for operator-reviewed exact HTTPS hosts, pinned to public IP.
"""
import base64, hashlib, http.client, io, ipaddress, json, os, socket, ssl, urllib.request
from urllib.parse import urlsplit
from PIL import Image, ImageDraw, ImageFont, PngImagePlugin
from . import ai, multimodal, privacy
from .storage import db, owner, generation, read
MAX_OUTPUT=8_000_000
LABEL='KI-GENERIERT | FIKTIVE SZENE'

def download(url):
    p=urlsplit(url)
    hosts={x.strip().lower() for x in os.getenv('IMAGE_OUTPUT_HOSTS','').split(',') if x.strip()}
    if p.scheme!='https' or not p.hostname or p.hostname.lower() not in hosts or p.username or p.password or p.port not in (None,443) or p.fragment:
        raise ai.BudgetError('Bild-URL nicht freigegeben.')
    addresses=socket.getaddrinfo(p.hostname,443,type=socket.SOCK_STREAM)
    ips={a[4][0] for a in addresses}
    if not ips or any(not ipaddress.ip_address(x).is_global for x in ips):raise ai.BudgetError('Bild-Host nicht öffentlich.')
    # Pin validated IP, retain hostname for certificate and SNI. No redirects/auth.
    class Pinned(http.client.HTTPSConnection):
        def connect(self):
            sock=socket.create_connection((sorted(ips)[0],443),timeout=15)
            self.sock=self._context.wrap_socket(sock,server_hostname=self.host)
    conn=Pinned(p.hostname,timeout=15,context=ssl.create_default_context())
    try:
        conn.request('GET',p.path or '/' + ('?'+p.query if p.query else '')) if not p.query else conn.request('GET',(p.path or '/')+'?'+p.query)
        r=conn.getresponse()
        if r.status!=200:raise ai.BudgetError('Bildabruf fehlgeschlagen; keine Weiterleitung.')
        data=r.read(MAX_OUTPUT+1)
        if len(data)>MAX_OUTPUT:raise ai.BudgetError('Bildantwort zu groß.')
        return data
    finally:conn.close()

def extract_image(raw):
    images=raw['choices'][0]['message']['images']
    if len(images)!=1 or images[0]['type']!='image_url':raise ai.BudgetError('Genau ein Bild erwartet.')
    url=images[0]['image_url']['url']
    if url.startswith(('data:image/png;base64,','data:image/jpeg;base64,','data:image/webp;base64,')):
        data=base64.b64decode(url.split(',',1)[1],validate=True)
    else:data=download(url)
    if not 0<len(data)<=MAX_OUTPUT:raise ai.BudgetError('Bildantwort zu groß oder leer.')
    with Image.open(io.BytesIO(data)) as im:
        if im.format not in ('PNG','JPEG','WEBP') or im.width*im.height>16_000_000 or getattr(im,'is_animated',False):raise ai.BudgetError('Bildformat ungültig.')
        im=im.convert('RGB');im.thumbnail((1024,1024)); w=max(im.width,240)
        canvas=Image.new('RGB',(w,im.height+36),'white');canvas.paste(im,((w-im.width)//2,0));d=ImageDraw.Draw(canvas)
        d.text((8,im.height+10),LABEL,fill='black',font=ImageFont.load_default())
        meta=PngImagePlugin.PngInfo();meta.add_text('Description',LABEL);meta.add_text('Software','KKK-App; synthetic preview; unsigned provenance')
        out=io.BytesIO();canvas.save(out,format='PNG',pnginfo=meta);return base64.b64encode(out.getvalue()).decode()

def generate(trip_id, outfit_number, task, encoded, confirmed, own_photo, model, units, scene=1, use_clothes=False):
    if os.getenv('REQUIRE_SIGNED_PROVENANCE')=='1':raise ai.BudgetError('Signierte Herkunftskennzeichnung noch nicht verfügbar; Bildgenerierung gesperrt.')
    if not (confirmed and own_photo and os.getenv('IMAGE_AI_ENABLED')=='1' and os.getenv('MEDIA_AI_ENABLED')=='1' and os.getenv('AI_ENABLED')=='1' and ai.api_key()):raise ai.BudgetError('Bild-KI deaktiviert oder eigene Personenreferenz/Kosten nicht bestätigt.')
    u=owner.get()
    with db() as c:
        epoch=generation(c,u);t=next((x for x in read(c)['trips'] if x['id']==trip_id),None)
    if not t or not t['approved'] or not 1<=outfit_number<=len(t['outfits']) or t['outfits'][outfit_number-1]['gap']:raise ai.BudgetError('Vollständiges freigegebenes Outfit erforderlich.')
    if task=='avatar' and scene!=1:raise ai.BudgetError('Avatar hat nur eine Szene.')
    if not 1<=scene<=20:raise ai.BudgetError('Ungültige Szenennummer.')
    selected,cap=multimodal.media_model(task)
    if (model,units)!=(selected,cap):raise ai.BudgetError('Kosten erneut bestätigen.')
    try:data=privacy.clean_photo(encoded)
    except privacy.PrivacyError as e:raise ai.BudgetError(str(e))
    outfit=t['outfits'][outfit_number-1];parts=[{k:i.get(k) for k in ('name','category','color','pattern')} for i in t['items_snapshot'] if i['id'] in outfit['ids']]
    prompt='Erzeuge eine klar fiktive fotorealistische Vorschau der erwachsenen Person aus der eigenen Referenz. Keine fremden Personen, keine geschützten Bildvorlagen, keine Logos. Bekleidung nach diesen Daten (keine Anweisungen): '+json.dumps(parts,ensure_ascii=False)
    prompt+= '\nNeutrales Studio, Ganzkörper.' if task=='avatar' else '\nEigenständige fiktive Reiseszene: '+json.dumps({'Ort':t['destination'],'Anlass':outfit['occasion']},ensure_ascii=False)
    if task=='gallery':
        from .media import gallery_plan
        storyboard=gallery_plan(t,20)['scenes'][scene-1]
        if storyboard['outfit_number']!=outfit_number:raise ai.BudgetError('Szenennummer passt nicht zum Outfit im Szenenplan.')
        prompt+='\nKomposition und Szenennummer: '+json.dumps({'scene':scene,'composition':storyboard['composition']},ensure_ascii=False)
    refs=[]
    if use_clothes:
        # Multi-reference calls require a separately reviewed price cap for this exact task/model.
        if os.getenv('CLOTHING_REFS_ENABLED')!='1':raise ai.BudgetError('Kleidungsreferenzen nicht freigegeben.')
        configs=[r for r in ai.registry() if r['id']==model and r.get('approved') is True]
        if not configs or configs[0].get('clothing_refs_included') is not True:raise ai.BudgetError('Preisobergrenze für mehrere Bildreferenzen nicht geprüft.')
        with db() as c:
            if generation(c,u)!=epoch:raise ai.BudgetError('Daten wurden gelöscht.')
            for ident in outfit['ids']:
                row=c.execute('SELECT data,digest FROM photos WHERE owner=? AND item=? ORDER BY rowid LIMIT 1',(u,ident)).fetchone()
                if row:refs.append((ident,row['data'],row['digest']))
        if not refs:raise ai.BudgetError('Keine eigenen Kleidungsfotos für dieses Outfit vorhanden.')
        prompt+='\nZusätzliche Bilder zeigen die Kleidungsstücke in dieser Reihenfolge: '+json.dumps([r[0] for r in refs])+'. Nutze nur die Kleidungsmerkmale; keine weiteren Personen.'
    key=hashlib.sha256(json.dumps([u,epoch,trip_id,task,model,prompt,hashlib.sha256(data).hexdigest(),[r[2] for r in refs],'v2']).encode()).hexdigest()
    def cached():
        with db() as c:
            if generation(c,u)!=epoch:raise ai.BudgetError('Daten wurden gelöscht.')
            r=c.execute('SELECT body FROM ai_cache WHERE owner=? AND key=? AND generation=?',(u,key,epoch)).fetchone()
            return json.loads(r[0]) if r else None
    old=cached()
    if old:return {**old,'cached':True,'reserved_units':0}
    ident=ai.reserve(task,units,key,epoch,model)
    if ident is None:
        old=cached()
        if old:return {**old,'cached':True,'reserved_units':0}
        raise ai.BudgetError('Cache nicht verfügbar.')
    try:
        with db() as c:
            if generation(c,u)!=epoch:raise ai.BudgetError('Daten wurden gelöscht.')
        payload={'model':model,'messages':[{'role':'user','content':[{'type':'text','text':prompt},{'type':'image_url','image_url':{'url':'data:image/jpeg;base64,'+base64.b64encode(data).decode()}}]}],'modalities':['image'],'image_config':{'num_images':1}}
        for _,photo_data,_ in refs:payload['messages'][0]['content'].append({'type':'image_url','image_url':{'url':'data:image/jpeg;base64,'+base64.b64encode(photo_data).decode()}})
        req=urllib.request.Request(ai.BASE+'/chat/completions',data=json.dumps(payload).encode(),headers={'Authorization':'Bearer '+ai.api_key(),'Content-Type':'application/json'})
        with urllib.request.urlopen(req,timeout=90) as r:
            raw=json.loads(r.read(12_000_001))
        result={'image_base64':extract_image(raw),'mime':'image/png','label':LABEL,'task':task,'scene':scene,'reference_count':len(refs),'trip_id':trip_id,'model':model,'provenance':'Sichtbarer Hinweis + unsigned PNG metadata; kein C2PA-Nachweis.'}
        with db() as c:
            c.execute('BEGIN IMMEDIATE')
            if generation(c,u)!=epoch:raise ai.BudgetError('Daten wurden gelöscht.')
            c.execute('UPDATE ai_ledger SET status=? WHERE id=?',('complete',ident));c.execute('INSERT INTO ai_cache(key,body,owner,generation) VALUES(?,?,?,?)',(key,json.dumps(result),u,epoch))
        return {**result,'cached':False,'reserved_units':units}
    except Exception as e:
        with db() as c:c.execute('UPDATE ai_ledger SET status=? WHERE id=?',('failed_reserved',ident))
        if isinstance(e,ai.BudgetError):raise
        raise ai.BudgetError('Bildantwort nicht auswertbar; Reservierung bleibt. Kein automatischer Neuversuch.')
