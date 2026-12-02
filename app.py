</div>
<div class="layout">
<aside class="panel"><h2>Bibliothèque moteur</h2><input id="search" placeholder="Rechercher un moteur…"><div class="engine-list" id="engineList"></div></aside>
<section class="content">
<div class="topgrid">
 <div class="panel">
  <h2 id="engineTitle">Sélectionne un moteur</h2><p id="engineInfo">Les caractéristiques apparaîtront ici.</p>
  <div class="stats">
   <div class="stat"><small>Puissance d'origine</small><strong id="baseHp">—</strong><small>ch</small></div>
   <div class="stat"><small>Puissance estimée</small><strong id="newHp">—</strong><small>Non calculée</small></div>
   <div class="stat"><small>Modifications</small><strong id="modCount">0</strong><small>sélectionnées</small></div>
  </div>
  <div class="verdict" id="verdict"><strong>Analyse :</strong> Choisis un moteur pour commencer.</div>
 </div>
 <div class="panel"><h2>Vue mécanique</h2><div class="engine-art">
 <svg viewBox="0 0 420 250" role="img" aria-label="Illustration stylisée d'un moteur">
 <defs><linearGradient id="metal" x2="0" y2="1"><stop stop-color="#c1ccd3"/><stop offset="1" stop-color="#465b69"/></linearGradient></defs>
 <g stroke="#0a0d11" stroke-width="7" stroke-linejoin="round">
 <path fill="url(#metal)" d="M92 75h205l27 28v91H79v-89z"/><path fill="#667d8c" d="M120 45h147v38H120z"/>
 <path fill="#273946" d="M55 105h38v73H55zM324 116h40v65h-40z"/><path fill="#879ba8" d="M112 103h174v75H112z"/>
 <path fill="#1b2b35" d="M131 116h33v49h-33zM178 116h33v49h-33zM225 116h33v49h-33z"/>
 <path fill="#b9c5ce" d="M107 183h205v23H107z"/><path fill="#344b57" d="M145 27h95v19h-95zM28 133h27v29H28z"/>
 </g><g fill="#65d9b7"><circle cx="147" cy="91" r="7"/><circle cx="244" cy="91" r="7"/><path d="M340 65h40v12h-40zM354 77h12v39h-12z"/></g>
 <g stroke="#d7e1e9" stroke-width="5" fill="none"><path d="M80 80Q48 72 45 102v24M300 61q45-18 59 4M95 211h225"/></g></svg>
 </div><p class="note">Illustration décorative, non spécifique au moteur sélectionné.</p></div>
</div>
<div class="panel">
 <div class="use-row"><h2>Configuration des pièces</h2><div><label for="use">Utilisation </label><select id="use"><option value="daily">Daily / route</option><option value="route">Route</option><option value="track">Circuit</option><option value="rallycross">Rallycross</option></select></div></div>
 <div class="mods" id="mods"></div>
 <p class="note"><span class="badge">À savoir</span> La puissance réelle n'est pas calculée automatiquement : elle dépend du moteur, des pièces exactes, de leur dimensionnement et de la mise au point. Aucune valeur fictive n'est ajoutée.</p>
</div>
<div class="panel"><h2>Recherche de pièces</h2><p>Choisis des éléments ci-dessus pour obtenir des recherches adaptées au moteur sélectionné.</p><div class="links" id="partLinks"></div></div>
</section>
</div>
</main>
<script>
let engines=[],mods=[],selected=null;
const chosen=new Set();
const $=id=>document.getElementById(id);
function esc(s){return String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
async function load(){
 try{
  const r=await fetch('/api/data');if(!r.ok)throw new Error('API indisponible');
  const d=await r.json();engines=d.engines;mods=d.mods;
  renderEngines();renderMods();if(engines.length)selectEngine(engines[0].id);
 }catch(e){$('engineList').textContent='Impossible de charger la base moteur. Recharge la page.';}
}
function renderEngines(){
 const q=$('search').value.toLowerCase();$('engineList').innerHTML='';
 engines.filter(e=>(e.brand+' '+e.name).toLowerCase().includes(q)).forEach(e=>{
  const b=document.createElement('button');b.className='engine'+(selected&&selected.id===e.id?' active':'');
  b.innerHTML='<b>'+esc(e.brand+' '+e.name)+'</b><small>'+esc(e.displacement+' L · '+e.hp+' ch · '+e.induction)+'</small>';
  b.onclick=()=>selectEngine(e.id);$('engineList').appendChild(b);
 });
}
function selectEngine(id){selected=engines.find(e=>e.id===id);renderEngines();update();}
function renderMods(){
 $('mods').innerHTML='';
 mods.forEach(m=>{
  const d=document.createElement('div');d.className='mod'+(chosen.has(m.id)?' selected':'');
  d.innerHTML='<div class="mod-head"><h3>'+esc(m.name)+'</h3><input aria-label="Sélectionner '+esc(m.name)+'" type="checkbox" '+(chosen.has(m.id)?'checked':'')+'></div><p>'+esc(m.desc)+'</p>';
  d.querySelector('input').onchange=e=>{e.target.checked?chosen.add(m.id):chosen.delete(m.id);renderMods();update();};
  $('mods').appendChild(d);
 });
}
function update(){
 if(!selected)return;
 $('engineTitle').textContent=selected.brand+' '+selected.name;
 $('engineInfo').textContent=selected.displacement+' L · '+selected.fuel+' · '+selected.induction;
 $('baseHp').textContent=selected.hp;
 $('newHp').textContent='—';
 $('modCount').textContent=chosen.size;
 ['baseHp','modCount'].forEach(id=>{$(id).classList.remove('bump');void $(id).offsetWidth;$(id).classList.add('bump');});
 let message=chosen.size?'Configuration composée de '+chosen.size+' famille(s) de pièces. Vérifie les références et compatibilités avant de valider.':'Aucune modification sélectionnée : moteur d’origine.';
 const use=$('use').value;
 if(use==='daily'&&chosen.has('turbo'))message+=' Une conversion turbo demande une étude complète et une validation professionnelle.';
 $('verdict').innerHTML='<strong>Analyse :</strong> '+esc(message);
 const links=$('partLinks');links.innerHTML='';
 const names=mods.filter(m=>chosen.has(m.id));
 if(!names.length)names.push({name:'pièces moteur'});
 names.forEach(m=>{
  const a=document.createElement('a');a.className='linkbtn';a.target='_blank';a.rel='noopener';
  a.href='https://www.google.com/search?q='+encodeURIComponent(selected.brand+' '+selected.name+' '+m.name+' pièces dimensions');
  a.textContent='Chercher : '+m.name;links.appendChild(a);
 });
}
$('search').addEventListener('input',renderEngines);
$('use').addEventListener('change',update);
load();
</script>
</body></html>"""

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/data":
            payload = {"engines": get_engines(), "mods": MODS}
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            body = PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    def log_message(self, format, *args):
        print("%s - %s" % (self.address_string(), format % args))

if __name__ == "__main__":
    init_db()
    print(f"ENGINE DATABASE lancé sur http://localhost:{PORT}")
    HTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
