'use strict';
const $=s=>document.querySelector(s), el=(tag,text,cls)=>{let x=document.createElement(tag);if(text!==undefined)x.textContent=text;if(cls)x.className=cls;return x};let state={items:[],trips:[]};
const cats={top:'Oberteil',bottom:'Unterteil',shoes:'Schuhe',dress:'Kleid',outer:'Jacke',other:'Utensil'};
async function api(path,body){let r=await fetch('/api/'+path,body===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});let j=await r.json();if(!r.ok)throw Error(typeof j.detail==='string'?j.detail:JSON.stringify(j.detail));return j}
function run(fn){return async e=>{if(e)e.preventDefault();let b=e?.currentTarget;if(b?.tagName==='BUTTON')b.disabled=true;try{$('#status').textContent='';await fn(e)}catch(err){$('#status').textContent=err.message}finally{if(b?.tagName==='BUTTON')b.disabled=false}}}
function button(text,fn){let b=el('button',text);b.type='button';b.onclick=run(fn);return b}
function offline(t){let a=el('a');a.href='/api/trips/'+encodeURIComponent(t.id)+'/offline';a.download='KKK-Packliste.html';document.body.append(a);a.click();a.remove()}
function show(out,obj){out.textContent=JSON.stringify(obj,null,2)}
function packControls(trip, item, label, labels, plannedBag) {
  const row = el('div', undefined, 'pack-row');
  const checkbox = el('input');
  checkbox.type = 'checkbox';
  checkbox.checked = trip.actual.includes(item);
  const checkLabel = el('label', undefined, 'check');
  checkLabel.append(checkbox, document.createTextNode(label));

  const select = el('select');
  select.setAttribute('aria-label', `Tatsächliche Tasche für ${label}`);
  for (const [id, name] of labels) {
    const option = el('option', name);
    option.value = id;
    select.append(option);
  }
  let actualBag = trip.actual_bags?.[item] ?? plannedBag;
  select.value = actualBag;
  select.disabled = !checkbox.checked;
  const path = `trips/${trip.id}/actual/${encodeURIComponent(item)}`;

  checkbox.onchange = run(async () => {
    const checked = checkbox.checked;
    checkbox.disabled = select.disabled = true;
    try {
      const result = await api(path, {checked, plan_revision: state.pack_plan_revisions[trip.id]});
      select.value = actualBag = result.bag ?? plannedBag;
    } catch (error) {
      checkbox.checked = !checked;
      throw error;
    } finally {
      checkbox.disabled = false;
      select.disabled = !checkbox.checked;
    }
  });

  select.onchange = run(async () => {
    checkbox.disabled = select.disabled = true;
    try {
      const result = await api(path + '/bag', {
        plan_revision: state.pack_plan_revisions[trip.id],
        from_bag: actualBag,
        to_bag: select.value,
      });
      actualBag = result.bag;
    } finally {
      select.value = actualBag;
      checkbox.disabled = select.disabled = false;
    }
  });
  const bagLabel = el('label', 'Tatsächliche Tasche');
  bagLabel.append(select);
  row.append(checkLabel, bagLabel);
  return row;
}

const bagKinds = {
  hand: 'Handgepäck',
  checked: 'Aufgabegepäck',
  personal: 'Persönlicher Gegenstand',
};

function bagLabels(bags) {
  const quantities = new Map();
  return new Map(bags.map(bag => {
    const count = (quantities.get(bag.kind) || 0) + 1;
    quantities.set(bag.kind, count);
    return [bag.id, `${bagKinds[bag.kind]} ${count}`];
  }));
}

function appendBag(kind, limit, tare) {
  const rows = $('#bag-rows');
  const row = $('#bag-template').content.firstElementChild.cloneNode(true);
  row.querySelector('[name=bag-kind]').value = kind;
  row.querySelector('[name=bag-outbound]').value = limit;
  row.querySelector('[name=bag-tare]').value = tare;
  row.querySelector('button').onclick = () => {
    row.remove();
    updateBagRows();
  };
  rows.append(row);
  updateBagRows();
}

function updateBagRows() {
  const rows = [...$('#bag-rows').children];
  rows.forEach((row, index) => {
    row.querySelector('legend').textContent = `Tasche ${index + 1}`;
    row.querySelector('button').disabled = rows.length === 1;
  });
  $('#add-bag').disabled = rows.length >= 8;
}

