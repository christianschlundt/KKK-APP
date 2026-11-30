"""Run in Abacus configured environment before private beta; no external calls or secret output."""
import os,sys,sqlite3
from pathlib import Path
from urllib.parse import urlsplit

def checks(env):
    issues=[]
    if len(env.get('DEMO_PASSWORD',''))<16:issues.append('DEMO_PASSWORD: mindestens 16 Zeichen erforderlich')
    try:
        u=urlsplit(env.get('PUBLIC_ORIGIN',''));valid=u.scheme=='https' and bool(u.hostname) and not (u.username or u.password or u.query or u.fragment) and u.path in ('','/')
    except ValueError:valid=False
    if not valid:issues.append('PUBLIC_ORIGIN: tatsächliche HTTPS-Origin erforderlich')
    for flag in (
        'AI_ENABLED', 'AI_CATALOG_ENABLED', 'MEDIA_AI_ENABLED', 'IMAGE_AI_ENABLED',
        'CLOTHING_REFS_ENABLED', 'WEATHER_ENABLED', 'INVITES_ENABLED',
        'SESSIONS_ENABLED', 'SESSION_ONLY', 'RECOVERY_ENABLED',
        'RECOVERY_EMAIL_ENABLED', 'EMAIL_VERIFY_ENABLED', 'COMPANION_CONSENT_ENABLED',
    ):
        if env.get(flag, '0') != '0':
            issues.append(f'{flag}: für die erste geschützte Pitch-Installation auf 0 setzen')
    for mode in ('TEXT', 'IMAGE', 'AUDIO'):
        for period in ('DAY', 'MONTH'):
            key = f'AI_{mode}_{period}_LIMIT'
            if env.get(key, '0') != '0':
                issues.append(f'{key}: für die erste geschützte Pitch-Installation auf 0 setzen')
    if env.get('APP_RATE_LIMIT_ENABLED','1')!='1':issues.append('Anmeldelimits aktivieren')
    if not env.get('DATA_DIR'):issues.append('DATA_DIR auf persistenten Speicher setzen')
    return issues

def main():
    issues=checks(os.environ)
    if not issues:
        p=Path(os.environ['DATA_DIR']);db=p/'kkk.sqlite3'
        try:
            if not p.is_dir() or not os.access(p,os.W_OK):raise OSError()
            if db.exists():
                with sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True) as c:
                    if c.execute('PRAGMA quick_check').fetchone()[0]!='ok':raise OSError()
        except (OSError,sqlite3.Error):issues.append('Datenpfad nicht beschreibbar oder Datenbankprüfung fehlgeschlagen')
    for i in issues:print('FEHLER:',i)
    if not issues:print('Konfigurationsprüfung bestanden. Persistenz, HTTPS, Backup/Restore, Edge-Schutz und Live-Browser separat testen.')
    return int(bool(issues))
if __name__=='__main__':sys.exit(main())
