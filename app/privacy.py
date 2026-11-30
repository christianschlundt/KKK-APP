"""Owner-scoped photo storage and privacy operations. No external transmission."""
import base64, binascii, hashlib, io, warnings, datetime
from PIL import Image, ImageOps
from .storage import db, owner, read, generation, reset

class PrivacyError(ValueError): pass
MAX_BYTES=2_000_000
MAX_PIXELS=16_000_000
MAX_PHOTOS=100

def clean_photo(encoded):
    try:
        raw=base64.b64decode(encoded,validate=True)
        if not raw or len(raw)>MAX_BYTES: raise PrivacyError('Bild zu groß oder leer.')
        with warnings.catch_warnings():
            warnings.simplefilter('error',Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(raw)) as im:
                if im.format not in ('JPEG','PNG','WEBP') or im.width*im.height>MAX_PIXELS or getattr(im,'is_animated',False):raise PrivacyError('Nur einzelne JPEG-, PNG- oder WebP-Bilder bis 16 MP.')
                im=ImageOps.exif_transpose(im).convert('RGB');im.thumbnail((1280,1280));out=io.BytesIO()
                # Construct fresh pixels, do not propagate EXIF/ICC/comments.
                fresh=Image.new('RGB',im.size);fresh.paste(im);fresh.save(out,format='JPEG',quality=82,optimize=True)
                return out.getvalue()
    except PrivacyError:raise
    except (ValueError,OSError,binascii.Error,Image.DecompressionBombError,Image.DecompressionBombWarning):raise PrivacyError('Ungültige Bilddatei.')

def put_photo(item,encoded):
    u=owner.get()
    with db() as c:epoch=generation(c,u)
    data=clean_photo(encoded); digest=hashlib.sha256(data).hexdigest()
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        if generation(c,u)!=epoch:raise PrivacyError('Daten wurden inzwischen gelöscht.')
        if not c.execute('SELECT 1 FROM inventory WHERE owner=? AND id=?',(u,item)).fetchone():raise PrivacyError('Kleidungsstück fehlt.')
        old=c.execute('SELECT id FROM photos WHERE owner=? AND item=? AND digest=?',(u,item,digest)).fetchone()
        if old:return {'id':old[0],'cached':True,'bytes':len(data)}
        if c.execute('SELECT COUNT(*) FROM photos WHERE owner=?',(u,)).fetchone()[0]>=MAX_PHOTOS:raise PrivacyError('Fotolimit erreicht.')
        import uuid
        ident=uuid.uuid4().hex;c.execute('INSERT INTO photos VALUES(?,?,?,?,?)',(u,ident,item,digest,data));return {'id':ident,'cached':False,'bytes':len(data)}

def photo_list():
    with db() as c:return [dict(r) for r in c.execute('SELECT id,item,length(data) AS bytes FROM photos WHERE owner=? ORDER BY rowid',(owner.get(),))]
def photo(ident):
    with db() as c:
        r=c.execute('SELECT data FROM photos WHERE owner=? AND id=?',(owner.get(),ident)).fetchone();return r[0] if r else None
def delete_photo(ident):
    with db() as c:
        c.execute('BEGIN IMMEDIATE');u=owner.get()
        deleted=c.execute('DELETE FROM photos WHERE owner=? AND id=?',(u,ident)).rowcount==1
        if deleted:
            c.execute('UPDATE accounts SET generation=generation+1 WHERE id=?',(u,))
            c.execute('DELETE FROM ai_cache WHERE owner=?',(u,))
            c.execute('UPDATE ai_ledger SET cache_key=NULL WHERE owner=?',(u,))
        return deleted

def notice():
    return {'status':'Entwurf – Betreiberangaben vor Freigabe ergänzen','controller':None,'purposes':['Reise- und Outfitplanung','Kontoverwaltung und Sitzungsverwaltung','KI-Budgetkontrolle'],'categories':['Kontoname und ggf. bestätigte E-Mail-Adresse','Kleidungsdaten und Fotos','Reiseprofile','KI-Entwürfe einschließlich Transkripten und Nutzungsdaten'],'possible_recipients':['Hosting: Abacus.AI (vorgesehen)','RouteLLM bei bestätigten Text-, Bild- oder Audioaufrufen (nur nach Betreiberfreigabe)','Open-Meteo bei bestätigten Wetterabfragen','Optionaler SMTP-Anbieter für E-Mail-Bestätigung (Betreiberangaben ergänzen)'],'retention':'Bis Löschung; nutzerbezogene Quoten bleiben bei Daten-Reset bestehen. Konkrete Aufbewahrungsfristen und Backups noch festzulegen.','rights':['Auskunft','Berichtigung','Löschung','Einschränkung','Datenübertragbarkeit','Widerspruch','Beschwerde bei einer Aufsichtsbehörde'],'missing':['Verantwortlicher und Kontakt','Rechtsgrundlagen je Zweck','tatsächliche Empfänger und Drittlandgarantien','konkrete Löschfristen','Datenherkunft und Pflichtangaben abschließend prüfen'],'automated_decisions':'Keine Entscheidungen mit rechtlicher oder vergleichbar erheblicher Wirkung vorgesehen.'}

def export_all():
    u=owner.get()
    with db() as c:
        c.execute('BEGIN')
        account=c.execute('SELECT id,username FROM accounts WHERE id=?',(u,)).fetchone()
        if account is None:raise PrivacyError('Konto fehlt.')
        mail=c.execute('SELECT email,verified_at FROM verified_emails WHERE owner=?',(u,)).fetchone()
        return {'account':dict(account),'verified_email':dict(mail) if mail else None,'companion_consent':[dict(r) for r in c.execute('SELECT id,alias,expires,status,share,decided_at FROM companion_consent WHERE owner=?',(u,))],'application_data':read(c,u),'photos':[{'id':r['id'],'item':r['item'],'mime':'image/jpeg','base64':base64.b64encode(r['data']).decode()} for r in c.execute('SELECT id,item,data FROM photos WHERE owner=?',(u,))],'ai_cache':[dict(r) for r in c.execute('SELECT body FROM ai_cache WHERE owner=?',(u,))],'usage_log':[dict(r) for r in c.execute('SELECT month,day,task,units,status,model,input_tokens,output_tokens FROM ai_ledger WHERE quota_owner=?',(u,))],'information':notice()}

def delete_account():
    u=owner.get()
    if u=='demo':raise PrivacyError('Betreiberkonto kann nicht über die App gelöscht werden.')
    with db() as c:
        c.execute('BEGIN IMMEDIATE');reset(c,u);c.execute('UPDATE ai_ledger SET quota_owner=NULL WHERE quota_owner=?',(u,));c.execute('DELETE FROM accounts WHERE id=?',(u,))
    return {'deleted':True,'note':'Aktive App-Daten entfernt; anonymisierte Budgetbuchungen bleiben. Backups und externe Anbieter separat prüfen.'}
