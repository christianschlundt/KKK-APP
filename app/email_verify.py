"""Private invite + mailbox possession confirmation; no public signup.
A separate one-time email code is requested by the invited user. SMTP/TLS only.
"""
import argparse, hashlib, os, re, secrets, smtplib, ssl, time
from email.message import EmailMessage
from .storage import db,password_hash
from . import enrollment
class EmailError(ValueError):pass
TTL=900
COOLDOWN=90

def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def valid_email(value):
    # Deliberately conservative ASCII mailbox subset; no header/control injection.
    return isinstance(value,str) and len(value)<=254 and bool(re.fullmatch(r'[A-Za-z0-9.!#$%&\x27*+/=?^_`{|}~-]+@[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?\.[A-Za-z]{2,63}',value)) and '..' not in value

def enabled():return os.getenv('EMAIL_VERIFY_ENABLED')=='1' and os.getenv('INVITES_ENABLED')=='1'

def issue(username,email,ttl=86400):
    if not valid_email(email):raise EmailError('Ungültige E-Mail-Adresse.')
    if not re.fullmatch(r'[A-Za-z0-9_.@+-]{1,80}',username) or username=='demo' or not 60<=ttl<=86400:raise EmailError('Ungültige Einladung.')
    token=secrets.token_urlsafe(32); now=int(time.time())
    with db() as c:
        c.execute('BEGIN IMMEDIATE');c.execute('DELETE FROM invitations WHERE expires<=? OR username=?',(now,username))
        if c.execute('SELECT 1 FROM accounts WHERE username=?',(username,)).fetchone():raise EmailError('Konto existiert.')
        c.execute('INSERT INTO invitations VALUES(?,?,?)',(digest(token),username,now+ttl))
        c.execute('INSERT INTO invite_mail(invite,email) VALUES(?,?)',(digest(token),email))
    return token

def send_confirmation(email,code):
    return send_code(email,code,False)

def send_code(email,code,recovery=False):
    sender=os.getenv('SMTP_FROM','');host=os.getenv('SMTP_HOST','');user=os.getenv('SMTP_USER','');password=os.getenv('SMTP_PASSWORD','');mode=os.getenv('SMTP_TLS_MODE','ssl')
    if not (valid_email(sender) and valid_email(email) and host and user and password and mode in ('ssl','starttls')):raise EmailError('E-Mail-Versand noch nicht konfiguriert.')
    try:port=int(os.getenv('SMTP_PORT','465' if mode=='ssl' else '587'))
    except ValueError:raise EmailError('E-Mail-Versand noch nicht konfiguriert.')
    if not 1<=port<=65535:raise EmailError('E-Mail-Versand noch nicht konfiguriert.')
    msg=EmailMessage();msg['From']=sender;msg['To']=email;msg['Subject']='KKK-App – Passwort zurücksetzen' if recovery else 'KKK-App – E-Mail-Adresse bestätigen';msg.set_content(('Passwort-Wiederherstellung für KKK-App. Code (15 Minuten gültig):\n'+code+'\nNur auf der KKK-App-Wiederherstellungsseite eingeben. Wenn nicht angefordert, ignorieren.') if recovery else 'Du hast die Aktivierung eines privaten KKK-App-Kontos angefordert.\n\nBestätigungscode (15 Minuten gültig):\n'+code+'\n\nNur auf der KKK-App-Registrierungsseite eingeben. Wenn du das nicht angefordert hast, ignoriere die Nachricht.\n')
    try:
        ctx=ssl.create_default_context()
        if mode=='ssl':
            with smtplib.SMTP_SSL(host,port,timeout=10,context=ctx) as server:server.login(user,password);server.send_message(msg)
        else:
            with smtplib.SMTP(host,port,timeout=10) as server:server.ehlo();server.starttls(context=ctx);server.ehlo();server.login(user,password);server.send_message(msg)
    except (OSError,smtplib.SMTPException,ValueError):raise EmailError('Bestätigung konnte nicht versendet werden. Kein automatischer Neuversuch.')

def start(token):
    if not enabled() or not 30<=len(token)<=128:raise EmailError('E-Mail-Bestätigung nicht verfügbar.')
    now=int(time.time());key=digest(token);code=secrets.token_urlsafe(32)
    with db() as c:
        c.execute('BEGIN IMMEDIATE');r=c.execute('SELECT m.email,m.sent_at,m.send_count FROM invite_mail m JOIN invitations i ON i.digest=m.invite WHERE i.digest=? AND i.expires>?',(key,now)).fetchone()
        if not r:raise EmailError('Einladung ungültig oder abgelaufen.')
        if (r['sent_at'] is not None and r['sent_at']+COOLDOWN>now) or r['send_count']>=3:raise EmailError('Versandlimit erreicht. Bitte Betreiber kontaktieren oder später erneut versuchen.')
        # Reserve cooldown before external call. No automatic retry on timeout.
        c.execute('UPDATE invite_mail SET code_digest=?,expires=?,sent_at=?,send_count=send_count+1 WHERE invite=?',(digest(code),now+TTL,now,key));email=r['email']
    send_confirmation(email,code)
    return {'sent':True,'note':'Bestätigungscode an die für diese Einladung hinterlegte Adresse gesendet.'}

def activate(token,code,password):
    if not enabled() or not 30<=len(token)<=128 or not 30<=len(code)<=128 or not 16<=len(password)<=256:raise EmailError('Ungültige Aktivierungsdaten.')
    now=int(time.time());key=digest(token)
    with db() as c:
        c.execute('BEGIN IMMEDIATE');r=c.execute('SELECT i.username,m.email,m.code_digest FROM invitations i JOIN invite_mail m ON m.invite=i.digest WHERE i.digest=? AND i.expires>? AND m.expires>?',(key,now,now)).fetchone()
        if not r or not r['code_digest'] or not secrets.compare_digest(r['code_digest'],digest(code)) or c.execute('SELECT 1 FROM accounts WHERE username=?',(r['username'],)).fetchone():raise EmailError('Einladung oder Bestätigungscode ungültig oder abgelaufen.')
        u=secrets.token_hex(16);c.execute('INSERT INTO accounts VALUES(?,?,?,0)',(u,r['username'],password_hash(password)));c.execute('INSERT INTO verified_emails VALUES(?,?,?)',(u,r['email'],now));c.execute('DELETE FROM invitations WHERE digest=?',(key,))
        return {'username':r['username'],'activated':True,'email_verified':True}

if __name__=='__main__':
    p=argparse.ArgumentParser(description='Private Einladung mit E-Mail-Bestätigung ausstellen. Code vertraulich übermitteln.');p.add_argument('username');p.add_argument('email');a=p.parse_args();print(issue(a.username,a.email))
