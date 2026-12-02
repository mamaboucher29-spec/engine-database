from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs, quote
import json
import sqlite3
import os

PORT = int(os.environ.get("PORT", 8000))
DB = "engines.db"

# Les gains sont uniquement des valeurs de démonstration pour le simulateur.
MODS = [
    {"id": "admission", "name": "Admission", "hp": 3, "cost": "€", "uses": ["route", "daily"], "desc": "Modification illustrative de l'admission."},
    {"id": "echappement", "name": "Échappement", "hp": 4, "cost": "€€", "uses": ["route", "daily", "track"], "desc": "Modification illustrative de la ligne d'échappement."},
    {"id": "gestion", "name": "Gestion moteur", "hp": 8, "cost": "€€", "uses": ["route", "track"], "desc": "Valeur fictive : la gestion réelle dépend du moteur et de sa configuration."},
    {"id": "refroidissement", "name": "Refroidissement renforcé", "hp": 0, "cost": "€€", "uses": ["daily", "track", "rallycross"], "desc": "Pas de gain de puissance simulé ; vise surtout la maîtrise thermique."},
    {"id": "transmission", "name": "Transmission renforcée", "hp": 0, "cost": "€€", "uses": ["track", "rallycross"], "desc": "Pas de gain de puissance simulé ; peut améliorer la tenue en usage sévère."},
    {"id": "freinage", "name": "Freinage adapté", "hp": 0, "cost": "€€", "uses": ["route", "track", "rallycross"], "desc": "Pas de gain de puissance ; élément de sécurité à considérer avec toute évolution."},
    {"id": "turbo", "name": "Suralimentation", "hp": 20, "cost": "€€€", "uses": ["track", "rallycross"], "desc": "Valeur fictive et non prédictive. Une conversion réelle exige une étude complète et une mise au point professionnelle."},
]

ENGINES = [
    ("Peugeot", "TU3JP", 1.4, 75, "Essence", "Atmosphérique"),
    ("Peugeot", "TU5JP", 1.6, 90, "Essence", "Atmosphérique"),
    ("Peugeot", "TU5JP4", 1.6, 110, "Essence", "Atmosphérique"),
    ("Peugeot", "XU10J4", 2.0, 155, "Essence", "Atmosphérique"),
    ("Peugeot", "XU10J2TE", 2.0, 147, "Essence", "Turbo"),
    ("Peugeot", "EW10J4", 2.0, 136, "Essence", "Atmosphérique"),
    ("Renault", "K4M", 1.6, 110, "Essence", "Atmosphérique"),
    ("Renault", "F4R", 2.0, 140, "Essence", "Atmosphérique"),
    ("Volkswagen", "1.8T", 1.8, 150, "Essence", "Turbo"),
    ("Honda", "B16A2", 1.6, 160, "Essence", "Atmosphérique"),
    ("Toyota", "3S-GE", 2.0, 175, "Essence", "Atmosphérique"),
    ("Volvo", "B5234T", 2.3, 225, "Essence", "Turbo"),
]

def db_conn():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    con = db_conn()
    con.execute("""
        CREATE TABLE IF NOT EXISTS engines (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            brand TEXT NOT NULL,
            name TEXT NOT NULL,
            displacement REAL,
            hp INTEGER,
            fuel TEXT,
            induction TEXT
        )
    """)
    for e in ENGINES:
        found = con.execute(
            "SELECT id FROM engines WHERE brand=? AND name=?",
            (e[0], e[1])
        ).fetchone()
        if not found:
            con.execute(
                "INSERT INTO engines (brand,name,displacement,hp,fuel,induction) VALUES (?,?,?,?,?,?)",
                e
            )
    con.commit()
    con.close()

def get_engines():
    con = db_conn()
    rows = con.execute("SELECT * FROM engines ORDER BY brand, name").fetchall()
    con.close()
    return [dict(r) for r in rows]

