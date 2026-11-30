"""Opt-in secure browser sessions. Store only digests, fixed expiry; no bearer in JS."""
import hashlib,secrets,time,os
from .storage import db,authenticate,password_hash
COOKIE='kkk_session'
TTL=8*3600

def digest(token):return hashlib.sha256(token.encode()).hexdigest()
def enabled():return os.getenv('SESSIONS_ENABLED')=='1'
def create(username,password):
    if not 1<=len(username)<=80 or not 1<=len(password)<=256:return None
    if username=='demo':
        u=authenticate(username,password);snapshot=None
        if not u:return None
    else:
        with db() as c:r=c.execute('SELECT id,password_hash FROM accounts WHERE username=?',(username,)).fetchone()
        candidate=password_hash(password,r['password_hash'].split(':')[0] if r else '0'*32)
        if not r or not secrets.compare_digest(candidate,r['password_hash']):return None
        u=r['id'];snapshot=r['password_hash']
    token=secrets.token_urlsafe(32);now=int(time.time())
    with db() as c:
        c.execute('BEGIN IMMEDIATE');c.execute('DELETE FROM sessions WHERE expires<=?',(now,))
        row=c.execute('SELECT password_hash FROM accounts WHERE id=?',(u,)).fetchone()
        if not row or (snapshot is not None and not secrets.compare_digest(snapshot,row[0])):return None
        c.execute('INSERT INTO sessions VALUES(?,?,?)',(digest(token),u,now+TTL))
    return token

def resolve(token):
    if not token or len(token)!=43:return None
    with db() as c:
        r=c.execute('SELECT owner FROM sessions WHERE digest=? AND expires>?',(digest(token),int(time.time()))).fetchone()
        return r[0] if r else None

def revoke(token):
    if token and len(token)==43:
        with db() as c:c.execute('DELETE FROM sessions WHERE digest=?',(digest(token),))
