"""Operator-issued, expiring, single-use invitations. Not email verification."""
import hashlib,secrets,time,re
from .storage import db,password_hash
class EnrollmentError(ValueError):pass

def issue(username,ttl=86400):
    if not re.fullmatch(r'[A-Za-z0-9_.@+-]{1,80}',username) or username=='demo' or not 60<=ttl<=86400:raise EnrollmentError('Ungültige Einladung.')
    token=secrets.token_urlsafe(32); digest=hashlib.sha256(token.encode()).hexdigest()
    with db() as c:
        c.execute('BEGIN IMMEDIATE');c.execute('DELETE FROM invitations WHERE expires<=? OR username=?',(int(time.time()),username))
        if c.execute('SELECT 1 FROM accounts WHERE username=?',(username,)).fetchone():raise EnrollmentError('Konto existiert.')
        c.execute('INSERT INTO invitations VALUES(?,?,?)',(digest,username,int(time.time())+ttl))
    return token

def activate(token,password):
    if not 16<=len(password)<=256 or not 30<=len(token)<=128:raise EnrollmentError('Ungültige Einladung oder Passwort.')
    digest=hashlib.sha256(token.encode()).hexdigest()
    with db() as c:
        c.execute('BEGIN IMMEDIATE');r=c.execute('SELECT username FROM invitations WHERE digest=? AND expires>?',(digest,int(time.time()))).fetchone()
        if not r or c.execute('SELECT 1 FROM invite_mail WHERE invite=?',(digest,)).fetchone() or c.execute('SELECT 1 FROM accounts WHERE username=?',(r[0],)).fetchone():raise EnrollmentError('Einladung ungültig oder abgelaufen.')
        c.execute('INSERT INTO accounts VALUES(?,?,?,0)',(secrets.token_hex(16),r[0],password_hash(password)));c.execute('DELETE FROM invitations WHERE digest=?',(digest,));return {'username':r[0],'activated':True}

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('username');a=p.parse_args();print(issue(a.username))
