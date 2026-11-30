import os,secrets,uuid,base64,datetime,json
from pathlib import Path
from fastapi import BackgroundTasks,FastAPI,HTTPException,Request
from fastapi.responses import JSONResponse,FileResponse
from fastapi.staticfiles import StaticFiles
from .storage import db,read,write,owner,authenticate,generation,set_actual_bag,reset as reset_data
from .schemas import Item,Trip,TextRequest,IDs,Simulation,WeatherQuery,Feedback,MediaRequest,Limits,PackCheck,ActualBagMove
from . import engine,ai,weather,media,privacy,enrollment,multimodal,sessions,recovery,email_verify,throttle
app=FastAPI(title='KKK-App private beta 0.14',docs_url=None,redoc_url=None,openapi_url=None)
static=Path(__file__).parent/'static'
@app.middleware('http')
async def access(request:Request,call_next):
    password=os.getenv('DEMO_PASSWORD','')
    if len(password)<16: return JSONResponse({'detail':'Private Demo: DEMO_PASSWORD mit mindestens 16 Zeichen konfigurieren.'},503)
    peer=request.client.host if request.client else 'unknown'
    if (request.url.path in ('/join','/static/join.js','/api/join') and os.getenv('INVITES_ENABLED')=='1') or (request.url.path in ('/login','/static/login.js','/api/login') and sessions.enabled()) or (request.url.path in ('/recover','/static/recover.js','/api/recover','/api/recover-email') and os.getenv('RECOVERY_ENABLED')=='1') or (request.url.path in ('/consent','/static/consent.js','/api/consent/decision') and os.getenv('COMPANION_CONSENT_ENABLED')=='1') or (request.url.path in ('/join-email','/static/join-email.js','/api/email-start','/api/email-activate') and email_verify.enabled()):
        if request.method=='POST' and (not os.getenv('PUBLIC_ORIGIN') or request.headers.get('origin')!=os.getenv('PUBLIC_ORIGIN','').rstrip('/') or not request.headers.get('content-type','').split(';',1)[0].strip().lower()=='application/json' or not request.headers.get('content-length','').isdigit() or int(request.headers['content-length'])>2048): return JSONResponse({'detail':'Anfrage abgelehnt'},403)
        if request.method=='POST' and not throttle.public_attempt(peer):return JSONResponse({'detail':'Zu viele Anmeldeversuche; später erneut versuchen.'},429,headers={'Retry-After':'300','Cache-Control':'no-store'})
        response=await call_next(request);response.headers['Cache-Control']='no-store';response.headers['Referrer-Policy']='no-referrer';response.headers['X-Content-Type-Options']='nosniff';response.headers['Content-Security-Policy']="default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'";return response
    account=None;ok=False
    from starlette.concurrency import run_in_threadpool
    if sessions.enabled():
        account=await run_in_threadpool(sessions.resolve,request.cookies.get(sessions.COOKIE));ok=bool(account)
    if not ok and os.getenv('SESSION_ONLY')!='1' and request.headers.get('authorization'):
        if not throttle.basic_allowed(peer):return JSONResponse({'detail':'Zu viele Anmeldeversuche; später erneut versuchen.'},429,headers={'Retry-After':'300','Cache-Control':'no-store'})
        try:
            auth=request.headers.get('authorization','');prefix,token=auth.split(' ',1)
            if len(token)>1024:raise ValueError()
            user,pw=base64.b64decode(token,validate=True).decode().split(':',1)
            account=await run_in_threadpool(authenticate,user,pw) if prefix.lower()=='basic' else None;ok=bool(account)
        except Exception:ok=False
        if not ok:throttle.basic_failed(peer)
    if not ok and sessions.enabled() and request.url.path=='/':
        from fastapi.responses import RedirectResponse
        return RedirectResponse('/login',status_code=303)
    if not ok: return JSONResponse({'detail':'Anmeldung erforderlich'},401,headers={} if os.getenv('SESSION_ONLY')=='1' else {'WWW-Authenticate':'Basic realm="KKK private demo"'})
    if request.method not in ('GET','HEAD','OPTIONS'):
        expected=os.getenv('PUBLIC_ORIGIN','').rstrip('/')
        if not expected or request.headers.get('origin')!=expected or not request.headers.get('content-type','').split(';',1)[0].strip().lower()=='application/json':
            return JSONResponse({'detail':'Origin/Content-Type abgelehnt'},403)
        length=request.headers.get('content-length','')
        if not length.isdigit() or int(length)>(2_700_000 if (request.url.path in ('/api/photos','/api/ai/vision','/api/ai/transcribe') or request.url.path.startswith('/api/image-preview/')) else 64000): return JSONResponse({'detail':'Anfrage zu groß oder ohne Länge'},413)
    token=owner.set(account)
    try: response=await call_next(request)
    finally: owner.reset(token)
    for k,v in {'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer','Content-Security-Policy':"default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"}.items(): response.headers[k]=v
    return response