function readDimensions(value) {
  if (!value.trim()) return null;
  const parts = value.split(/[x×]/i).map(part => part.trim().replace(',', '.'));
  if (parts.length !== 3 || parts.some(part =>
    !/^\d{1,3}(\.\d{1,2})?$/.test(part) || Number(part) <= 0 || Number(part) > 300
  )) {
    throw Error('Bitte drei Maße in cm eingeben, zum Beispiel 30 × 22 × 4.');
  }
  return parts.map(Number);
}

function readBags() {
  return [...$('#bag-rows').children].map((row, index) => {
    const value = name => row.elements.namedItem(`bag-${name}`).value;
    const kind = value('kind');
    const limit = Number(value('outbound'));
    const tare = Number(value('tare'));
    const returnLimit = value('return') ? Number(value('return')) : null;
    if (limit < tare || (returnLimit !== null && returnLimit < tare)) {
      throw Error(`Tasche ${index + 1}: Die Gewichtsgrenze muss mindestens dem Leergewicht entsprechen.`);
    }
    return {
      id: `${kind}-${index + 1}`,
      kind,
      limit,
      tare,
      return_limit: returnLimit,
      volume_ml: value('volume') ? Number(value('volume')) : null,
      dimensions_cm: readDimensions(value('dimensions')),
    };
  });
}

appendBag('hand', 8000, 1000);
appendBag('checked', 23000, 3000);
$('#add-bag').onclick = () => appendBag('hand', '', 0);

function outfitDay(trip, outfit) {
  const day = outfit.day ?? 0;
  const names = trip.stations?.filter(stop => stop.first_day <= day && stop.last_day >= day)
    .map(stop => stop.name);
  return [`Tag ${day}`, ...(names?.length ? names : [])].join(' · ');
}

function appendBagLimits(card, bag, label, remaining) {
  const weight = bag.limit - remaining;
  const returnLimit = bag.return_limit ?? bag.limit;
  card.append(el('h4', label), el('p',
    `Hinflug ${weight} / ${bag.limit} g · Rückflug bei gleicher Belegung ${weight} / ${returnLimit} g · Leergewicht ${bag.tare} g`));
  if (bag.dimensions_cm) {
    card.append(el('p', `Innenmaß ${bag.dimensions_cm.join(' × ')} cm`));
  }
  if (weight > returnLimit) {
    card.append(el('p', `Rückflug: ${weight - returnLimit} g über dem Limit.`, 'notice'));
  }
}

function appendDimensionStatus(card, plan, itemName) {
  if (plan.dimensions_unchecked) {
    const unmeasured = plan.dimensions_unchecked;
    if (unmeasured.length) card.append(el('p', 'Einzelmaß offen: ' + unmeasured.map(itemName).join(', ')));
    if (plan.dimensions_too_large.length) {
      card.append(el('p', 'Für bekannte Taschenmaße zu groß: ' + plan.dimensions_too_large.map(itemName).join(', '), 'notice'));
    }
    const checked = Object.keys(plan.assigned).length - unmeasured.length;
    if (checked) card.append(el('p', `Einzelmaße geprüft für ${checked} zugeordnete Teile. Die gemeinsame Anordnung bleibt offen.`));
  } else {
    card.append(el('p', 'Bei dieser gespeicherten Packliste wurden Einzelmaße noch nicht geprüft.'));
  }
}

function returnPlan(trip, labels, itemName) {
  const panel = el('div');
  panel.setAttribute('aria-live', 'polite');
  const preview = button('Rückflug neu berechnen', async () => {
    const result = await api(`trips/${trip.id}/return-preview`);
    const plan = result.packing;
    const entries = Object.entries(plan.assigned);
    const list = el('ul');
    for (const bag of trip.bags) {
      const limit = bag.return_limit ?? bag.limit;
      const weight = limit - plan.remaining[bag.id];
      const contents = entries.filter(([, bagId]) => bagId === bag.id).map(([id]) => itemName(id));
      list.append(el('li', `${labels.get(bag.id)} · ${weight} / ${limit} g · ${contents.join(', ') || 'leer'}`));
    }
    panel.replaceChildren(el('h4', 'Rückflug-Vorschau'), el('p', result.basis), list);
    if (result.moved.length) {
      const moves = result.moved.map(change =>
        `${itemName(change.item)} · ${labels.get(change.from_bag)} → ${labels.get(change.to_bag)}`);
      panel.append(el('p', 'Umpacken: ' + moves.join(', ')));
    }
    if (plan.unplaced.length) {
      panel.append(el('p', 'Für den Rückflug nicht untergebracht: ' + plan.unplaced.map(itemName).join(', '), 'notice'));
    }
    if (result.outbound_unplaced.length) {
      panel.append(el('p', 'Bereits beim Hinflug ohne Tasche: ' + result.outbound_unplaced.map(itemName).join(', ')));
    }
    appendDimensionStatus(panel, plan, itemName);
    if (plan.solver_status !== 'optimal') panel.append(el('p', 'Berechnung unvollständig. Verteilung prüfen.', 'notice'));
  });
  return [preview, panel];
}

