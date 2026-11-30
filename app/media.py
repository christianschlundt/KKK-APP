"""Typed contract only. No paid calls, no upload or output until reviewed provider adapter exists."""
from .ai import BudgetError
TASKS={'vision':'Kleidungserkennung, mehrere Teile, strukturierte JSON-Ausgabe','transcribe':'Sprachaufnahme zu Text','avatar':'Ein Outfit, bestätigte Personenreferenz','gallery':'KI-Reiseszene mit freigegebenen Referenzen'}
def prepare(req):
    if not req.confirmed:raise BudgetError('Explizite Kostenfreigabe erforderlich.')
    if req.task in ('avatar','gallery') and not req.consent:raise BudgetError('Personenreferenzen benötigen dokumentierte Freigabe.')
    if req.task!='gallery' and req.count!=1:raise BudgetError('Ein Ergebnis pro Aufruf.')
    return {'status':'not_connected','task':req.task,'description':TASKS[req.task],'requested_count':req.count,'billable_calls':0,'note':'Adaptervertrag vorbereitet; Upload, Einwilligungsnachweis, Preiskalkulation, Kennzeichnung und Live-Test fehlen. Keine Daten übertragen.'}

def gallery_plan(trip,count):
    """Free storyboard, not generated imagery. No external references or personal data sent."""
    outfits=[(idx,o) for idx,o in enumerate(trip['outfits'],1) if not o['gap']]
    if not outfits:raise BudgetError('Keine vollständigen freigegebenen Outfits.')
    shots=['Ganzkörper · eigenständige Komposition','Halbtotal · neutraler Hintergrund','Umgebung · eigenständige Perspektive','Porträt · natürliche Beleuchtung']
    scenes=[]
    for i in range(count):
        idx,o=outfits[i%len(outfits)];scenes.append({'scene':i+1,'destination':trip['destination'],'occasion':o['occasion'],'outfit_number':idx,'item_ids':o['ids'],'composition':shots[(i//len(outfits))%len(shots)],'label':'Geplante KI-generierte Reiseszene – noch kein Bild'})
    return {'status':'storyboard_only','billable_calls':0,'scenes':scenes,'next_step':'Rechte und Referenzen prüfen; erstes Bild nach bestätigter Kostenreservierung generieren, danach weitere Bilder ausdrücklich freigeben.'}