@app.get('/')
def home(): return FileResponse(static/'index.html')
app.mount('/static',StaticFiles(directory=static),name='static')
@app.get('/api/state')
def state():
    with db() as c:
        snapshot = read(c)
    snapshot['pack_plan_revisions'] = {
        trip['id']: offline_pack.plan_revision(trip)
        for trip in snapshot['trips'] if trip['approved']
    }
    return snapshot
@app.post('/api/items')
def add_item(item:Item):
    with db() as c:
        c.execute('BEGIN IMMEDIATE');s=read(c)
        if len(s['items'])>=80: raise HTTPException(400,'Demo: maximal 80 Kleidungsstücke')
        i={'id':uuid.uuid4().hex,**item.model_dump()}; s['items'].append(i);write(c,s);return i
@app.post('/api/trips')
def create_trip(trip:Trip):
    with db() as c:
        c.execute('BEGIN IMMEDIATE');s=read(c)
        if len(s['trips'])>=50: raise HTTPException(400,'Demo: maximal 50 Reisen')
        if not (set(trip.required)|set(trip.worn))<={i['id'] for i in s['items']}: raise HTTPException(400,'Unbekannte Pflichtstücke')
        if not travel.worn_valid(s['items'],trip.worn):raise HTTPException(400,'Nur tragbare Kleidung darf am Körper eingeplant werden.')
        t={'id':uuid.uuid4().hex,**trip.model_dump(mode='json'),'items_snapshot':s['items'].copy(),'approved':False,'actual':[]}
        t['outfits']=engine.plan_with_bags(t['items_snapshot'],t['occasions'],t['bags'],t['required'],t['worn'],t.get('laundry_days',[]))['outfits']; s['trips'].append(t);write(c,s);return t

def get_trip(s,ident):
    t=next((x for x in s['trips'] if x['id']==ident),None)
    if not t: raise HTTPException(404,'Reise nicht gefunden')
    return t
@app.post('/api/trips/{ident}/approve')
def approve(ident:str, body:IDs):
    with db() as c:
        c.execute('BEGIN IMMEDIATE');s=read(c);t=get_trip(s,ident)
        if t['approved']: raise HTTPException(409,'Bereits freigegeben')
        ids={i for o in t['outfits'] for i in o['ids']};t['packing']=engine.packing(t['items_snapshot'],t['bags'],ids|set(t.get('worn',[])),t['required'],t.get('worn',[]));t['approved']=True;write(c,s);return t
@app.post('/api/trips/{ident}/actual')
def actual(ident:str, body:IDs):
    with db() as c:
        c.execute('BEGIN IMMEDIATE');s=read(c);t=get_trip(s,ident)
        if not t['approved'] or not set(body.ids)<=set(t['packing']['assigned']): raise HTTPException(400,'Nur zugeordnete Teile abhaken')
        travel.replace_actual(t, body.ids);write(c,s);return t
@app.post('/api/trips/{ident}/actual/{item}')
def set_pack_check(ident: str, item: str, body: PackCheck):
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        trip = get_trip(read(c), ident)
        if not trip['approved'] or body.plan_revision != offline_pack.plan_revision(trip):
            raise HTTPException(409, 'Packplan inzwischen geändert. Reise neu laden.')
        if item not in trip['packing']['assigned']:
            raise HTTPException(400, 'Nur zugeordnete Teile abhaken.')
        key = (owner.get(), ident, 'actual', item)
        if body.checked:
            c.execute('INSERT OR IGNORE INTO trip_flags (owner, trip, kind, item) VALUES (?,?,?,?)', key)
            bag = trip.get('actual_bags', {}).get(item, trip['packing']['assigned'][item])
        else:
            c.execute('DELETE FROM trip_flags WHERE owner=? AND trip=? AND kind=? AND item=?', key)
            set_actual_bag(c, owner.get(), ident, item, None)
            bag = None
    return {'checked': body.checked, 'bag': bag}

@app.post('/api/trips/{ident}/actual/{item}/bag')
def move_actual_bag(ident: str, item: str, body: ActualBagMove):
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        trip = get_trip(read(c), ident)
        if not trip['approved'] or body.plan_revision != offline_pack.plan_revision(trip):
            raise HTTPException(409, 'Packplan inzwischen geändert. Reise neu laden.')
        planned = trip['packing']['assigned'].get(item)
        if planned is None or item not in trip['actual']:
            raise HTTPException(409, 'Teil zuerst als gepackt markieren.')
        if body.to_bag not in {bag['id'] for bag in trip['bags']}:
            raise HTTPException(400, 'Unbekannte Tasche.')
        current = trip.get('actual_bags', {}).get(item, planned)
        if current != body.to_bag:
            if current != body.from_bag:
                raise HTTPException(409, 'Tasche inzwischen geändert. Reise neu laden.')
            set_actual_bag(c, owner.get(), ident, item, None if body.to_bag == planned else body.to_bag)
    return {'bag': body.to_bag}