function odysseyControls(trip, day, output, itemName) {
  const label = el('label', 'Bestand für Koffer Odyssee');
  const source = el('select');
  for (const [value, text] of [['planned', 'Geplante Belegung'], ['actual', 'Tatsächlich gepackte Teile']]) {
    const option = el('option', text);
    option.value = value;
    source.append(option);
  }
  label.append(source);

  const simulate = duration => async () => {
    const result = await api(`trips/${trip.id}/simulate`, {
      mode: 'odyssey',
      duration,
      from_day: Number(day.value),
      luggage_source: source.value,
    });
    show(output, {
      basis: result.basis,
      verfügbare_Teile: result.available_ids.map(itemName),
      outfits: result.outfits.map(outfit => ({...outfit, ids: outfit.ids.map(itemName)})),
    });
  };
  return [label, button('Koffer Odyssee 48 h', simulate('48h')),
    button('Koffer Odyssee gesamte Reise', simulate('all'))];
}

function tripCard(t){let x=el('article',undefined,'trip-card');const labels=bagLabels(t.bags);let lookup=id=>t.items_snapshot.find(i=>i.id===id)?.name||id; x.append(el('h3',`${t.destination} · ${t.start} – ${t.end}`),el('p',t.approved?'Freigegeben · Packliste':'Entwurf · bitte prüfen'));if(t.stations?.length)x.append(el('p','Stationen: '+t.stations.map(s=>s.name+' (Tag '+s.first_day+'–'+s.last_day+')').join(' · ')));for(let [n,o] of t.outfits.entries()){let line=el('div',undefined,'actions');line.append(el('span',`${n+1}. ${outfitDay(t,o)} · ${o.occasion}: ${o.gap?'Keine passende Kombination':o.ids.map(lookup).join(' + ')}`),button('Alternativen',async()=>{let options=await api(`trips/${t.id}/alternatives/${n+1}`),panel=el('div');if(!options.length)panel.append(el('p','Keine Alternative unter den aktuellen Bedingungen.'));for(let v of options)panel.append(button(v.ids.map(lookup).join(' + '),async()=>{if(!confirm('Outfit ändern? Erneute Freigabe erforderlich; Packstatus und KI-Entwürfe werden zurückgesetzt.'))return;await api(`trips/${t.id}/outfit/${n+1}`,{ids:v.ids});await refresh()}));line.replaceChildren(panel)}));x.append(line)}let out=el('pre');if(!t.approved)x.append(button('Handgepäck-Vorschau',async()=>show(out,await api(`trips/${t.id}/hand-preview`))),button('Outfits freigeben',async()=>{await api(`trips/${t.id}/approve`,{ids:[]});await refresh()}));else{let p=t.packing;x.append(button('Offline-Packliste speichern',async()=>offline(t)));if(p.worn?.length)x.append(el('p','Am Körper getragen: '+p.worn.map(lookup).join(', ')));x.append(button('Fake it · kostenloser Szenenplan',async()=>{if(!confirm('Nur fiktiven Szenenplan ohne Fotos erstellen? Personenreferenzen werden nicht übertragen.'))return;show(out,await api(`trips/${t.id}/gallery-preview`,{task:'gallery',confirmed:true,count:10}))}));for(let b of t.bags){appendBagLimits(x,b,labels.get(b.id),p.remaining[b.id]);for(let [id,bag] of Object.entries(p.assigned).filter(a=>a[1]===b.id)){const label=lookup(id)+(t.items_snapshot.find(i=>i.id===id)?.source==='estimate'?' (Schätzung)':'');x.append(packControls(t,id,label,labels,bag))}}if(p.unplaced.length)x.append(el('p','Nicht untergebracht: '+p.unplaced.map(lookup).join(', '),'notice'));appendDimensionStatus(x,p,lookup);x.append(...returnPlan(t,labels,lookup));x.append(el('p',(p.volume_checked?'Volumensumme geprüft.':'Volumen nicht vollständig geprüft.')+' Solver: '+(p.solver_status||'Altbestand')+'. Schätzgewichte nachwiegen.')); let sel=el('select');for(let id of [...new Set([...t.outfits.flatMap(o=>o.ids),...t.required])]){let opt=el('option',lookup(id));opt.value=id;sel.append(opt)}let actions=el('div',undefined,'actions'),from=el('input'),available=el('input');from.type='number';from.min=0;from.value=0;from.setAttribute('aria-label','Ausfall ab Reisetag');available.type='number';available.min=0;available.placeholder='Ersatz ab Tag (optional)';available.setAttribute('aria-label','Wiederverfügbar ab Reisetag');actions.append(el('span','Ausfall ab Tag:'),from,available,sel,...odysseyControls(t,from,out,lookup),button('Pack or Pass',async()=>show(out,await api(`trips/${t.id}/simulate`,{mode:'omit',item:sel.value}))),button('Outfit Rescue',async()=>{let v=await api(`trips/${t.id}/simulate`,{mode:'rescue',item:sel.value,from_day:Number(from.value),available_day:available.value?Number(available.value):null});show(out,v.map(o=>({...o,ids:o.ids.map(lookup)})))}));x.append(actions);let bsel=el('select');for(let b of t.bags){let opt=el('option',labels.get(b.id));opt.value=b.id;bsel.append(opt)}let grams=el('input');grams.type='number';grams.min=0;grams.value=5000;grams.setAttribute('aria-label','Souvenirgewicht in Gramm');let row=el('div',undefined,'actions');row.append(bsel,grams,button('Souvenirzwiebel',async()=>{let v=await api(`trips/${t.id}/simulate`,{mode:'souvenir',bag:bsel.value,extra:Number(grams.value)});show(out,{...v,suggestion:v.suggestion?lookup(v.suggestion):null})}));x.append(row)}x.append(button('Als neue Reise kopieren',async()=>{let start=prompt('Neuer Reisebeginn (JJJJ-MM-TT)');if(!start)return;let end=prompt('Neues Reiseende (JJJJ-MM-TT)');if(!end)return;await api(`trips/${t.id}/clone`,{start,end});await refresh()}),button('Wetter je Station übernehmen',async()=>{let stations=t.stations?.length?t.stations:[{name:t.destination}],coordinates=[];for(let [index,s] of stations.entries()){let value=prompt('Breite,Länge für '+s.name+' (z.B. 48.86,2.35)');if(value===null)return;let a=value.split(',').map(x=>x.trim());if(a.length!==2||a.some(x=>!x||!Number.isFinite(Number(x))))throw Error('Zwei Koordinaten erforderlich.');coordinates.push({index,latitude:Number(a[0]),longitude:Number(a[1])})}if(!confirm('Koordinaten an Open-Meteo übermitteln, Outfits neu berechnen und Freigabe zurücksetzen?'))return;await api(`trips/${t.id}/station-weather`,{confirmed:true,coordinates});await refresh()}));if(t.weather_assumption)x.append(el('p',t.weather_assumption));x.append(out,button('Reise löschen',async()=>{if(confirm('Reise endgültig löschen?')){await api(`trips/${t.id}/delete`,{ids:[]});await refresh()}}));return x}
function renderModalityUsage(usage) {
  const labels = {text: 'Text', image: 'Bild', audio: 'Audio'};
  const list = el('ul');
  for (const [mode, values] of Object.entries(usage.modalities)) {
    list.append(el('li', `${labels[mode]} · Monat ${values.reserved_units} / ${values.monthly_limit} · Heute ${values.today_units} / ${values.daily_limit}`));
  }
  const scope = usage.modality_scope === 'account'
    ? 'Eigene Reservierungen · Obergrenzen für die gesamte Instanz'
    : 'Reservierungen und Obergrenzen der Instanz';
  $('#usage').append(el('p', scope), list);
}

