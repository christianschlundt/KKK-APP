"""Invitation-based companion declarations; not a verified identity or permission to upload photos yet."""
import secrets,time,hashlib,os
from .storage import db,owner
class ConsentError(ValueError):pass
def digest(token):return hashlib.sha256(token.encode()).hexdigest()
def enabled():return os.getenv('COMPANION_CONSENT_ENABLED')=='1'
def create(alias):
    u=owner.get();token=secrets.token_urlsafe(32);ident=secrets.token_hex(16)
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        if c.execute('SELECT COUNT(*) FROM companion_consent WHERE owner=?',(u,)).fetchone()[0]>=20:raise ConsentError('Einladungslimit erreicht.')
        c.execute('INSERT INTO companion_consent VALUES(?,?,?,?,?,?,0,NULL)',(u,ident,alias,digest(token),int(time.time())+86400,'pending'))
    return {'id':ident,'code':token,'note':'Vertraulich an die erwachsene Begleitperson senden. Kein Foto-Upload freigeschaltet.'}
def decision(token,action,share=False):
    with db() as c:
        c.execute('BEGIN IMMEDIATE');r=c.execute('SELECT * FROM companion_consent WHERE digest=?',(digest(token),)).fetchone()
        if not r or (action=='accept' and (r['expires']<=int(time.time()) or r['status']!='pending')):raise ConsentError('Einladung ungültig oder abgelaufen.')
        status='accepted' if action=='accept' else 'revoked'
        c.execute('UPDATE companion_consent SET status=?,share=?,decided_at=? WHERE id=?',(status,int(share and action=='accept'),int(time.time()),r['id']))
    return {'status':status}
def list_own():
    with db() as c:return [dict(r) for r in c.execute('SELECT id,alias,expires,status,share,decided_at FROM companion_consent WHERE owner=?',(owner.get(),))]
def remove(ident):
    with db() as c:return c.execute('DELETE FROM companion_consent WHERE owner=? AND id=?',(owner.get(),ident)).rowcount==1
