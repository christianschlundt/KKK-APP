"""Portable, network-free checklist; explicit import with optimistic concurrency."""
from html import escape
from .commands import revision

SCRIPT="""'use strict';document.getElementById('save').addEventListener('click',()=>{const data={version:1,trip:document.body.dataset.trip,revision:document.body.dataset.revision,ids:[...document.querySelectorAll('input[type=checkbox]:checked')].map(e=>e.value)};const u=URL.createObjectURL(new Blob([JSON.stringify(data)],{type:'application/json'}));const a=document.createElement('a');a.href=u;a.download='KKK-Packstatus.json';a.click();setTimeout(()=>URL.revokeObjectURL(u),2000)});"""
def plan_revision(trip):
    # Online checkbox edits are independent. The offline export still tracks the full trip.
    return revision({key: value for key, value in trip.items() if key not in ('actual', 'actual_bags')})

def page(t):
    p=t['packing'];items={i['id']:i for i in t['items_snapshot']}
    out=['<!doctype html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; script-src \'unsafe-inline\'; style-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'"><title>KKK Offline-Packliste</title><style>body{font:18px system-ui;max-width:760px;margin:2rem auto;padding:1rem}label{display:block;padding:.5rem}button{padding:1rem}h2{font-size:1.2rem}</style></head>',f'<body data-trip="{escape(t["id"],quote=True)}" data-revision="{revision(t)}"><h1>{escape(t["destination"])}</h1>',f'<p>{escape(t["start"])} – {escape(t["end"])}</p><p>Private Offline-Datei: selbst schützen. Packstatus vor dem Schließen als JSON speichern. Kein Internetzugriff. Später in der App importieren und bestätigen.</p>']
    bag_labels = {'hand': 'Handgepäck', 'checked': 'Aufgabegepäck', 'personal': 'Persönlicher Gegenstand'}
    counts = {}
    titles = {}
    for bag in t['bags']:
        kind = bag['kind']
        counts[kind] = counts.get(kind, 0) + 1
        titles[bag['id']] = f'{bag_labels.get(kind, bag["id"])} {counts[kind]}'
    for b in t['bags']:
        weight = b['limit'] - p['remaining'][b['id']]
        return_limit = b.get('return_limit') or b['limit']
        out.append(f'<h2>{escape(titles[b["id"]])}</h2>')
        out.append(f'<p>Hinflug {weight} / {b["limit"]} g · Rückflug bei gleicher Belegung '
                   f'{weight} / {return_limit} g · Leergewicht {b["tare"]} g</p>')
        if b.get('dimensions_cm'):
            size = ' × '.join(f'{value:g}' for value in b['dimensions_cm'])
            out.append(f'<p>Innenmaß {size} cm</p>')
        if weight > return_limit:
            out.append(f'<p>Rückflug: {weight - return_limit} g über dem Limit.</p>')
        for ident,bag in p['assigned'].items():
            if bag!=b['id']:continue
            i=items[ident];checked=' checked' if ident in t['actual'] else '';label=i['name']+' · '+str(i['grams'])+' g'+(' (Schätzung)' if i['source']=='estimate' else '')
            actual_bag = t.get('actual_bags', {}).get(ident)
            if checked and actual_bag in titles:
                label += ' · Tatsächlich: ' + titles[actual_bag]
            out.append(f'<label><input type="checkbox" value="{escape(ident,quote=True)}"{checked}> {escape(label)}</label>')
    for label, ids in (
        ('Einzelmaß offen', p.get('dimensions_unchecked', [])),
        ('Für bekannte Taschenmaße zu groß', p.get('dimensions_too_large', [])),
    ):
        if ids:
            names = ', '.join(items[item]['name'] for item in ids if item in items)
            out.append(f'<p>{label}: {escape(names)}</p>')
    if 'dimensions_unchecked' in p:
        out.append('<p>Die Einzelmaßprüfung bewertet jede Tasche und jedes Teil separat. Die gemeinsame Anordnung bleibt offen.</p>')
    for label,ids in [('Getragen',p.get('worn',[])),('Nicht untergebracht',p['unplaced'])]:out.append('<p>'+label+': '+escape(', '.join(items[i]['name'] for i in ids if i in items))+'</p>')
    out.append('<button id="save" type="button">Packstatus als JSON speichern</button><script>'+SCRIPT+'</script></body></html>');return ''.join(out)

def check(t,body):
    if not t['approved']:raise ValueError('Packliste nicht freigegeben.')
    if body.revision!=revision(t):raise ValueError('Online-Stand inzwischen geändert. Keine Überschreibung; neue Offline-Liste herunterladen.')
    if len(set(body.ids))!=len(body.ids) or not set(body.ids)<=set(t['packing']['assigned']):raise ValueError('Ungültige Teile im Packstatus.')
    return {'added':sorted(set(body.ids)-set(t['actual'])),'removed':sorted(set(t['actual'])-set(body.ids)),'total':len(body.ids)}