async function refresh(){state=await api('state');let list=el('div',undefined,'inventory');for(let i of state.items){let p=el('span',`${i.name} · ${i.grams} g${i.source==='estimate'?' (geschätzt)':''} · Präferenz ${i.preference||0}`, 'pill');p.append(button('+',async()=>{await api(`items/${i.id}/feedback`,{preference:Math.min(5,(i.preference||0)+1)});await refresh()}),button('−',async()=>{await api(`items/${i.id}/feedback`,{preference:Math.max(-5,(i.preference||0)-1)});await refresh()}));p.append(button('Bearbeiten',async()=>{let name=prompt('Bezeichnung',i.name);if(name===null)return;let grams=prompt('Gewicht in Gramm',String(i.grams));if(grams===null)return;const dimensions=prompt('Packmaß L × B × H (cm, leer = unbekannt)',i.dimensions_cm?.join(' × ')||'');if(dimensions===null)return;let {id,...body}=i;await api(`items/${id}/edit`,{...body,name,grams:Number(grams),dimensions_cm:readDimensions(dimensions)});await refresh()}));p.append(button('Entfernen',async()=>{if(confirm('Teil und Fotos löschen? Archivierte Reisen bleiben unverändert.')){await api(`items/${i.id}/delete`,{ids:[]});await refresh()}}));list.append(p)}$('#metrics').replaceChildren(...[[state.items.length,'Kleidungsstücke'],[state.trips.length,'Reisen'],[state.trips.filter(t=>t.approved).length,'Freigegebene Pläne']].map(([n,l])=>{let b=el('div');b.append(el('strong',n),el('span',l));return b}));$('#items').replaceChildren(list);await refreshPhotos();for(let selector of ['#required-items','#worn-items']){let node=$(selector),selected=new Set([...node.selectedOptions].map(x=>x.value));node.replaceChildren(...state.items.map(i=>{let o=el('option',i.name);o.value=i.id;o.selected=selected.has(i.id);return o}))}$('#trips').replaceChildren(...state.trips.map(tripCard));let imageTrip=$('#image-trip');if(imageTrip)imageTrip.replaceChildren(...state.trips.filter(t=>t.approved).map(t=>{let o=el('option',t.destination);o.value=t.id;return o}));commandTrips();let u=await api('usage');$('#usage').textContent=`Monat: ${u.reserved_units??u.own_units} /  ${u.monthly_limit} · Heute: ${u.today_units??'–'} / ${u.daily_limit} · Modellaufrufe: ${u.calls??'–'} · KI ${u.enabled?'aktiviert':'aus'}`;renderModalityUsage(u)}
$('#item').onsubmit=run(async e=>{let f=new FormData(e.target);await api('items',{name:f.get('name'),category:f.get('category'),grams:Number(f.get('grams')),source:f.get('source'),formal:f.has('formal'),color:f.get('color'),pattern:f.get('pattern'),style:f.get('style'),min_temp:Number(f.get('min_temp')),max_temp:Number(f.get('max_temp')),wears:Number(f.get('wears')),volume_ml:f.get('volume_ml')?Number(f.get('volume_ml')):null,dimensions_cm:readDimensions(f.get('dimensions')),rainproof:f.has('rainproof')});e.target.reset();await refresh()});
$('#trip-form').onsubmit=run(async e=>{let f=new FormData(e.target),bags=readBags(),occasions=[{name:f.get('casual'),dress:f.get('casualdress'),day:Number(f.get('casualday')),temperature:f.get('temperature')?Number(f.get('temperature')):null,rain:f.has('rain')}];if(f.get('formal'))occasions.push({name:f.get('formal'),dress:'formal',day:Number(f.get('formalday')),temperature:f.get('temperature')?Number(f.get('temperature')):null,rain:f.has('rain')});let stations=[];for(let line of f.get('stations').split(/\r?\n/).filter(x=>x.trim())){let [first,last,...names]=line.split(';').map(x=>x.trim());if(!first||!last||!names.join(';'))throw Error('Station: erster Tag; letzter Tag; Ort');stations.push({name:names.join(';'),first_day:Number(first),last_day:Number(last)})}for(let line of f.get('extra_activities').split(/\r?\n/).filter(x=>x.trim())){let [day,name,dress]=line.split(';').map(x=>x.trim());if(!day||!name||!['casual','formal'].includes(dress))throw Error('Aktivität: Tag; Anlass; casual/formal');occasions.push({day:Number(day),name,dress,temperature:f.get('temperature')?Number(f.get('temperature')):null,rain:f.has('rain')})}await api('trips',{destination:f.get('destination'),start:f.get('start'),end:f.get('end'),occasions,bags,stations,required:[...$('#required-items').selectedOptions].map(x=>x.value),worn:[...$('#worn-items').selectedOptions].map(x=>x.value),laundry_days:f.get('laundry').trim()?f.get('laundry').split(',').map(x=>Number(x.trim())):[]});await refresh();location.hash='archive'});
$('#demo').onclick=run(async()=>{if(state.items.length&&!confirm('Weitere Beispielteile hinzufügen?'))return;for(let [name,category,grams,formal] of [['Weißes Hemd','top',240,true],['T-Shirt','top',150,false],['Chino','bottom',430,true],['Shorts','bottom',250,false],['Penny Loafer','shoes',600,true],['Regenjacke','outer',500,false]])await api('items',{name,category,grams,source:'estimate',formal});await refresh()});
$('#kombi').onclick=run(async()=>show($('#kombi-result'),(await api('kombi')).map(v=>({Kategorien:v.categories.map(c=>cats[c]),zusätzliche_Kombinationen:v.new_combinations}))));let lastDraft=null;$('#ai-run').onclick=run(async()=>{if(!$('#ai-consent').checked)throw Error('Modellaufruf bestätigen.');let text=$('#ai-text').value,q=await api('text-quote',{text});if(!confirm(`Modell ${q.model} · bis zu ${q.reserved_units} interne Einheiten. Das Angebot ist ${q.valid_for_seconds / 60} Minuten gültig. Reservierung bestätigen?`))return;let result=await api('ai/parse-trip',{text,confirmed:true,model:q.model,units:q.reserved_units,quote_token:q.quote_token});lastDraft=result.draft;show($('#ai-draft'),{...result,rückfragen:(await api('assist/questions',result.draft)).questions});$('#draft-apply').disabled=false;$('#ai-consent').checked=false;await refresh()});$('#refresh').onclick=run(refresh);$('#reset').onclick=run(async()=>{if(confirm('Inventar, Reisen und KI-Cache endgültig löschen?')){await api('reset',{ids:[]});await refresh()}});
for(let [img,name,description] of [['kombi-plus','Kombi Plus','Kategorievergleich aktiv'],['koffer-odyssee','Koffer Odyssee','Handgepäcksimulation aktiv'],['outfit-rescue','Outfit Rescue','Ersatzplanung aktiv'],['souvenirzwiebel','Souvenirzwiebel','Gewichtsrechnung aktiv'],['fake-it','Fake it till you make it','Kostenloser Szenenplan; einzelne Bildvorschau optional']]){let item=el('div',undefined,'feature'),i=el('img');i.src='/static/'+img+'.png';i.alt='';item.append(i,el('strong',name),el('p',description));$('#features').append(item)}$('#weather-form').onsubmit=run(async e=>{let f=new FormData(e.target),t=new FormData($('#trip-form'));show($('#weather-result'),await api('weather',{latitude:Number(f.get('latitude')),longitude:Number(f.get('longitude')),start:t.get('start'),end:t.get('end'),confirmed:f.has('confirmed')}))});$('#limits-form').onsubmit=run(async e=>{let f=new FormData(e.target);await api('usage/limits',{month:Number(f.get('month')),day:Number(f.get('day'))});await refresh()});$('#models').onclick=run(async()=>show($('#model-result'),await api('models')));run(refresh)();

