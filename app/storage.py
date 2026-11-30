"""SQLite relational storage, owner-scoped. JSON only per entity attributes/snapshots."""
import sqlite3,os,json,contextvars,secrets,hashlib
from pathlib import Path
from contextlib import contextmanager
owner=contextvars.ContextVar('owner',default='demo')
def path():
    p=Path(os.environ.get('DATA_DIR','data')); p.mkdir(parents=True,exist_ok=True); return p/'kkk.sqlite3'
DDL='''
CREATE TABLE IF NOT EXISTS accounts (id TEXT PRIMARY KEY, username TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL, generation INTEGER NOT NULL DEFAULT 0);
INSERT OR IGNORE INTO accounts(id,username,password_hash) VALUES('demo','demo','');
CREATE TABLE IF NOT EXISTS inventory (owner TEXT REFERENCES accounts(id) ON DELETE CASCADE,id TEXT,body TEXT NOT NULL,PRIMARY KEY(owner,id));
CREATE TABLE IF NOT EXISTS trips (owner TEXT REFERENCES accounts(id) ON DELETE CASCADE,id TEXT,body TEXT NOT NULL,PRIMARY KEY(owner,id));
CREATE TABLE IF NOT EXISTS trip_items (owner TEXT,trip TEXT,id TEXT,body TEXT NOT NULL,PRIMARY KEY(owner,trip,id),FOREIGN KEY(owner,trip) REFERENCES trips(owner,id) ON DELETE CASCADE);
CREATE TABLE IF NOT EXISTS bags (owner TEXT,trip TEXT,id TEXT,body TEXT NOT NULL,PRIMARY KEY(owner,trip,id),FOREIGN KEY(owner,trip) REFERENCES trips(owner,id) ON DELETE CASCADE);
CREATE TABLE IF NOT EXISTS occasions (owner TEXT,trip TEXT,idx INTEGER,body TEXT NOT NULL,PRIMARY KEY(owner,trip,idx),FOREIGN KEY(owner,trip) REFERENCES trips(owner,id) ON DELETE CASCADE);
CREATE TABLE IF NOT EXISTS outfits (owner TEXT,trip TEXT,idx INTEGER,body TEXT NOT NULL,PRIMARY KEY(owner,trip,idx),FOREIGN KEY(owner,trip) REFERENCES trips(owner,id) ON DELETE CASCADE);
CREATE TABLE IF NOT EXISTS outfit_items (owner TEXT,trip TEXT,idx INTEGER,pos INTEGER,item TEXT,PRIMARY KEY(owner,trip,idx,pos),FOREIGN KEY(owner,trip,idx) REFERENCES outfits(owner,trip,idx) ON DELETE CASCADE,FOREIGN KEY(owner,trip,item) REFERENCES trip_items(owner,trip,id));
CREATE TABLE IF NOT EXISTS trip_flags (owner TEXT,trip TEXT,kind TEXT,item TEXT,PRIMARY KEY(owner,trip,kind,item),FOREIGN KEY(owner,trip,item) REFERENCES trip_items(owner,trip,id) ON DELETE CASCADE);
CREATE TABLE IF NOT EXISTS assignments (owner TEXT,trip TEXT,item TEXT,bag TEXT,PRIMARY KEY(owner,trip,item),FOREIGN KEY(owner,trip,item) REFERENCES trip_items(owner,trip,id) ON DELETE CASCADE,FOREIGN KEY(owner,trip,bag) REFERENCES bags(owner,trip,id));
CREATE TABLE IF NOT EXISTS actual_assignments (
    owner TEXT, trip TEXT, item TEXT, bag TEXT NOT NULL, PRIMARY KEY(owner,trip,item),
    FOREIGN KEY(owner,trip,item) REFERENCES assignments(owner,trip,item) ON DELETE CASCADE,
    FOREIGN KEY(owner,trip,bag) REFERENCES bags(owner,trip,id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS ai_ledger (id TEXT PRIMARY KEY, month TEXT NOT NULL, day TEXT NOT NULL, task TEXT NOT NULL, units INTEGER NOT NULL, status TEXT NOT NULL, cache_key TEXT, owner TEXT, generation INTEGER, model TEXT, input_tokens INTEGER, output_tokens INTEGER, quota_owner TEXT);
CREATE INDEX IF NOT EXISTS ledger_period ON ai_ledger(month,day);
CREATE TABLE IF NOT EXISTS used_text_quotes (digest TEXT PRIMARY KEY, expires INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS ai_cache (key TEXT PRIMARY KEY, body TEXT NOT NULL, owner TEXT, generation INTEGER);
CREATE TABLE IF NOT EXISTS invitations (digest TEXT PRIMARY KEY,username TEXT UNIQUE NOT NULL,expires INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS invite_mail (invite TEXT PRIMARY KEY REFERENCES invitations(digest) ON DELETE CASCADE,email TEXT NOT NULL,code_digest TEXT,expires INTEGER,sent_at INTEGER,send_count INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS verified_emails (owner TEXT PRIMARY KEY REFERENCES accounts(id) ON DELETE CASCADE,email TEXT NOT NULL,verified_at INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS photos (owner TEXT REFERENCES accounts(id) ON DELETE CASCADE,id TEXT,item TEXT NOT NULL,digest TEXT NOT NULL,data BLOB NOT NULL,PRIMARY KEY(owner,id),UNIQUE(owner,item,digest));
CREATE TABLE IF NOT EXISTS recovery (digest TEXT PRIMARY KEY, owner TEXT REFERENCES accounts(id) ON DELETE CASCADE, expires INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS sessions (digest TEXT PRIMARY KEY, owner TEXT REFERENCES accounts(id) ON DELETE CASCADE, expires INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS recovery_mail (owner TEXT PRIMARY KEY REFERENCES accounts(id) ON DELETE CASCADE, sent_at INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS companion_consent (owner TEXT REFERENCES accounts(id) ON DELETE CASCADE,id TEXT PRIMARY KEY,alias TEXT NOT NULL,digest TEXT UNIQUE NOT NULL,expires INTEGER NOT NULL,status TEXT NOT NULL,share INTEGER NOT NULL DEFAULT 0, decided_at INTEGER);
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY,value TEXT NOT NULL);
'''
def encode(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'))
def empty():return {'items':[],'trips':[]}
@contextmanager
def db():
    c=sqlite3.connect(path(),timeout=15); c.row_factory=sqlite3.Row
    try:
        c.execute('PRAGMA foreign_keys=ON'); c.execute('PRAGMA secure_delete=ON'); c.execute('PRAGMA busy_timeout=15000'); c.executescript(DDL)
        c.execute('BEGIN IMMEDIATE')
        for table,cols in [('ai_ledger',{'owner':'TEXT','generation':'INTEGER','model':'TEXT','input_tokens':'INTEGER','output_tokens':'INTEGER','quota_owner':'TEXT'}),('ai_cache',{'owner':'TEXT','generation':'INTEGER'})]:
            existing={r[1] for r in c.execute(f'PRAGMA table_info({table})')}
            for k,v in cols.items():
                if k not in existing:c.execute(f'ALTER TABLE {table} ADD COLUMN {k} {v}')
        if c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='state'").fetchone():
            old=c.execute('SELECT body FROM state WHERE id=1').fetchone()
            if old:write(c,json.loads(old[0]),'demo')
            c.execute('DROP TABLE state'); c.execute('DELETE FROM ai_cache WHERE owner IS NULL'); c.execute('UPDATE ai_ledger SET cache_key=NULL WHERE owner IS NULL')
        c.execute('UPDATE ai_ledger SET quota_owner=owner WHERE quota_owner IS NULL AND owner IS NOT NULL'); c.commit(); yield c; c.commit()
    except: c.rollback(); raise
    finally:c.close()
def read(c,u=None):
    u=u or owner.get(); s=empty();s['items']=[json.loads(r[0]) for r in c.execute('SELECT body FROM inventory WHERE owner=? ORDER BY rowid',(u,))]
    for r in c.execute('SELECT id,body FROM trips WHERE owner=? ORDER BY rowid',(u,)):
        t=json.loads(r['body']); ident=r['id']; p=(u,ident)
        for key,table,order in [('items_snapshot','trip_items','rowid'),('bags','bags','rowid'),('occasions','occasions','idx'),('outfits','outfits','idx')]:t[key]=[json.loads(x[0]) for x in c.execute(f'SELECT body FROM {table} WHERE owner=? AND trip=? ORDER BY {order}',p)]
        for idx,o in enumerate(t['outfits']):o['ids']=[x[0] for x in c.execute('SELECT item FROM outfit_items WHERE owner=? AND trip=? AND idx=? ORDER BY pos',(*p,idx))]
        for key in ('required','actual','worn'):t[key]=[x[0] for x in c.execute('SELECT item FROM trip_flags WHERE owner=? AND trip=? AND kind=? ORDER BY rowid',(*p,key))]
        if 'packing' in t:
            t['packing']['assigned'] = dict(c.execute('SELECT item,bag FROM assignments WHERE owner=? AND trip=?', p))
            packed_elsewhere = dict(c.execute('SELECT item,bag FROM actual_assignments WHERE owner=? AND trip=?', p))
            if packed_elsewhere:
                t['actual_bags'] = packed_elsewhere
        s['trips'].append(t)
    return s
def write(c,s,u=None):
    u=u or owner.get(); c.execute('DELETE FROM trips WHERE owner=?',(u,));c.execute('DELETE FROM inventory WHERE owner=?',(u,))
    for i in s['items']:c.execute('INSERT INTO inventory VALUES(?,?,?)',(u,i['id'],encode(i)))
    for t in s['trips']:
        p=(u,t['id']); head={k:v for k,v in t.items() if k not in ('items_snapshot','bags','occasions','outfits','required','actual','worn','actual_bags')}
        if 'packing' in head:head['packing']={k:v for k,v in head['packing'].items() if k!='assigned'}
        c.execute('INSERT INTO trips VALUES(?,?,?)',(*p,encode(head)))
        for key,table in [('items_snapshot','trip_items'),('bags','bags')]:
            for i in t[key]:c.execute(f'INSERT INTO {table} VALUES(?,?,?,?)',(*p,i['id'],encode(i)))
        for key,table in [('occasions','occasions'),('outfits','outfits')]:
            for idx,i in enumerate(t[key]):
                c.execute(f'INSERT INTO {table} VALUES(?,?,?,?)',(*p,idx,encode({k:v for k,v in i.items() if k!='ids'})))
                if key=='outfits':
                    for pos,item in enumerate(i['ids']):c.execute('INSERT INTO outfit_items VALUES(?,?,?,?,?)',(*p,idx,pos,item))
        for key in ('required','actual','worn'):
            for i in dict.fromkeys(t.get(key,[])):c.execute('INSERT INTO trip_flags VALUES(?,?,?,?)',(*p,key,i))
        assigned = t.get('packing', {}).get('assigned', {})
        for i, b in assigned.items():
            c.execute('INSERT INTO assignments VALUES(?,?,?,?)', (*p, i, b))
        for i in set(t.get('actual', [])) & assigned.keys():
            b = t.get('actual_bags', {}).get(i)
            if b is not None and b != assigned[i]:
                set_actual_bag(c, u, t['id'], i, b)

def set_actual_bag(c, user, trip, item, bag):
    if bag is None:
        c.execute('DELETE FROM actual_assignments WHERE owner=? AND trip=? AND item=?', (user, trip, item))
    else:
        c.execute('INSERT INTO actual_assignments VALUES (?,?,?,?) '
                  'ON CONFLICT(owner,trip,item) DO UPDATE SET bag=excluded.bag', (user, trip, item, bag))

def generation(c,u=None):
    r=c.execute('SELECT generation FROM accounts WHERE id=?',(u or owner.get(),)).fetchone()
    if not r:raise ValueError('Account fehlt')
    return r[0]
def reset(c,u=None):
    u=u or owner.get();c.execute('DELETE FROM companion_consent WHERE owner=?',(u,));c.execute('DELETE FROM photos WHERE owner=?',(u,));c.execute('UPDATE accounts SET generation=generation+1 WHERE id=?',(u,));write(c,empty(),u);c.execute('DELETE FROM ai_cache WHERE owner=?',(u,));c.execute("UPDATE ai_ledger SET owner=NULL,cache_key=NULL,generation=NULL WHERE owner=?",(u,))
def password_hash(password,salt=None):
    salt=salt or secrets.token_hex(16);return salt+':'+hashlib.scrypt(password.encode(),salt=bytes.fromhex(salt),n=16384,r=8,p=1).hex()
def authenticate(username,password):
    if len(username)>80 or len(password)>256:return None
    if username=='demo':
        configured=os.getenv('DEMO_PASSWORD','');return 'demo' if len(configured)>=16 and secrets.compare_digest(configured.encode(),password.encode()) else None
    with db() as c:r=c.execute('SELECT id,password_hash FROM accounts WHERE username=?',(username,)).fetchone()
    candidate=password_hash(password,r['password_hash'].split(':')[0] if r else '0'*32)
    return r['id'] if r and secrets.compare_digest(candidate,r['password_hash']) else None
def create_account(username,password):
    if not username or username=='demo' or len(username)>80 or not 16<=len(password)<=256:raise ValueError('Name/Passwort ungültig')
    ident=secrets.token_hex(16)
    with db() as c:c.execute('INSERT INTO accounts VALUES(?,?,?,0)',(ident,username,password_hash(password)))
    return ident
