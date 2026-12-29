"""Semakan automatik: python tools/semak.py [url]  (perlu playwright)"""
import sys, json
from playwright.sync_api import sync_playwright
U = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:4173/'
with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome', args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox'])
    g = b.new_context(viewport={'width': 1000, 'height': 700}, service_workers='block').new_page(); er = []; g.on('pageerror', lambda e: er.append(str(e))); g.on('console', lambda m: er.append(m.text) if m.type == 'error' and 'ERR_' not in m.text else None)
    g.goto(U); g.wait_for_function("window.__x&&__x.E.F.kes&&__x.E.F.kes.ok&&__x.E.F.otot?.ok", timeout=120000)
    r = g.evaluate("""async()=>{const {E,S,pergi,KES,KAWASAN,teks}=__x,M=E.M,o={hilang:[],tanpaTanda:[],pick:0,terjemah:[],baca:[]};
      const w=t=>new Promise(r=>setTimeout(r,t));
      for(const [k,C] of Object.entries(KES)){ if(!M.kes[k]) o.hilang.push(k); for(const f of C.f) if(!M.kes[k].show.some(j=>M.parts[j].n===f[0])&&!M.parts.some(p=>!p.kes&&p.n===f[0])) o.hilang.push(k+':'+f[0]); for(const t of [C.t,C.p,...C.d]) if(!t[0]||!t[1]) o.terjemah.push(k); pergi(C.k,k,{ms:1}); await w(350); if(document.querySelectorAll('.tanda').length<C.f.length) o.tanpaTanda.push(k+' '+document.querySelectorAll('.tanda').length+'/'+C.f.length); }
      for(const [k,K] of Object.entries(KAWASAN)) K.baca.forEach((b,i)=>{ if(!M.parts.some(p=>!p.kes&&K.limb.includes(p.limb)&&b[2].test(p.n))) o.baca.push(k+i); });
      pergi('dada',null,{ms:1}); await w(700); const t=performance.now(); const q=E.pick(E.w*.36,E.h*.45); o.ms=Math.round(performance.now()-t); o.pick=q.list.map(x=>M.parts[x.i].n+' '+(x.t*100).toFixed(1)).slice(0,30); return o;}""")
    print(json.dumps(r, ensure_ascii=False, indent=1)); print('ralat', er); b.close(); sys.exit(bool(er or r['hilang'] or r['baca'] or r['terjemah']))