@app.post('/api/trips/{ident}/simulate')
def simulate(ident:str, body:Simulation):
    with db() as c:
        c.execute('BEGIN')
        t = get_trip(read(c), ident)
    items=t['items_snapshot']; itemids={i['id'] for i in items}
    if body.mode=='omit':
        if body.item not in {i for o in t['outfits'] for i in o['ids']}|set(t['required']): raise HTTPException(400,'Teil nicht im Plan')
        alts=engine.plan([i for i in items if i['id']!=body.item],t['occasions'],t.get('laundry_days',[]))
        required=set(t['required'])-{body.item};worn=set(t.get('worn',[]))-{body.item};before={i for o in t['outfits'] for i in o['ids']}|set(t['required'])|set(t.get('worn',[]));after={i for o in alts for i in o['ids']}|required|worn
        grams={i['id']:i['grams'] for i in items};net=sum(grams[i] for i in before-set(t.get('worn',[])))-sum(grams[i] for i in after-worn)
        return {**engine.omit(items,t['outfits'],body.item),'alternatives':alts,'required_warning':body.item in t['required'],'net_planned_savings_grams':net,'packing_preview':engine.packing(items,t['bags'],after,required,worn)}
    if not t['approved']: raise HTTPException(400,'Erst freigeben')
    if body.mode=='rescue':
        if body.item not in itemids: raise HTTPException(400,'Unbekanntes Teil')
        return engine.rescue(items,[o for o in t['occasions'] if o.get('day',0)>=body.from_day],set(t['actual'])|set(t.get('worn',[])),laundry_days=t.get('laundry_days',[]),unavailable={body.item:body.available_day})
    if body.mode == 'odyssey':
        actual_only = body.luggage_source == 'actual'
        available = travel.available_hand_items(t, actual_only)
        basis = 'Bestätigte Handgepäckbelegung' if actual_only else 'Geplante Handgepäckbelegung'
        occasions = [
            o for o in t['occasions']
            if o.get('day', 0) >= body.from_day
            and (body.duration == 'all' or o.get('day', 0) < body.from_day + 2)
        ]
        return {
            'basis': basis + ' · ' + body.duration,
            'available_ids': sorted(available),
            'outfits': engine.rescue(items, occasions, available, laundry_days=t.get('laundry_days', [])),
        }
    if body.bag not in t['packing']['remaining']: raise HTTPException(400,'Unbekannte Tasche')
    bag=next(b for b in t['bags'] if b['id']==body.bag); remaining=t['packing']['remaining'][body.bag]+(bag.get('return_limit') or bag['limit'])-bag['limit']
    return engine.souvenir(items,t['packing']['assigned'],body.bag,body.extra,remaining)
@app.get('/api/kombi')
def kombi():
    with db() as c: return engine.kombi(read(c)['items'])
@app.get('/api/usage')
def usage():
    try:
        return ai.usage()
    except ai.BudgetError as error:
        raise HTTPException(409, str(error)) from error
@app.post('/api/ai/parse-trip')
def parse(req:TextRequest):
    try: return ai.parse_trip(req.text,req.confirmed,req.model,req.units,req.quote_token)
    except ai.BudgetError as e: raise HTTPException(409,str(e))
@app.get('/api/export')
def export():
    with db() as c:
        return {'application_data':read(c),'ai_cache':[dict(r) for r in c.execute('SELECT body FROM ai_cache WHERE owner=?',(owner.get(),))],'usage_log':[dict(r) for r in c.execute('SELECT month,day,task,units,status,model,input_tokens,output_tokens FROM ai_ledger WHERE owner=?',(owner.get(),))], 'scope':'Private Demo, keine vollständige Art.-15-Auskunft'}
@app.post('/api/reset')
def reset(body:IDs):
    with db() as c:
        c.execute('BEGIN IMMEDIATE');reset_data(c)
        # Quotenledger absichtlich behalten; kein Budget-Reset durch Datenlöschung.
    return {'deleted':'Inventar, Fotos, Reisen und KI-Cache; Quotenledger bleibt zur Budgetkontrolle erhalten.'}

@app.get('/api/models')
def models():
    try:return {'approved_registry':ai.registry()}
    except ai.BudgetError as e:raise HTTPException(409,str(e))
@app.post('/api/models/refresh')
def model_refresh(body:IDs):
    if owner.get()!='demo':raise HTTPException(403,'Nur Betreiber')
    try:return ai.provider_models()
    except ai.BudgetError as e:raise HTTPException(409,str(e))