async function refreshPhotos(){const sel=$('#photo-item');sel.replaceChildren(...state.items.map(i=>{let o=el('option',i.name);o.value=i.id;return o}));const photos=await api('photos');$('#photo-list').replaceChildren(...photos.map(p=>{let d=el('div',undefined,'photo-card'),img=el('img');img.src='/api/photos/'+p.id;img.alt=state.items.find(i=>i.id===p.item)?.name||'Kleidungsfoto';d.append(img,button('Foto löschen',async()=>{if(confirm('Foto entfernen?')){await api('photos/'+p.id+'/delete',{ids:[]});await refreshPhotos()}}));return d}))}
$('#photo-form').onsubmit=run(async e=>{const f=new FormData(e.target),file=f.get('photo');if(file.size>2000000)throw Error('Maximal 2 MB pro Foto.');const data=await new Promise((resolve,reject)=>{const reader=new FileReader();reader.onload=()=>resolve(reader.result.split(',')[1]);reader.onerror=reject;reader.readAsDataURL(file)});await api('photos',{item:$('#photo-item').value,base64:data});e.target.reset();await refreshPhotos()});
$('#delete-account').onclick=run(async()=>{if(prompt('Zum endgültigen Löschen KONTO LÖSCHEN eingeben:')!=='KONTO LÖSCHEN')return;await api('privacy/delete-account',{confirmation:'KONTO LÖSCHEN'});document.querySelector('main').replaceChildren(el('p','Privates Konto gelöscht. Browser schließen, um zwischengespeicherte Basic-Anmeldedaten zu verwerfen.'))});