PAGE = r"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ENGINE DATABASE</title>
<style>
:root{--bg:#0b0e13;--panel:#131922;--panel2:#19222d;--line:#283341;--text:#edf2f7;--muted:#91a0b2;--accent:#65d5b3;--orange:#ffb86b}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--text);font:15px/1.5 system-ui,Segoe UI,Arial}
header{padding:24px clamp(16px,4vw,48px);border-bottom:1px solid var(--line);display:flex;align-items:center;justify-content:space-between;gap:20px}
.logo{font-weight:850;letter-spacing:.13em}.logo span{color:var(--accent)}
header small{color:var(--muted)}
main{max-width:1450px;margin:auto;padding:28px clamp(14px,3vw,40px)}
.layout{display:grid;grid-template-columns:310px minmax(0,1fr);gap:22px}
.panel{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:20px}
h1{font-size:clamp(24px,3vw,36px);margin:0 0 8px}h2{font-size:18px;margin:0 0 16px}
p{color:var(--muted);margin:0 0 16px}
label{display:block;color:var(--muted);font-size:12px;margin:14px 0 6px}
input,select{width:100%;background:#0d1219;border:1px solid var(--line);color:var(--text);padding:11px 12px;border-radius:9px;font:inherit}
button,.linkbtn{border:0;border-radius:9px;background:var(--accent);color:#07130f;padding:11px 14px;font-weight:750;cursor:pointer;text-decoration:none;display:inline-block}
button:hover,.linkbtn:hover{filter:brightness(1.08);transform:translateY(-1px)}
button,.linkbtn{transition:transform .18s,filter .18s}
.engine-list{display:grid;gap:8px;max-height:62vh;overflow:auto;margin-top:16px}
.engine{padding:12px;border:1px solid var(--line);border-radius:10px;background:#0e141c;text-align:left;color:var(--text);width:100%}
.engine.active{border-color:var(--accent);background:#14251f}
.engine b{display:block}.engine small{color:var(--muted)}
.content{display:grid;gap:22px}
.topgrid{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(260px,.85fr);gap:22px}
.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:18px 0}
.stat{background:#0e141c;border:1px solid var(--line);border-radius:12px;padding:14px}
.stat small{display:block;color:var(--muted)}.stat strong{font-size:24px}
.engine-art{min-height:220px;display:grid;place-items:center;background:radial-gradient(ellipse at center,#253442 0%,#111720 65%);border-radius:12px;overflow:hidden}
.engine-art svg{width:min(100%,390px);height:auto;transition:transform .35s ease}
.engine-art:hover svg{transform:rotate(-4deg) scale(1.05)}
.mods{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:10px}
.mod{background:#0e141c;border:1px solid var(--line);border-radius:12px;padding:14px;transition:border-color .2s,transform .2s}
.mod:hover{border-color:#607b8b;transform:translateY(-3px)}
.mod-head{display:flex;justify-content:space-between;gap:10px}.mod h3{margin:0;font-size:15px}
.mod p{font-size:13px;margin:8px 0}
.mod input{width:auto;accent-color:var(--accent)}
.mod-foot{display:flex;justify-content:space-between;align-items:center;color:var(--muted);font-size:12px}
.verdict{padding:14px;border-radius:12px;background:#0e141c;border:1px solid var(--line)}
.verdict strong{color:var(--accent)}
.links{display:flex;flex-wrap:wrap;gap:8px}
.note{font-size:12px;color:var(--muted);margin-top:14px}
@media(max-width:950px){.layout{grid-template-columns:1fr}.engine-list{max-height:260px}.topgrid{grid-template-columns:1fr}}
@media(max-width:520px){.stats{grid-template-columns:1fr}.panel{padding:15px}header{align-items:flex-start;flex-direction:column}}
</style>
</head>
<body>
<header><div class="logo">ENGINE <span>DATABASE</span></div><small>Bibliothèque moteur · Simulateur de projet</small></header>
<main>
<div style="margin-bottom:24px"><h1>Configure ton projet moteur</h1><p>Choisis un moteur, sélectionne des modifications et compare les scénarios.</p></div>
<div class="layout">
<aside class="panel">
<h2>Bibliothèque</h2>
<input id="search" placeholder="Rechercher une marque ou un moteur…">
<div class="engine-list" id="engineList"></div>
</aside>
<section class="content">
<div class="topgrid">
<div class="panel">
<h2 id="engineTitle">Sélectionne un moteur</h2>
<p id="engineInfo">Les données affichées dépendent du moteur sélectionné.</p>
<div class="stats">
<div class="stat"><small>Puissance d'origine</small><strong id="baseHp">—</strong><small>ch</small></div>
<div class="stat"><small>Puissance simulée</small><strong id="newHp">—</strong><small>ch · illustrative</small></div>
<div class="stat"><small>Écart</small><strong id="delta">—</strong><small>ch</small></div>
</div>
<div class="verdict" id="verdict">Choisis un moteur et une utilisation pour afficher un avis.</div>
</div>
<div class="panel">
<h2>Vue moteur</h2>
<div class="engine-art" title="Illustration stylisée, non spécifique à un moteur">
<svg viewBox="0 0 420 250" role="img" aria-label="Illustration stylisée d'un moteur">
<defs><linearGradient id="metal" x2="0" y2="1"><stop stop-color="#a8b7c5"/><stop offset="1" stop-color="#465666"/></linearGradient></defs>
<g stroke="#0a0d11" stroke-width="7" stroke-linejoin="round">
<path fill="url(#metal)" d="M92 75h205l27 28v91H79v-89z"/>
<path fill="#667888" d="M120 45h147v38H120z"/>
<path fill="#273644" d="M55 105h38v73H55zM324 116h40v65h-40z"/>
<path fill="#8798a7" d="M112 103h174v75H112z"/>
<path fill="#1b2732" d="M131 116h33v49h-33zM178 116h33v49h-33zM225 116h33v49h-33z"/>
<path fill="#b9c5ce" d="M107 183h205v23H107z"/>
<path fill="#344653" d="M145 27h95v19h-95zM28 133h27v29H28z"/>
</g>
<g fill="#65d5b3"><circle cx="147" cy="91" r="7"/><circle cx="244" cy="91" r="7"/><path d="M340 65h40v12h-40zM354 77h12v39h-12z"/></g>
<g stroke="#d7e1e9" stroke-width="5" fill="none"><path d="M80 80Q48 72 45 102v24M300 61q45-18 59 4M95 211h225"/></g>
</svg>
</div>
<p class="note">Illustration décorative : elle ne représente pas exactement le moteur choisi.</p>
</div>
</div>
<div class="panel">
<div style="display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap">
<h2>Modifications</h2>
<div><label style="display:inline;margin-right:8px">Utilisation</label>
<select id="use" style="width:auto">
<option value="daily">Daily / route</option><option value="route">Route</option><option value="track">Circuit</option><option value="rallycross">Rallycross</option>
</select></div>
</div>
<div class="mods" id="mods"></div>
<div class="note">Les gains affichés sont fictifs et servent uniquement à tester l’interface. Ils ne prédisent pas le résultat réel d’une modification.</div>
</div>
<div class="panel">
<h2>Rechercher des pièces</h2>
<p>Les liens ouvrent une recherche web liée au moteur et à la modification sélectionnée.</p>
<div class="links" id="partLinks"></div>
</div>
</section>
</div>
</main>
<script>
let engines=[], mods=[], selected=null;
const chosen=new Set();
const $=id=>document.getElementById(id);
async function load(){
  const r=await fetch('/api/data'); const d=await r.json();
  engines=d.engines; mods=d.mods;
  renderEngines(); renderMods();
  if(engines.length) selectEngine(engines[0].id);
}
function renderEngines(){
 const q=$('search').value.toLowerCase();
 $('engineList').innerHTML='';
 engines.filter(e=>(e.brand+' '+e.name).toLowerCase().includes(q)).forEach(e=>{
  const b=document.createElement('button'); b.className='engine'+(selected&&selected.id===e.id?' active':'');
  b.innerHTML='<b>'+esc(e.brand+' '+e.name)+'</b><small>'+esc(e.displacement+' L · '+e.hp+' ch · '+e.induction)+'</small>';
  b.onclick=()=>selectEngine(e.id); $('engineList').appendChild(b);
 });
}
function selectEngine(id){selected=engines.find(e=>e.id===id);renderEngines();update();}
function renderMods(){
 $('mods').innerHTML='';
 mods.forEach(m=>{
  const d=document.createElement('div');d.className='mod';
  d.innerHTML='<div class="mod-head"><h3>'+esc(m.name)+'</h3><label style="margin:0"><input type="checkbox" '+(chosen.has(m.id)?'checked':'')+'></label></div><p>'+esc(m.desc)+'</p><div class="mod-foot"><span>Impact simulé : '+(m.hp>=0?'+':'')+m.hp+' ch</span><span>'+esc(m.cost)+'</span></div>';
  d.querySelector('input').onchange=e=>{e.target.checked?chosen.add(m.id):chosen.delete(m.id);update()};
  $('mods').appendChild(d);
 });
}
function update(){
 if(!selected)return;
 const use=$('use').value;
 const active=mods.filter(m=>chosen.has(m.id));
 const delta=active.reduce((s,m)=>s+m.hp,0);
 $('engineTitle').textContent=selected.brand+' '+selected.name;
 $('engineInfo').textContent=selected.displacement+' L · '+selected.fuel+' · '+selected.induction;
 $('baseHp').textContent=selected.hp;
 $('newHp').textContent=selected.hp+delta;
 $('delta').textContent=(delta>=0?'+':'')+delta;
 const unsuitable=active.filter(m=>!m.uses.includes(use));
 let verdict='Sélection cohérente pour l’utilisation choisie.';
 if(!active.length)verdict='Aucune modification sélectionnée : puissance d’origine.';
 else if(unsuitable.length)verdict='À examiner : '+unsuitable.map(m=>m.name).join(', ')+' n’est pas marqué comme adapté à cette utilisation dans ce catalogue.';
 $('verdict').innerHTML='<strong>Analyse :</strong> '+esc(verdict);
 const links=$('partLinks');links.innerHTML='';
 const items=active.length?active:[{name:'pièces moteur'}];
 items.forEach(m=>{
  const a=document.createElement('a');a.className='linkbtn';a.target='_blank';a.rel='noopener';
  a.href='https://www.google.com/search?q='+encodeURIComponent(selected.brand+' '+selected.name+' '+m.name+' pièces');
  a.textContent='Chercher : '+m.name;links.appendChild(a);
 });
 if(!active.length){const a=document.createElement('a');a.className='linkbtn';a.target='_blank';a.rel='noopener';a.href='https://www.google.com/search?q='+encodeURIComponent(selected.brand+' '+selected.name+' pièces moteur');a.textContent='Rechercher des pièces moteur';links.appendChild(a)}
}
function esc(s){return String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
$('search').addEventListener('input',renderEngines);
$('use').addEventListener('change',update);
load();
</script>
</body></html>"""

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/data":
            engines = get_engines()
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(json.dumps({"engines": engines, "mods": MODS}, ensure_ascii=False).encode())
        else:
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(PAGE.encode("utf-8"))

    def log_message(self, format, *args):
        print("%s - %s" % (self.address_string(), format % args))

if __name__ == "__main__":
    init_db()
    print(f"ENGINE DATABASE lancé sur http://localhost:{PORT}")
    HTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