@app.post('/api/weather')
def forecast(body:WeatherQuery):
    try:return weather.forecast(body)
    except weather.WeatherError as e:raise HTTPException(409,str(e))
@app.post('/api/ai/media/prepare')
def media_prepare(body:MediaRequest):
    try:return media.prepare(body)
    except ai.BudgetError as e:raise HTTPException(409,str(e))
@app.post('/api/items/{ident}/feedback')
def feedback(ident:str,body:Feedback):
    with db() as c:
        c.execute('BEGIN IMMEDIATE');s=read(c);item=next((i for i in s['items'] if i['id']==ident),None)
        if item is None:raise HTTPException(404,'Teil fehlt')
        item['preference']=body.preference;write(c,s);return item
@app.post('/api/trips/{ident}/copy')
def copy_trip(ident:str,body:Trip):
    with db() as c:get_trip(read(c),ident)
    return create_trip(body)
@app.get('/api/trips/{ident}/hand-preview')
def hand_preview(ident:str):
    with db() as c:t=get_trip(read(c),ident)
    ids={i for o in t['outfits'] for i in o['ids']}|set(t.get('worn',[])); bags=[b for b in t['bags'] if b['kind'] in ('hand','personal')]
    p=engine.packing(t['items_snapshot'],bags,ids,t['required'],t.get('worn',[]))
    return {'packing':p,'outfits':engine.rescue(t['items_snapshot'],t['occasions'],set(p['assigned'])|set(p['worn']),laundry_days=t.get('laundry_days',[]))}

@app.get('/api/trips/{ident}/return-preview')
def return_flight_preview(ident: str):
    with db() as c:
        trip = get_trip(read(c), ident)
    if not trip['approved']:
        raise HTTPException(409, 'Hinflug-Packplan zuerst freigeben.')
    return travel.return_preview(trip)

@app.post('/api/usage/limits')
def limits(body:Limits):
    if owner.get()!='demo':raise HTTPException(403,'Nur Betreiber')
    try:return ai.update_limits(body.month,body.day)
    except ai.BudgetError as e:raise HTTPException(409,str(e))

@app.post('/api/trips/{ident}/gallery-preview')
def gallery_preview(ident:str,body:MediaRequest):
    with db() as c:t=get_trip(read(c),ident)
    if body.task!='gallery' or not t['approved']:raise HTTPException(400,'Erst Outfitplan freigeben, dann Galerieszenen planen.')
    if not body.confirmed or body.reference_ids:raise HTTPException(409,'Nur ausdrücklich bestätigter Szenenplan ohne Personenreferenzen möglich.')
    try:return media.gallery_plan(t,body.count)
    except ai.BudgetError as e:raise HTTPException(409,str(e))

from pydantic import BaseModel,Field,ConfigDict
from fastapi.responses import Response
class PhotoUpload(BaseModel):
    model_config=ConfigDict(extra='forbid')
    item:str=Field(min_length=1,max_length=64)
    base64:str=Field(min_length=1,max_length=2_666_672)
class ConfirmDelete(BaseModel):
    model_config=ConfigDict(extra='forbid')
    confirmation:str=Field(max_length=30)
@app.get('/api/photos')
def photos():return privacy.photo_list()
@app.post('/api/photos')
def upload_photo(body:PhotoUpload):
    try:return privacy.put_photo(body.item,body.base64)
    except privacy.PrivacyError as e:raise HTTPException(400,str(e))
@app.get('/api/photos/{ident}')
def view_photo(ident:str):
    data=privacy.photo(ident)
    if data is None:raise HTTPException(404,'Foto fehlt')
    return Response(data,media_type='image/jpeg')
@app.post('/api/photos/{ident}/delete')
def remove_photo(ident:str,body:IDs):
    if not privacy.delete_photo(ident):raise HTTPException(404,'Foto fehlt')
    return {'deleted':True}
@app.get('/api/privacy/information')
def privacy_information():
    try:
        return privacy.notice()
    except privacy.PrivacyError as error:
        raise HTTPException(404, str(error)) from error
@app.get('/api/privacy/copy')
def privacy_copy():
    try:
        body = privacy.export_all()
    except privacy.PrivacyError as error:
        raise HTTPException(404, str(error)) from error
    return JSONResponse(body, headers={'Content-Disposition':'attachment; filename=KKK-Datenkopie.json'})
@app.post('/api/privacy/delete-account')
def privacy_delete(body:ConfirmDelete):
    if body.confirmation!='KONTO LÖSCHEN':raise HTTPException(400,'Bestätigung fehlt')
    try:return privacy.delete_account()
    except privacy.PrivacyError as e:raise HTTPException(403,str(e))

class JoinRequest(BaseModel):
    model_config=ConfigDict(extra='forbid')
    token:str=Field(min_length=30,max_length=128)
    password:str=Field(min_length=16,max_length=256)
