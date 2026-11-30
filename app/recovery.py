"""Operator-issued recovery codes for private accounts; manual identity verification first."""
import secrets,time,hashlib
from .storage import db,password_hash
class RecoveryError(ValueError):pass
def issue(username,ttl=1800):
    if username=='demo' or not 60<=ttl<=3600:raise RecoveryError('Ungültiger Wiederherstellungsauftrag.')
    token=secrets.token_urlsafe(32)
    with db() as c:
        c.execute('BEGIN IMMEDIATE');r=c.execute('SELECT id FROM accounts WHERE username=?',(username,)).fetchone()
        if r is None:raise RecoveryError('Konto nicht gefunden.')
        c.execute('DELETE FROM recovery WHERE owner=? OR expires<=?',(r[0],int(time.time())))
        c.execute('INSERT INTO recovery VALUES(?,?,?)',(hashlib.sha256(token.encode()).hexdigest(),r[0],int(time.time())+ttl))
    return token
def redeem(token,password):
    if not 30<=len(token)<=128 or not 16<=len(password)<=256:raise RecoveryError('Ungültige Eingabe.')
    with db() as c:
        c.execute('BEGIN IMMEDIATE');r=c.execute('SELECT owner FROM recovery WHERE digest=? AND expires>?',(hashlib.sha256(token.encode()).hexdigest(),int(time.time()))).fetchone()
        if r is None:raise RecoveryError('Code ungültig oder abgelaufen.')
        u=r[0];c.execute('UPDATE accounts SET password_hash=? WHERE id=?',(password_hash(password),u));c.execute('DELETE FROM sessions WHERE owner=?',(u,));c.execute('DELETE FROM recovery WHERE owner=?',(u,))
    return {'changed':True}
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description='Identität vor Ausstellung manuell prüfen; Code vertraulich übermitteln.');p.add_argument('username');a=p.parse_args();print(issue(a.username))

def request_email(username):
    """Generic response; per-account persisted cooldown. No automatic retries."""
    from . import email_verify
    result={'accepted':True,'note':'Falls ein bestätigtes Konto vorhanden ist, kann eine Nachricht eintreffen.'}
    if username=='demo':return result
    now=int(time.time());token=secrets.token_urlsafe(32)
    with db() as c:
        c.execute('BEGIN IMMEDIATE');r=c.execute('SELECT a.id,e.email FROM accounts a JOIN verified_emails e ON e.owner=a.id WHERE a.username=?',(username,)).fetchone()
        if not r:return result
        u=r['id'];last=c.execute('SELECT sent_at FROM recovery_mail WHERE owner=?',(u,)).fetchone()
        if last and last[0]+900>now:return result
        c.execute('INSERT OR REPLACE INTO recovery_mail VALUES(?,?)',(u,now));c.execute('DELETE FROM recovery WHERE owner=?',(u,));c.execute('INSERT INTO recovery VALUES(?,?,?)',(hashlib.sha256(token.encode()).hexdigest(),u,now+900))
    try:email_verify.send_code(r['email'],token,True)
    except email_verify.EmailError:pass
    return result
