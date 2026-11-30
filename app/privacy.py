"""Owner-scoped photo storage and privacy operations. No external transmission."""
import base64, binascii, hashlib, io, os, warnings
from typing import Annotated
from pydantic import Field, StringConstraints, ValidationError
from PIL import Image, ImageOps
from .storage import db, owner, read, generation, reset
from .schemas import Strict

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

class PrivacyController(Strict):
    name: Annotated[str, StringConstraints(min_length=1, max_length=200, strip_whitespace=True)]
    contact: Annotated[str, StringConstraints(min_length=1, max_length=300, strip_whitespace=True)]

class PrivacyPurpose(Strict):
    purpose: Annotated[str, StringConstraints(min_length=1, max_length=200, strip_whitespace=True)]
    legal_basis: Annotated[str, StringConstraints(min_length=1, max_length=300, strip_whitespace=True)]

class PrivacyRecipient(Strict):
    name: Annotated[str, StringConstraints(min_length=1, max_length=200, strip_whitespace=True)]
    purpose: Annotated[str, StringConstraints(min_length=1, max_length=200, strip_whitespace=True)]
    processing_location: Annotated[str, StringConstraints(min_length=1, max_length=200, strip_whitespace=True)]

class PrivacyOperatorInfo(Strict):
    controller: PrivacyController
    purposes: list[PrivacyPurpose] = Field(min_length=1, max_length=16)
    recipients: list[PrivacyRecipient] = Field(min_length=1, max_length=16)
    retention: Annotated[str, StringConstraints(min_length=1, max_length=1500, strip_whitespace=True)]
    data_sources: Annotated[str, StringConstraints(min_length=1, max_length=1500, strip_whitespace=True)]
    transfer_safeguards: Annotated[str, StringConstraints(min_length=1, max_length=1500, strip_whitespace=True)]

def operator_information():
    raw = os.getenv('PRIVACY_INFO_JSON', '').strip()
    if not raw:
        return None, 'Betreiberangaben ergänzen.'
    if len(raw) <= 16_000:
        try:
            return PrivacyOperatorInfo.model_validate_json(raw).model_dump(), None
        except ValidationError:
            pass
    return None, 'Betreiberangaben ungültig. PRIVACY_INFO_JSON prüfen.'

def account_information(state, photo_count, companion_count, cached_count, has_email, reservation_count):
    info, problem = operator_information()
    weather_records = sum(len(trip.get('weather_sources', [])) for trip in state['trips'])
    scope = {
        'inventory_items': len(state['items']), 'trips': len(state['trips']),
        'clothing_photos': photo_count, 'companion_records': companion_count,
        'verified_email': has_email, 'cached_ai_results': cached_count,
        'weather_station_records': weather_records, 'ai_reservations': reservation_count,
    }
    categories = ['Kontokennung']
    for present, title in (
        (has_email, 'Bestätigte E-Mail-Adresse'),
        (scope['inventory_items'], 'Kleidungsdaten'),
        (scope['trips'], 'Reiseprofile und Packstatus'),
        (photo_count, 'Kleidungsfotos'),
        (companion_count, 'Gespeicherte Erklärungen zu Begleitpersonen'),
        (weather_records, 'Gespeichertes Stationswetter'),
        (cached_count, 'Gespeicherte KI-Ergebnisse'),
        (reservation_count, 'KI-Reservierungen und Statusangaben'),
    ):
        if present:
            categories.append(title)
    return {
        'status': 'Entwurf – Betreiberangaben prüfen' if problem else 'Kontobezogene Auskunft mit Betreiberangaben',
        'controller': info['controller'] if info else None,
        'purposes': [purpose['purpose'] for purpose in info['purposes']] if info else
                    ['Konto und Sitzungen', 'Reise- und Outfitplanung', 'KI-Budgetkontrolle bei Aktivierung'],
        'categories': categories,
        'possible_recipients': ['Hosting-Betreiber', 'RouteLLM bei freigegebenen Modellaufrufen',
                                'Open-Meteo bei aktiviertem Wetter', 'SMTP bei aktiviertem E-Mail-Dienst'],
        'retention': info['retention'] if info else 'Löschfristen einschließlich Backups beim Betreiber erfragen.',
        'rights': ['Auskunft', 'Berichtigung', 'Löschung', 'Einschränkung', 'Datenübertragbarkeit',
                   'Widerspruch', 'Beschwerde bei einer Aufsichtsbehörde'],
        'missing': [problem] if problem else [],
        'automated_decisions': 'Keine Entscheidungen mit rechtlicher oder vergleichbar erheblicher Wirkung vorgesehen.',
        'account_scope': scope,
        'operator_information': info,
        'scope_note': 'Die Angaben zum Konto beruhen auf gespeicherten App-Daten. '
                      'Eine Reservierung belegt keine erfolgreiche Datenübertragung. '
                      'Direkte Wetterabfragen, Anbieterprotokolle und Backups können zusätzliche Auskünfte erfordern.',
    }