@app.get('/join')
def join_page():
    if os.getenv('INVITES_ENABLED')!='1':raise HTTPException(404)
    if email_verify.enabled():
        from fastapi.responses import RedirectResponse
        return RedirectResponse('/join-email',status_code=303)
    return FileResponse(static/'join.html')
@app.post('/api/join')
def join(body:JoinRequest):
    if os.getenv('INVITES_ENABLED')!='1':raise HTTPException(404)
    if email_verify.enabled():raise HTTPException(403,'E-Mail-Bestätigung erforderlich; /join-email verwenden.')
    try:return enrollment.activate(body.token,body.password)
    except enrollment.EnrollmentError as e:raise HTTPException(400,str(e))

@app.post('/api/items/{ident}/edit')
def edit_item(ident:str,body:Item):
    with db() as c:
        c.execute('BEGIN IMMEDIATE');s=read(c);old=next((i for i in s['items'] if i['id']==ident),None)
        if old is None:raise HTTPException(404,'Teil fehlt')
        old.update(body.model_dump());write(c,s);return old
@app.post('/api/items/{ident}/delete')
def delete_item(ident:str,body:IDs):
    with db() as c:
        c.execute('BEGIN IMMEDIATE');s=read(c)
        if not any(i['id']==ident for i in s['items']):raise HTTPException(404,'Teil fehlt')
        c.execute('DELETE FROM photos WHERE owner=? AND item=?',(owner.get(),ident));invalidate_drafts(c);s['items']=[i for i in s['items'] if i['id']!=ident];write(c,s)
    return {'deleted':True,'note':'Historische Reise-Snapshots bleiben erhalten.'}
@app.post('/api/trips/{ident}/delete')
def delete_trip(ident:str,body:IDs):
    with db() as c:
        c.execute('BEGIN IMMEDIATE');s=read(c);get_trip(s,ident);s['trips']=[t for t in s['trips'] if t['id']!=ident];write(c,s);u=owner.get();c.execute('UPDATE accounts SET generation=generation+1 WHERE id=?',(u,));c.execute('DELETE FROM ai_cache WHERE owner=?',(u,));c.execute('UPDATE ai_ledger SET cache_key=NULL WHERE owner=?',(u,))
    return {'deleted':True}

# Pydantic's default error details may echo submitted passwords or photos.
from fastapi.exceptions import RequestValidationError
@app.exception_handler(RequestValidationError)
async def safe_validation(request,exc):
    return JSONResponse({'detail':[{'loc':e['loc'],'type':e['type'],'msg':'Ungültiger oder fehlender Wert'} for e in exc.errors()]},status_code=422)

from typing import Literal
class MediaInput(BaseModel):
    model_config=ConfigDict(extra='forbid')
    base64:str=Field(min_length=1,max_length=2_666_672)
    confirmed:bool=False
    model:str=Field(min_length=1,max_length=200)
    units:int=Field(gt=0,le=1_000_000_000)
@app.get('/api/ai/media-quote/{task}')
def media_quote(task:Literal['vision','transcribe']):
    try:return multimodal.quote(task)
    except ai.BudgetError as e:raise HTTPException(409,str(e))
@app.post('/api/ai/{task}')
def media_call(task:Literal['vision','transcribe'],body:MediaInput):
    try:return multimodal.run(task,body.base64,body.confirmed,body.model,body.units)
    except ai.BudgetError as e:raise HTTPException(409,str(e))

class LoginRequest(BaseModel):
    model_config=ConfigDict(extra='forbid')
    username:str=Field(min_length=1,max_length=80)
    password:str=Field(min_length=1,max_length=256)
@app.get('/login')
def login_page():
    if not sessions.enabled():raise HTTPException(404)
    return FileResponse(static/'login.html')
@app.post('/api/login')
def login(body:LoginRequest):
    if not sessions.enabled():raise HTTPException(404)
    token=sessions.create(body.username,body.password)
    if token is None:raise HTTPException(401,'Anmeldung fehlgeschlagen')
    response=JSONResponse({'authenticated':True});response.set_cookie(sessions.COOKIE,token,max_age=sessions.TTL,secure=True,httponly=True,samesite='strict',path='/');return response
@app.post('/api/logout')
def logout(request:Request,body:IDs):
    sessions.revoke(request.cookies.get(sessions.COOKIE));response=JSONResponse({'logged_out':True});response.delete_cookie(sessions.COOKIE,path='/',secure=True,httponly=True,samesite='strict');return response

@app.post('/api/privacy/clear-ai-cache')
def clear_ai_cache(body:IDs):
    with db() as c:
        c.execute('BEGIN IMMEDIATE');u=owner.get();c.execute('UPDATE accounts SET generation=generation+1 WHERE id=?',(u,));c.execute('DELETE FROM ai_cache WHERE owner=?',(u,));c.execute('UPDATE ai_ledger SET cache_key=NULL WHERE owner=?',(u,))
    return {'deleted':True,'note':'KI-Entwürfe gelöscht; laufende Ergebnisse werden verworfen. Budget bleibt erhalten.'}