$('#media-form').onsubmit=run(async e=>{const f=new FormData(e.target),file=f.get('file'),task=f.get('task');if(!file.size||file.size>2000000)throw Error('Datei leer oder größer als 2 MB.');let quote=await api('ai/media-quote/'+task);if(!confirm(`Datei an RouteLLM übertragen? Modell ${quote.model}, maximal reservierte interne Einheiten ${quote.reserved_units} (keine garantierten Abacus-Credits).`))return;let b64=await new Promise((resolve,reject)=>{let r=new FileReader();r.onload=()=>resolve(r.result.split(',')[1]);r.onerror=reject;r.readAsDataURL(file)});let result=await api('ai/'+task,{base64:b64,confirmed:true,model:quote.model,units:quote.reserved_units});show($('#media-result'),result);let actions=$('#media-actions');actions.replaceChildren();if(task==='transcribe'){actions.append(button('Transkript als Reise-Freitext übernehmen',async()=>{$('#ai-text').value=result.draft.text;$('#ai-text').focus()}))}else{for(let item of result.draft.items){let row=el('div'),weight=el('input');weight.type='number';weight.min=1;weight.max=50000;weight.placeholder='Gewicht in g';weight.setAttribute('aria-label','Gewicht für '+item.name);let source=el('select');for(let [v,t] of [['measured','Gewogen'],['product','Produktangabe'],['estimate','Geschätzt']]){let opt=el('option',t);opt.value=v;source.append(opt)}row.append(el('span',item.name+' · '+item.color+' · '),weight,source,button('Übernehmen',async()=>{if(!Number.isInteger(Number(weight.value))||Number(weight.value)<1||Number(weight.value)>50000)throw Error('Gewicht ergänzen.');await api('items',{...item,grams:Number(weight.value),source:source.value});row.remove();await refresh()}));actions.append(row)}}});
$('#clear-ai-cache').onclick=run(async()=>{if(confirm('Alle gespeicherten KI-Entwürfe löschen? Budgetbuchungen bleiben bestehen.')){await api('privacy/clear-ai-cache',{ids:[]});$('#media-result').textContent='';$('#media-actions').replaceChildren();$('#ai-draft').textContent='';lastDraft=null;$('#draft-apply').disabled=true}});
$('#logout').onclick=run(async()=>{await api('logout',{ids:[]});location.replace('/login')});
$('#import-form').onsubmit=run(async e=>{let f=new FormData(e.target);show($('#import-result'),await api('import/utensils',{text:f.get('lines')}));await refresh()});

