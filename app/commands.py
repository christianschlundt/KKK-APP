"""Deterministic German outfit commands. Preview only until explicit confirmation."""
import re,hashlib,json,unicodedata
from . import travel

def norm(s):return ' '.join(unicodedata.normalize('NFKC',s).casefold().split())
def revision(t):return hashlib.sha256(json.dumps(t,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def preview(t,text):
    m=re.fullmatch(r'outfit\s+(\d{1,2})\s*[:\-]\s*(.+?)[.!]?',text.strip(),re.IGNORECASE)
    if not m:raise travel.TravelError('Format: Outfit 3: Weißes Hemd, Chino, Penny Loafer. Alle Teile eindeutig benennen.')
    number=int(m[1]);names=[norm(x) for x in m[2].split(',')]
    if not 2<=len(names)<=4 or any(not x for x in names):raise travel.TravelError('Zwei bis vier Teile durch Komma trennen.')
    ids=[]
    for name in names:
        hits=[i['id'] for i in t['items_snapshot'] if norm(i['name'])==name]
        if len(hits)!=1:raise travel.TravelError('Teil nicht eindeutig gefunden: '+name)
        ids.append(hits[0])
    copy=json.loads(json.dumps(t));packing=travel.apply_outfit(copy,number,ids)
    return {'number':number,'ids':ids,'names':[i['name'] for ident in ids for i in t['items_snapshot'] if i['id']==ident],'revision':revision(t),'packing_preview':packing,'billable_calls':0}