@app.get('/recover')
def recover_page():
    if os.getenv('RECOVERY_ENABLED')!='1':raise HTTPException(404)
    return FileResponse(static/'recover.html')
@app.post('/api/recover')
def recover(body:JoinRequest):
    if os.getenv('RECOVERY_ENABLED')!='1':raise HTTPException(404)
    try:return recovery.redeem(body.token,body.password)
    except recovery.RecoveryError as e:raise HTTPException(400,str(e))

class PackImport(BaseModel):
    model_config=ConfigDict(extra='forbid')
    text:str=Field(min_length=1,max_length=8000)
@app.post('/api/import/utensils')
def import_utensils(body:PackImport):
    # Strict explicit weights. Atomic: never silently import partial lists.
    parsed=[]
    for line in body.text.splitlines():
        if not line.strip():continue
        parts=line.split(';')
        if len(parts)!=2 or not parts[0].strip() or not parts[1].strip().isascii() or not parts[1].strip().isdigit():raise HTTPException(400,'Je Zeile Name; Gewicht in g erforderlich.')
        try:parsed.append(Item(name=parts[0].strip(),grams=int(parts[1].strip()),category='other',source='estimate',wearable=False).model_dump())
        except ValueError:raise HTTPException(400,'Name oder Gewicht ungültig.')
    if not 1<=len(parsed)<=80:raise HTTPException(400,'1 bis 80 Einträge erforderlich.')
    with db() as c:
        c.execute('BEGIN IMMEDIATE');s=read(c);added=[];seen={(i['name'].strip().casefold(),i['grams']) for i in s['items'] if i['category']=='other'}
        for item in parsed:
            key=(item['name'].casefold(),item['grams'])
            if key in seen:continue
            seen.add(key);added.append({'id':uuid.uuid4().hex,**item})
        if len(s['items'])+len(added)>80:raise HTTPException(400,'Inventarlimit überschritten; nichts importiert.')
        s['items'].extend(added);write(c,s)
    return {'added':added,'duplicates':len(parsed)-len(added),'note':'Als geschätzte Utensilien gespeichert. Für Reise als Pflichtstücke auswählen.'}

from . import image_ai
class ImagePreviewRequest(BaseModel):
    scene:int=Field(default=1,ge=1,le=20)
    use_clothes:bool=False
    model_config=ConfigDict(extra='forbid')
    task:Literal['avatar','gallery']
    outfit_number:int=Field(ge=1,le=60)
    base64:str=Field(min_length=1,max_length=2_666_672)
    confirmed:bool=False
    own_photo:bool=False
    model:str=Field(min_length=1,max_length=200)
    units:int=Field(gt=0,le=1_000_000_000)
@app.get('/api/image-preview/quote/{task}')
def image_preview_quote(task:Literal['avatar','gallery']):
    try:return multimodal.quote(task)
    except ai.BudgetError as e:raise HTTPException(409,str(e))
@app.post('/api/image-preview/{ident}')
def image_preview(ident:str,body:ImagePreviewRequest):
    try:return image_ai.generate(ident,body.outfit_number,body.task,body.base64,body.confirmed,body.own_photo,body.model,body.units,body.scene,body.use_clothes)
    except ai.BudgetError as e:raise HTTPException(409,str(e))

from . import travel
from datetime import date
class OutfitChange(BaseModel):
    model_config=ConfigDict(extra='forbid')
    ids:list[str]=Field(min_length=2,max_length=4)
class CloneTrip(BaseModel):
    model_config=ConfigDict(extra='forbid')
    start:date
    end:date
class StationLocation(BaseModel):
    model_config=ConfigDict(extra='forbid')
    index:int=Field(ge=0,le=19)
    latitude:float=Field(ge=-90,le=90)
    longitude:float=Field(ge=-180,le=180)
class StationWeather(BaseModel):
    model_config=ConfigDict(extra='forbid')
    confirmed:bool=False
    coordinates:list[StationLocation]=Field(min_length=1,max_length=20)

def invalidate_drafts(c):
    u=owner.get();c.execute('UPDATE accounts SET generation=generation+1 WHERE id=?',(u,));c.execute('DELETE FROM ai_cache WHERE owner=?',(u,));c.execute('UPDATE ai_ledger SET cache_key=NULL WHERE owner=?',(u,))

@app.get('/api/trips/{ident}/alternatives/{number}')
def outfit_alternatives(ident:str,number:int):
    with db() as c:t=get_trip(read(c),ident)
    try:return travel.alternatives(t,number)
    except travel.TravelError as e:raise HTTPException(400,str(e))