$('#image-preview-form').onsubmit=run(async e=>{let f=new FormData(e.target),file=f.get('file'),task=f.get('task');if(!file.size||file.size>2000000)throw Error('Maximal 2 MB.');let q=await api('image-preview/quote/'+task);if(!confirm(`Ein Bild über ${q.model}, ${q.reserved_units} interne Einheiten, erstellen?`))return;let b64=await new Promise((ok,no)=>{let r=new FileReader();r.onload=()=>ok(r.result.split(',')[1]);r.onerror=no;r.readAsDataURL(file)});let v=await api('image-preview/'+f.get('trip'),{task,outfit_number:Number(f.get('outfit')),scene:Number(f.get('scene')),use_clothes:f.has('clothes'),base64:b64,own_photo:f.has('own'),confirmed:true,model:q.model,units:q.reserved_units});let img=el('img');img.src='data:image/png;base64,'+v.image_base64;img.alt=v.label;img.className='generated-preview';let a=el('a','Gekennzeichnetes Bild herunterladen');a.href=img.src;a.download='KKK-KI-Szene-'+v.scene+'.png';$('#image-preview-result').replaceChildren(el('p',v.label+' · '+v.provenance),img,a);await refresh()});

$('#draft-apply').onclick=run(async()=>{if(!lastDraft||!confirm('Geprüfte Angaben übernehmen? Vorhandene Felder können überschrieben werden.'))return;let f=$('#trip-form'),d=lastDraft;for(let k of ['destination','start','end'])if(d[k])f.elements.namedItem(k).value=d[k];if(d.occasions?.length){let [first,...rest]=d.occasions;f.elements.namedItem('casual').value=first.name;f.elements.namedItem('casualday').value=first.day||0;f.elements.namedItem('casualdress').value=first.dress;f.elements.namedItem('formal').value='';f.elements.namedItem('extra_activities').value=rest.map(o=>`${o.day||0}; ${o.name.replaceAll(';',',').replaceAll('\n',' ')}; ${o.dress}`).join('\n');}$('#status').textContent+=' Reiseangaben, Dresscode, Gepäck und Tage vor dem Speichern prüfen.';location.hash='trip'});
function commandTrips(){let sel=$('#command-trip'),old=sel.value;sel.replaceChildren(...state.trips.map(t=>{let o=el('option',t.destination+' · '+t.start);o.value=t.id;return o}));if([...sel.options].some(o=>o.value===old))sel.value=old}

