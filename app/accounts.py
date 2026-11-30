"""Private accounts provisioned by operator, not public signup."""
import argparse,getpass
from .storage import create_account
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('username');a=p.parse_args(); pw=getpass.getpass('Passwort (mind. 16 Zeichen): ')
    if pw!=getpass.getpass('Wiederholen: '):raise SystemExit('Passwörter stimmen nicht überein')
    create_account(a.username,pw);print('Privates Konto erstellt.')