def account_usage(c, user):
    return [dict(r) for r in c.execute(
        'SELECT month,day,task,units,status,model,input_tokens,output_tokens FROM ai_ledger WHERE quota_owner=?',
        (user,),
    )]

def notice():
    u = owner.get()
    with db() as c:
        c.execute('BEGIN')
        if not c.execute('SELECT 1 FROM accounts WHERE id=?', (u,)).fetchone():
            raise PrivacyError('Konto fehlt.')
        photos = c.execute('SELECT COUNT(*) FROM photos WHERE owner=?', (u,)).fetchone()[0]
        companions = c.execute('SELECT COUNT(*) FROM companion_consent WHERE owner=?', (u,)).fetchone()[0]
        cached = c.execute('SELECT COUNT(*) FROM ai_cache WHERE owner=?', (u,)).fetchone()[0]
        has_email = c.execute('SELECT 1 FROM verified_emails WHERE owner=?', (u,)).fetchone() is not None
        reserved = c.execute('SELECT COUNT(*) FROM ai_ledger WHERE quota_owner=?', (u,)).fetchone()[0]
        return account_information(read(c, u), photos, companions, cached, has_email, reserved)

def export_all():
    u = owner.get()
    with db() as c:
        c.execute('BEGIN')
        account = c.execute('SELECT id,username FROM accounts WHERE id=?', (u,)).fetchone()
        if account is None:
            raise PrivacyError('Konto fehlt.')
        mail = c.execute('SELECT email,verified_at FROM verified_emails WHERE owner=?', (u,)).fetchone()
        companions = [dict(r) for r in c.execute(
            'SELECT id,alias,expires,status,share,decided_at FROM companion_consent WHERE owner=?', (u,),
        )]
        state = read(c, u)
        photos = [
            {'id': row['id'], 'item': row['item'], 'mime': 'image/jpeg',
             'base64': base64.b64encode(row['data']).decode()}
            for row in c.execute('SELECT id,item,data FROM photos WHERE owner=?', (u,))
        ]
        cached = [dict(row) for row in c.execute('SELECT body FROM ai_cache WHERE owner=?', (u,))]
        usage = account_usage(c, u)
        return {
            'account': dict(account), 'verified_email': dict(mail) if mail else None,
            'companion_consent': companions, 'application_data': state,
            'photos': photos, 'ai_cache': cached, 'usage_log': usage,
            'information': account_information(state, len(photos), len(companions), len(cached), mail is not None, len(usage)),
        }

def delete_account():
    u=owner.get()
    if u=='demo':raise PrivacyError('Betreiberkonto kann nicht über die App gelöscht werden.')
    with db() as c:
        c.execute('BEGIN IMMEDIATE');reset(c,u);c.execute('UPDATE ai_ledger SET quota_owner=NULL WHERE quota_owner=?',(u,));c.execute('DELETE FROM accounts WHERE id=?',(u,))
    return {'deleted':True,'note':'Aktive App-Daten entfernt; anonymisierte Budgetbuchungen bleiben. Backups und externe Anbieter separat prüfen.'}