$('#command-from-transcript').onclick=run(async()=>{$('#command-text').value=$('#ai-text').value;commandTrips()});
$('#command-form').onsubmit=run(async e=>{let f=new FormData(e.target),id=f.get('trip'),text=f.get('text');if(!id)throw Error('Reise auswählen.');let p=await api(`trips/${id}/command-preview`,{text}),out=$('#command-result');out.replaceChildren(el('p',`Outfit ${p.number}: ${p.names.join(' + ')} · ${p.packing_preview.unplaced.length} nicht untergebrachte Teile.`),button('Änderung bestätigen',async()=>{await api(`trips/${id}/command-apply`,{text,revision:p.revision,confirmed:true});out.replaceChildren(el('p','Geändert. Outfitplan erneut freigeben.'));await refresh()}))});

$('#offline-import').onsubmit=run(async e=>{let file=new FormData(e.target).get('file');if(!file.size||file.size>16000)throw Error('Ungültige Dateigröße.');let data=JSON.parse(await file.text());let body={version:data.version,trip:data.trip,revision:data.revision,ids:data.ids,confirmed:false},p=await api('offline/status',body),out=$('#offline-result');out.replaceChildren(el('p',`${p.added.length} Teile abhaken, ${p.removed.length} Häkchen entfernen. Danach ${p.total} Teile gepackt.`),button('Import bestätigen',async()=>{await api('offline/status',{...body,confirmed:true});out.replaceChildren(el('p','Packstatus übernommen.'));await refresh()}))});

$('#shopping-form').onsubmit=run(async e=>{let f=new FormData(e.target),products=f.get('products').trim().split('\n').map(line=>{let [name,category,color,grams,price]=line.split(';').map(x=>x.trim());return {item:{name,category,color,grams:Number(grams),source:'estimate'},price_cents:Math.round(Number(price.replace(',','.'))*100)}});show($('#shopping-result'),await api('shopping/compare',{products,budget_cents:Math.round(Number(f.get('budget'))*100)}))});
$('#gallery-list').onclick=run(async()=>{let id=$('#image-preview-form').elements.namedItem('trip').value;if(!id)throw Error('Reise im Bildbereich auswählen.');let v=await api('gallery/'+id),out=$('#gallery-saved');out.replaceChildren();for(let x of v.images){let a=el('a',`${x.task} · Szene ${x.scene} herunterladen`);a.href=`/api/gallery/${encodeURIComponent(id)}/${encodeURIComponent(x.key)}`;out.append(el('p',x.label),a)}});

$('#companion-form').onsubmit=run(async e=>{let f=new FormData(e.target),v=await api('consent',{alias:f.get('alias')});$('#companion-code').textContent=v.code+' · '+location.origin+'/consent';e.target.reset()});$('#companion-list').onclick=run(async()=>{let rows=await api('consent'),out=$('#companion-result');out.replaceChildren();for(let x of rows){let d=el('div');d.append(el('span',x.alias+' · '+x.status+(x.share?' · Veröffentlichung erklärt':'')),button('Nachweis entfernen',async()=>{if(confirm('Nachweis löschen?')){await api('consent/'+x.id+'/delete',{ids:[]});d.remove()}}));out.append(d)}});

$('#place-form').onsubmit=run(async e=>{if(!confirm('Ortsnamen an Open-Meteo übertragen?'))return;let f=new FormData(e.target),v=await api('weather/locate',{name:f.get('name'),confirmed:true}),out=$('#place-results');out.replaceChildren();if(!v.results.length)out.append(el('p','Keine Orte gefunden.'));for(let x of v.results)out.append(button([x.name,x.region,x.country].filter(Boolean).join(' · '),async()=>{let w=$('#weather-form');w.elements.namedItem('latitude').value=x.latitude;w.elements.namedItem('longitude').value=x.longitude;out.replaceChildren(el('p','Koordinaten übernommen; Wetterabruf separat bestätigen.'))}))});
