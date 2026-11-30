"""Bounded per-peer process rate limits; edge protection still required.
No raw IPs, no forwarded-header parsing, no persistent identifier. One worker.
"""
import hashlib,hmac,os,secrets,threading,time
from collections import OrderedDict
_lock=threading.Lock();_buckets=OrderedDict();_secret=secrets.token_bytes(32)
WINDOW=300;MAX_BUCKETS=4096

def enabled():return os.getenv('APP_RATE_LIMIT_ENABLED','1')=='1'
def limit(name,default):
    try:return max(1,min(100000,int(os.getenv(name,str(default)))))
    except ValueError:return default

def key(peer,category):
    # Data directory isolates deployments and test databases.
    return hmac.new(_secret,(os.getenv('DATA_DIR','data')+'|'+category+'|'+peer).encode(),hashlib.sha256).hexdigest()

def allow(peer,category,cap,increment=True):
    if not enabled():return True
    now=time.monotonic();k=key(peer,category)
    with _lock:
        # Delete only expired buckets. Fail closed if capacity is reached.
        for old,(expiry,count) in list(_buckets.items()):
            if expiry<=now:_buckets.pop(old,None)
        row=_buckets.get(k)
        if row is None:
            if not increment:return True
            if len(_buckets)>=MAX_BUCKETS:return False
            _buckets[k]=(now+WINDOW,1);return True
        expiry,count=row
        if count>=cap:return False
        if increment:_buckets[k]=(expiry,count+1)
        return True

def public_attempt(peer):
    return allow(peer,'public-auth',limit('PUBLIC_AUTH_LIMIT',12)) and allow('global','public-auth',limit('GLOBAL_AUTH_LIMIT',120))
def basic_allowed(peer):
    return allow(peer,'basic-attempts',limit('BASIC_ATTEMPT_LIMIT',600)) and allow(peer,'basic-failures',limit('BASIC_FAILURE_LIMIT',10),increment=False)
def basic_failed(peer):return allow(peer,'basic-failures',limit('BASIC_FAILURE_LIMIT',10))