@app.post('/api/trips/{ident}/outfit/{number}')
def change_outfit(ident:str,number:int,body:OutfitChange):
    with db() as c:
        c.execute('BEGIN IMMEDIATE');s=read(c);t=get_trip(s,ident)
        try:p=travel.apply_outfit(t,number,body.ids)
        except travel.TravelError as e:raise HTTPException(400,str(e))
        invalidate_drafts(c);write(c,s);return {'trip':t,'packing_preview':p,'note':'Neu freigeben; bisheriger Packstatus zurückgesetzt.'}
@app.post('/api/trips/{ident}/clone')
def clone_saved_trip(ident:str,body:CloneTrip):
    with db() as c:t=get_trip(read(c),ident)
    try:profile=travel.clone_body(t,body.start,body.end)
    except travel.TravelError as e:raise HTTPException(400,str(e))
    return create_trip(profile)
@app.post('/api/trips/{ident}/station-weather')
def station_weather(ident:str,body:StationWeather):
    if not body.confirmed:raise HTTPException(400,'Koordinatenübertragung bestätigen.')
    with db() as c:original=get_trip(read(c),ident); epoch=generation(c)
    try:forecasts,sources=travel.station_forecasts(original,body.coordinates)
    except (travel.TravelError,weather.WeatherError) as e:raise HTTPException(409,str(e))
    with db() as c:
        c.execute('BEGIN IMMEDIATE');s=read(c);t=get_trip(s,ident)
        if t!=original or generation(c)!=epoch:raise HTTPException(409,'Reise inzwischen geändert; Wetter erneut prüfen.')
        travel.apply_weather(t,forecasts,sources);invalidate_drafts(c);write(c,s);return t

class EmailStart(BaseModel):
    model_config=ConfigDict(extra='forbid')
    token:str=Field(min_length=30,max_length=128)
class EmailActivate(EmailStart):
    code:str=Field(min_length=30,max_length=128)
    password:str=Field(min_length=16,max_length=256)
@app.get('/join-email')
def join_email_page():
    if not email_verify.enabled():raise HTTPException(404)
    return FileResponse(static/'join-email.html')
@app.post('/api/email-start')
def email_start(body:EmailStart):
    if not email_verify.enabled():raise HTTPException(404)
    try:return email_verify.start(body.token)
    except email_verify.EmailError as e:raise HTTPException(400,str(e))
@app.post('/api/email-activate')
def email_activate(body:EmailActivate):
    if not email_verify.enabled():raise HTTPException(404)
    try:return email_verify.activate(body.token,body.code,body.password)
    except email_verify.EmailError as e:raise HTTPException(400,str(e))

from . import commands
class CommandPreview(BaseModel):
    model_config=ConfigDict(extra='forbid')
    text:str=Field(min_length=1,max_length=500)
class CommandApply(CommandPreview):
    revision:str=Field(pattern=r'^[a-f0-9]{64}$')
    confirmed:bool=False
@app.post('/api/trips/{ident}/command-preview')
def command_preview(ident:str,body:CommandPreview):
    with db() as c:t=get_trip(read(c),ident)
    try:return commands.preview(t,body.text)
    except travel.TravelError as e:raise HTTPException(400,str(e))
@app.post('/api/trips/{ident}/command-apply')
def command_apply(ident:str,body:CommandApply):
    if not body.confirmed:raise HTTPException(400,'Änderung ausdrücklich bestätigen.')
    with db() as c:
        c.execute('BEGIN IMMEDIATE');s=read(c);t=get_trip(s,ident)
        if commands.revision(t)!=body.revision:raise HTTPException(409,'Reise geändert. Neue Vorschau erforderlich.')
        try:p=commands.preview(t,body.text);packing=travel.apply_outfit(t,p['number'],p['ids'])
        except travel.TravelError as e:raise HTTPException(400,str(e))
        invalidate_drafts(c);write(c,s);return {'trip':t,'packing_preview':packing,'billable_calls':0}

from . import offline as offline_pack
class OfflineStatus(BaseModel):
    model_config=ConfigDict(extra='forbid')
    version:Literal[1]
    trip:str=Field(min_length=1,max_length=64)
    revision:str=Field(pattern=r'^[a-f0-9]{64}$')
    ids:list[str]=Field(max_length=80)
    confirmed:bool=False
@app.get('/api/trips/{ident}/offline')
def download_offline(ident:str):
    with db() as c:t=get_trip(read(c),ident)
    if not t['approved']:raise HTTPException(400,'Erst freigeben.')
    return Response(offline_pack.page(t),media_type='text/html',headers={'Content-Disposition':'attachment; filename=KKK-Packliste.html'})
@app.post('/api/offline/status')
def import_offline(body:OfflineStatus):
    with db() as c:
        c.execute('BEGIN IMMEDIATE');s=read(c);t=get_trip(s,body.trip)
        try:delta=offline_pack.check(t,body)
        except ValueError as e:raise HTTPException(409,str(e))
        if body.confirmed:
            travel.replace_actual(t, body.ids);write(c,s)
        return {'applied':body.confirmed,**delta}

from . import assist
from .schemas import TripDraft
class ShoppingProduct(BaseModel):
    model_config=ConfigDict(extra='forbid')
    item:Item
    price_cents:int=Field(ge=1,le=1_000_000)
class ShoppingRequest(BaseModel):
    model_config=ConfigDict(extra='forbid')
    products:list[ShoppingProduct]=Field(min_length=1,max_length=8)
    budget_cents:int=Field(ge=1,le=2_000_000)
@app.post('/api/assist/questions')
def assist_questions(body:TripDraft):
    return assist.questions(body.model_dump(mode='json'))
@app.post('/api/shopping/compare')
def shopping_compare(body:ShoppingRequest):
    with db() as c:items=read(c)['items']
    return assist.compare(items,[{**p.model_dump(),'index':i+1} for i,p in enumerate(body.products)],body.budget_cents)
@app.get('/api/gallery/{ident}')
def gallery_saved(ident:str):
    with db() as c:
        t=get_trip(read(c),ident)
        rows=c.execute('SELECT key,body FROM ai_cache WHERE owner=? AND generation=?',(owner.get(),generation(c))).fetchall()
    result=[]
    for row in rows:
        value=json.loads(row['body'])
        if value.get('task') in ('avatar','gallery') and value.get('trip_id')==ident and value.get('image_base64'):
            result.append({'key':row['key'],'scene':value['scene'],'task':value['task'],'model':value['model'],'label':value['label']})
    return {'images':sorted(result,key=lambda x:(x['task'],x['scene'],x['key'])),'billable_calls':0}
@app.get('/api/gallery/{ident}/{key}')
def gallery_download(ident:str,key:str):
    with db() as c:
        get_trip(read(c),ident)
        row=c.execute('SELECT body FROM ai_cache WHERE owner=? AND generation=? AND key=?',(owner.get(),generation(c),key)).fetchone()
    if row:
        value=json.loads(row[0])
        if value.get('trip_id')==ident and value.get('task') in ('avatar','gallery') and value.get('image_base64'):
            return Response(base64.b64decode(value['image_base64']),media_type='image/png',headers={'Content-Disposition':'attachment; filename=KKK-KI-Bild.png'})
    raise HTTPException(404,'Bild nicht gefunden.')

from . import consent
class RecoveryEmail(BaseModel):
    model_config=ConfigDict(extra='forbid')
    username:str=Field(min_length=1,max_length=80)
@app.post('/api/recover-email')
def recover_email(body: RecoveryEmail, background: BackgroundTasks):
    if os.getenv('RECOVERY_ENABLED') != '1' or os.getenv('RECOVERY_EMAIL_ENABLED') != '1':
        raise HTTPException(404)
    return recovery.request_email(body.username, background.add_task)
class ConsentCreate(BaseModel):
    model_config=ConfigDict(extra='forbid')
    alias:str=Field(min_length=1,max_length=80)
class ConsentDecision(BaseModel):
    model_config=ConfigDict(extra='forbid')
    code:str=Field(min_length=43,max_length=43)
    action:Literal['accept','revoke']
    share:bool=False
@app.get('/consent')
def consent_page():
    if not consent.enabled():raise HTTPException(404)
    return FileResponse(static/'consent.html')
@app.post('/api/consent/decision')
def consent_decision(body:ConsentDecision):
    if not consent.enabled():raise HTTPException(404)
    try:return consent.decision(body.code,body.action,body.share)
    except consent.ConsentError as e:raise HTTPException(400,str(e))
@app.get('/api/consent')
def consent_list():
    if not consent.enabled():raise HTTPException(404)
    return consent.list_own()
@app.post('/api/consent')
def consent_create(body:ConsentCreate):
    if not consent.enabled():raise HTTPException(404)
    try:return consent.create(body.alias)
    except consent.ConsentError as e:raise HTTPException(400,str(e))
@app.post('/api/consent/{ident}/delete')
def consent_delete(ident:str,body:IDs):
    if not consent.enabled() or not consent.remove(ident):raise HTTPException(404)
    return {'deleted':True}

class PlaceQuery(BaseModel):
    model_config=ConfigDict(extra='forbid')
    name:str=Field(min_length=2,max_length=120)
    confirmed:bool=False
@app.post('/api/weather/locate')
def weather_locate(body:PlaceQuery):
    try:return weather.locate(body.name,body.confirmed)
    except weather.WeatherError as e:raise HTTPException(409,str(e))

@app.post('/api/text-quote')
def text_quote(body:TextRequest):
    try:return ai.trip_quote(body.text)
    except ai.BudgetError as e:raise HTTPException(409,str(e))
