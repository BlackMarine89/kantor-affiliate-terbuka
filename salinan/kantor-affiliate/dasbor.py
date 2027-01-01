"""Dashboard kantor affiliate. Di Mac ini langsung terbuka; perangkat di jaringan Tailscale juga, tanpa kata sandi (keputusan Pemilik). Keputusan tetap lewat Telegram.

Tidak pernah mendengar di Wi-Fi atau internet: hanya 127.0.0.1 dan alamat Tailscale (100.64.0.0/10).
"""
from __future__ import annotations

import ipaddress
import json
import os
import re
import subprocess
import sys
import threading
import time
from datetime import datetime
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import atur  # noqa: E402
import harian  # noqa: E402
import hp  # noqa: E402
import hp_agen  # noqa: E402
import inti  # noqa: E402
import obrolan  # noqa: E402
import perbaikan  # noqa: E402
import posting  # noqa: E402
import riset  # noqa: E402
import shopee  # noqa: E402
import video  # noqa: E402

PORT = int(os.environ.get("KANTOR_PORT") or 8866)
MAKS = 5_000_000
SARAN = ["Produk rumah tangga yang ramai di Shopee", "Kategori terlaris TikTok Shop Indonesia", "Produk yang dicari menjelang Ramadan", "Gaya video affiliate yang ramai di TikTok"]
TAB = [("ringkas", "Ringkasan"), ("tim", "Tim agen"), ("chat", "Chat Hermes"), ("hp", "HP Samsung"), ("hp_pakai", "Penggunaan HP"), ("riset", "Riset & marketing"), ("produk", "Produk"), ("konten", "Konten"), ("sosmed", "Sosial media"), ("komisi", "Komisi"), ("sistem", "Sistem")]
# Logo milik TikTok dan Shopee, dipakai hanya sebagai penanda marketplace.
LOGO = {"tiktok": "M12.525.02c1.31-.02 2.61-.01 3.91-.02.08 1.53.63 3.09 1.75 4.17 1.12 1.11 2.7 1.62 4.24 1.79v4.03c-1.44-.05-2.89-.35-4.2-.97-.57-.26-1.1-.59-1.62-.93-.01 2.92.01 5.84-.02 8.75-.08 1.4-.54 2.79-1.35 3.94-1.31 1.92-3.58 3.17-5.91 3.21-1.43.08-2.86-.31-4.08-1.03-2.02-1.19-3.44-3.37-3.65-5.71-.02-.5-.03-1-.01-1.49.18-1.9 1.12-3.72 2.58-4.96 1.66-1.44 3.98-2.13 6.15-1.72.02 1.48-.04 2.96-.04 4.44-.99-.32-2.15-.23-3.02.37-.63.41-1.11 1.04-1.36 1.75-.21.51-.15 1.07-.14 1.61.24 1.64 1.82 3.02 3.5 2.87 1.12-.01 2.19-.66 2.77-1.61.19-.33.4-.67.41-1.06.1-1.79.06-3.57.07-5.36.01-4.03-.01-8.05.02-12.07z",
        "shopee": "M15.9414 17.9633c.229-1.879-.981-3.077-4.1758-4.0969-1.548-.528-2.277-1.22-2.26-2.1719.065-1.056 1.048-1.825 2.352-1.85a5.2898 5.2898 0 0 1 2.8838.89c.116.072.197.06.263-.039.09-.145.315-.494.39-.62.051-.081.061-.187-.068-.281-.185-.1369-.704-.4149-.983-.5319a6.4697 6.4697 0 0 0-2.5118-.514c-1.909.008-3.4129 1.215-3.5389 2.826-.081 1.1629.494 2.1078 1.73 2.8278.262.152 1.6799.716 2.2438.892 1.774.552 2.695 1.5419 2.478 2.6969-.197 1.047-1.299 1.7239-2.818 1.7439-1.2039-.046-2.2878-.537-3.1278-1.19l-.141-.11c-.104-.08-.218-.075-.287.03-.05.077-.376.547-.458.67-.077.108-.035.168.045.234.35.293.817.613 1.134.775a6.7097 6.7097 0 0 0 2.8289.727 4.9048 4.9048 0 0 0 2.0759-.354c1.095-.465 1.8029-1.394 1.9449-2.554zM11.9986 1.4009c-2.068 0-3.7539 1.95-3.8329 4.3899h7.6657c-.08-2.44-1.765-4.3899-3.8328-4.3899zm7.8516 22.5981-.08.001-15.7843-.002c-1.074-.04-1.863-.91-1.971-1.991l-.01-.195L1.298 6.2858a.459.459 0 0 1 .45-.494h4.9748C6.8448 2.568 9.1607 0 11.9996 0c2.8388 0 5.1537 2.5689 5.2757 5.7898h4.9678a.459.459 0 0 1 .458.483l-.773 15.5883-.007.131c-.094 1.094-.979 1.9769-2.0709 2.0059z"}
GAYA = """:root{color-scheme:light dark;--b:light-dark(#f4efe4,#141a17);--k:light-dark(#fcf9f2,#1c2420);--t:light-dark(#1f2b26,#ece7da);--r:light-dark(#5f665f,#a5aca2);--g:light-dark(#e2d9c6,#34403a);--n:light-dark(#f1e9da,#26302b);--h:#1f2b26;--o:light-dark(#a8441c,#eda27a);--a:light-dark(#17694a,#6fcfa6);--m:light-dark(#a4281c,#f29a88);--w:light-dark(#855200,#e8bd6a);--sh:#ee4d2d;--tt:light-dark(#010101,#fff);--serif:ui-serif,"New York",Georgia,serif}
:root[data-tema=terang]{color-scheme:light}:root[data-tema=gelap]{color-scheme:dark}
*{box-sizing:border-box}body{margin:0;background:var(--b);color:var(--t);font:15px/1.5 "DM Sans",system-ui,sans-serif}main{max-width:1204px;margin:auto;padding:20px 16px 56px}
p{margin:2px 0}.r{color:var(--r)}.s{font-size:13px}pre{white-space:pre-wrap;font:inherit;margin:4px 0 12px}a{color:inherit;text-decoration-color:var(--o);text-underline-offset:3px}:focus-visible{outline:2px solid var(--o);outline-offset:2px}
.hero{background:var(--h);color:#f6f0e2;border-radius:20px;padding:26px 28px;display:flex;flex-wrap:wrap;gap:18px 28px;align-items:flex-end;justify-content:space-between}
.merek{display:flex;align-items:center;gap:20px}.merek h1{font:700 38px/1.1 var(--serif);margin:0;letter-spacing:-.01em}.logo{display:flex;gap:10px;padding-right:20px;border-right:1px solid #57645d}.logo span{display:grid;place-items:center;width:48px;height:48px;border-radius:13px;background:#010101;color:#fff}.logo span+span{background:#ee4d2d}.logo svg{width:27px;height:27px}
.hero p{margin-top:12px;color:#dcd7c8}.alat{display:flex;align-items:center;gap:8px;font-size:13px;color:#dcd7c8}.alat button{font:600 14px/1 inherit;font-family:inherit;color:#f6f0e2;background:#34423b;border:1px solid #55645c;border-radius:12px;min-height:40px;padding:0 14px;cursor:pointer}.alat button:hover{background:#435249}
nav{display:flex;flex-wrap:wrap;gap:8px;margin:22px 0}nav a{display:flex;align-items:center;gap:7px;text-decoration:none;font-weight:600;font-size:14px;padding:8px 17px;border:1px solid var(--g);border-radius:99px;background:var(--k)}nav a:hover{border-color:var(--o)}nav a[aria-current]{background:var(--h);color:#f6f0e2;border-color:light-dark(#1f2b26,#6b7a72)}#lencana{background:#eda27a;color:#1f2b26;border-radius:99px;padding:0 8px;font-size:13px}#lencana:empty{display:none}
.k{background:var(--k);border:1px solid var(--g);border-radius:18px;padding:20px;margin-bottom:18px;overflow-wrap:anywhere}.kh{display:flex;flex-wrap:wrap;gap:2px 16px;justify-content:space-between;align-items:baseline;margin-bottom:12px}h2{font:700 21px/1.25 var(--serif);margin:0}h3{font-size:13px;font-weight:700;color:var(--o);margin:0 0 6px}*+h3{margin-top:16px}
.dua{display:grid;gap:12px 32px;grid-template-columns:repeat(auto-fit,minmax(min(100%,400px),1fr))}.dua h3{margin-top:0}.item{border-top:1px solid var(--g);padding:8px 0;font-size:14px}.item:first-of-type,.kh+.item{border-top:0}.tag{background:var(--n);border-radius:99px;padding:1px 9px;font-size:12px;margin-right:4px}
.angka{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(150px,1fr))}.angka>div,.alur>div,.tim>div{background:var(--n);border:1px solid var(--g);border-radius:12px;padding:12px}.angka h3{margin:0}.angka b,.jml{font-size:25px;line-height:1.3;font-weight:700;font-variant-numeric:tabular-nums}
.tim{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(190px,1fr))}.alur{display:grid;gap:12px;grid-template-columns:repeat(6,minmax(170px,1fr));overflow-x:auto;padding-bottom:4px}.alur h3{margin:0}
.st::before{content:"";display:inline-block;width:8px;height:8px;border-radius:50%;background:currentColor;margin-right:7px}.ok{color:var(--a)}.gagal{color:var(--m)}.awas{color:var(--w)}.ps{width:15px;height:15px;vertical-align:-2px;margin-right:4px}.ps.shopee{color:var(--sh)}.ps.tiktok{color:var(--tt)}
.w{overflow-x:auto;overflow-wrap:normal}td:last-child,th{white-space:nowrap}td{min-width:64px}label input{width:100%}table{border-collapse:collapse;width:100%;font-size:14px}th,td{text-align:left;padding:8px 14px 8px 0;border-bottom:1px solid var(--g);vertical-align:top}tr:last-child td{border-bottom:0}th{color:var(--r);font-weight:600}
details{border-top:1px solid var(--g);padding:10px 0}details:first-of-type{border-top:0}summary{cursor:pointer}details h3:first-of-type{margin-top:12px}select,input,form button{font:inherit;color:inherit;padding:8px 12px;border:1px solid var(--g);border-radius:10px;background:var(--b);max-width:100%}form button{background:var(--h);color:#f6f0e2;font-weight:600;cursor:pointer}label{display:inline-block;margin:10px 14px 0 0}
.hpk{display:grid;grid-template-columns:auto 1fr;gap:28px;align-items:center}.hpk svg{width:132px;height:auto;display:block}.hpk dl{display:grid;grid-template-columns:auto 1fr;gap:8px 20px;margin:0}.hpk dt{color:var(--r)}.hpk dd{margin:0}
#gambarlayar{display:block;height:min(74vh,760px);width:auto;max-width:100%;object-fit:contain;margin:14px auto 0;border:6px solid #1f2b26;border-radius:22px;background:#1f2b26}#gambarlayar[hidden]{display:none}#gambarlayar{cursor:pointer;touch-action:none;user-select:none;-webkit-user-select:none;-webkit-touch-callout:none}#kendali{max-width:620px;margin:14px auto 0}#kendali .putus{justify-content:center}
.baris{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-top:8px}.baris input{flex:1;min-width:min(100%,260px);min-height:44px}.baris button{min-height:44px}.saran{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0 14px}form .saran button{background:var(--n);color:var(--t);font-weight:400;font-size:13px;border:1px solid var(--g);border-radius:99px;padding:5px 12px;margin:0}.kedua{font:inherit;font-weight:600;color:inherit;background:var(--k);border:1px solid var(--r);border-radius:10px;padding:0 14px;cursor:pointer}.lap{max-width:75ch;margin-top:8px}
#obrolan{display:flex;flex-direction:column;gap:10px;height:min(56vh,560px);overflow-y:auto;padding:4px 2px 14px}.g{max-width:min(80%,720px);padding:10px 14px;border-radius:14px;white-space:pre-wrap;overflow-wrap:anywhere;background:var(--n);align-self:flex-start}.g.orang{align-self:flex-end;background:var(--h);color:#f6f0e2}.g.gagal{color:var(--m)}.g time{display:block;font-size:12px;opacity:.75;margin-top:4px}
#tulis{display:flex;gap:10px;align-items:flex-end;border-top:1px solid var(--g);padding-top:14px}#tulis textarea{flex:1;font:inherit;color:inherit;background:var(--b);border:1px solid var(--g);border-radius:12px;padding:10px 12px;resize:vertical;min-height:48px;max-height:200px}#tulis button{min-height:48px;padding:0 20px}button:disabled{opacity:.55;cursor:default}.tb{background:none;border:0;color:var(--o);font:inherit;font-weight:600;font-size:13px;cursor:pointer;padding:6px 0}
.galeri{display:grid;gap:18px;grid-template-columns:repeat(auto-fill,minmax(min(100%,210px),1fr))}.galeri video{display:block;width:100%;aspect-ratio:9/16;border-radius:14px;background:#1f2b26}.galeri p{margin-top:6px}
.ide{display:grid;gap:12px;grid-template-columns:repeat(auto-fill,minmax(min(100%,260px),1fr))}.ide>div{background:var(--n);border:1px solid var(--g);border-radius:12px;padding:14px}.ide .item{padding:10px 0}.ide .item button{min-height:40px;margin-top:8px}
.pilih{border:0;padding:0;margin:0 0 8px;display:flex;flex-wrap:wrap;gap:8px}.pilih legend{padding:0;margin-bottom:6px}.pilih label{margin:0;position:relative}.pilih input{position:absolute;inset:0;width:100%;height:100%;margin:0;opacity:0;cursor:pointer}.pilih span{display:flex;align-items:center;min-height:40px;padding:0 15px;border:1px solid var(--g);border-radius:99px;background:var(--n);font-weight:600;font-size:14px}.pilih input:checked+span{background:var(--h);color:#f6f0e2;border-color:light-dark(#1f2b26,#6b7a72)}.pilih input:focus-visible+span{outline:2px solid var(--o);outline-offset:2px}.baris [hidden]{display:none}.baris select{min-height:44px;max-width:min(100%,320px)}
.putus{display:flex;flex-wrap:wrap;gap:8px}.galeri .putus{margin-top:10px}.putus button{font:600 14px/1 inherit;font-family:inherit;min-height:44px;padding:0 14px;border-radius:10px;border:1px solid var(--g);background:var(--k);color:var(--t);cursor:pointer}.putus .p-setuju{background:#17694a;border-color:#17694a;color:#fff}.putus .p-tolak{color:var(--m)}.putus button:hover{border-color:var(--o)}
#hasilputus{position:fixed;z-index:9;left:50%;bottom:20px;transform:translateX(-50%);width:max-content;max-width:min(92vw,620px);margin:0;padding:14px 18px;border-radius:14px;background:var(--h);color:#f6f0e2;border:1px solid #55645c;box-shadow:0 8px 28px #0004}#hasilputus[hidden]{display:none}
@media(max-width:640px){.hpk{grid-template-columns:1fr;gap:16px}.hpk svg{width:96px}.g{max-width:92%}.hero{padding:20px}.merek{flex-wrap:wrap;gap:14px}.merek h1{font-size:30px}.logo{border:0;padding:0}.k{padding:16px}nav{flex-wrap:nowrap;overflow-x:auto;margin:16px -16px;padding:2px 16px}nav a{white-space:nowrap}}
""" + "".join(f'body[data-t={x}] [data-p]:not([data-p={x}]){{display:none}}' for x, _ in TAB)
SKRIP = """const h=document.getElementById('hidup'),c=document.getElementById('segar'),R=document.documentElement;
function tab(){const n=[...document.querySelectorAll('nav a')],a=n.find(x=>x.hash===location.hash)||n[0];n.forEach(x=>x===a?x.setAttribute('aria-current','page'):x.removeAttribute('aria-current'));document.body.dataset.t=a.hash.slice(1)}
function lencana(){document.getElementById('lencana').textContent=+h.firstElementChild.dataset.tunggu||''}
tab();lencana();addEventListener('hashchange',()=>{tab();scrollTo(0,0)});
document.getElementById('tema').onclick=()=>{const g=R.dataset.tema?R.dataset.tema==='gelap':matchMedia('(prefers-color-scheme:dark)').matches;R.dataset.tema=g?'terang':'gelap';try{localStorage.tema=R.dataset.tema}catch{}};
async function segar(){if(document.hidden)return;try{const r=await fetch('/hidup');if(!r.ok)throw 0;const t=await r.text();const o=[...h.querySelectorAll('details[open]')].map(d=>d.id);const f=document.activeElement?.closest?.('details')?.id;const x=h.querySelector('.alur')?.scrollLeft||0;h.innerHTML=t;o.forEach(i=>{const d=document.getElementById(i);if(d)d.open=true});if(f)document.querySelector('#'+f+' summary')?.focus();const a=h.querySelector('.alur');if(a)a.scrollLeft=x;lencana();c.textContent='Diperbarui '+new Date().toLocaleTimeString('id-ID')}catch{c.textContent='Terputus dari dashboard, mencoba lagi'}}
document.getElementById('ulang').onclick=segar;setInterval(segar,10000);document.addEventListener('visibilitychange',segar);
const O=document.getElementById('obrolan'),F=document.getElementById('tulis'),W=F.p,Q=document.getElementById('pesanchat');let cap='';
async function chat(){if(document.hidden||document.body.dataset.t!=='chat')return;try{const r=await fetch('/chat');if(!r.ok)throw 0;const t=await r.text();if(t!==cap){const bawah=O.scrollHeight-O.scrollTop-O.clientHeight<60||!cap;O.innerHTML=t;cap=t;if(bawah)O.scrollTop=O.scrollHeight}F.k.disabled=!!O.querySelector('[data-tunggu]')}catch{Q.textContent='Terputus dari dashboard, mencoba lagi'}}
async function kirimkan(u,b){const r=await fetch(u,{method:'POST',headers:{'X-Kantor':'1'},body:b});const t=await r.text();Q.textContent=t;return r.ok&&!t}
F.addEventListener('submit',async e=>{e.preventDefault();if(F.k.disabled||!W.value.trim())return;F.k.disabled=true;try{if(await kirimkan('/chat',W.value))W.value='';cap='';await chat()}catch{Q.textContent='Pesan belum terkirim. Coba lagi.'}finally{F.k.disabled=!!O.querySelector('[data-tunggu]')}W.focus()});
W.addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();F.requestSubmit()}});
document.getElementById('baru').onclick=async()=>{if(!confirm('Hapus percakapan ini untuk semua orang?'))return;await kirimkan('/chat/baru','-');cap='';chat()};
const V=document.getElementById('gambarlayar'),K=document.getElementById('ketlayar'),T=document.getElementById('lihat');let putar=0;
const D=document.getElementById('kendali'),U=document.getElementById('ketikhp'),I=document.getElementById('hasilhp');let segera=()=>{};
function henti(p){putar++;D.hidden=true;V.hidden=true;V.removeAttribute('src');T.textContent='Tampilkan layar';T.setAttribute('aria-pressed','false');K.textContent=p||'Layar tidak ditampilkan.'}
async function mulai(){const n=++putar,habis=Date.now()+600000;T.textContent='Hentikan';T.setAttribute('aria-pressed','true');K.textContent='Mengambil layar...';D.hidden=false;I.textContent='';
while(n===putar){if(document.body.dataset.t!=='hp')return henti();if(Date.now()>habis)return henti('Dihentikan setelah 10 menit. Tekan Tampilkan layar untuk melanjutkan.');
if(!document.hidden)try{const r=await fetch('/layar',{headers:{'X-Kantor':'1'}});if(n!==putar)return;if(r.ok){const u=URL.createObjectURL(await r.blob());if(n!==putar)return URL.revokeObjectURL(u);V.onload=()=>URL.revokeObjectURL(u);V.src=u;V.hidden=false;K.textContent='Tampil langsung. Ketuk atau geser gambarnya; tekan lama untuk menahan.'}else{V.hidden=true;K.textContent=await r.text();await new Promise(s=>setTimeout(s,2500))}}catch{V.hidden=true;K.textContent='Terputus dari dashboard, mencoba lagi';await new Promise(s=>setTimeout(s,2500))}
await new Promise(s=>{segera=s;setTimeout(s,600)})}}
let antre=Promise.resolve();
function hpkirim(d){antre=antre.then(async()=>{try{const r=await fetch('/hp',{method:'POST',headers:{'X-Kantor':'1'},body:JSON.stringify(d)});I.textContent=await r.text()}catch{I.textContent='Belum pasti terkirim. Lihat layarnya dulu sebelum mengulang.'}segera()});return antre}
let sentuh=null;const letak=e=>{const r=V.getBoundingClientRect(),b=V.clientLeft,j=v=>Math.min(1,Math.max(0,v));return[j((e.clientX-r.left-b)/V.clientWidth),j((e.clientY-r.top-b)/V.clientHeight)]};
V.addEventListener('pointerdown',e=>{if(e.button)return;e.preventDefault();V.setPointerCapture(e.pointerId);sentuh={t:Date.now(),x:e.clientX,y:e.clientY,p:letak(e)}});
V.addEventListener('pointercancel',()=>sentuh=null);V.addEventListener('contextmenu',e=>e.preventDefault());
V.addEventListener('pointerup',e=>{if(!sentuh)return;const s=sentuh,ms=Date.now()-s.t,q=letak(e);sentuh=null;const jauh=Math.hypot(e.clientX-s.x,e.clientY-s.y)>10;hpkirim(jauh||ms>500?{aksi:'geser',x:s.p[0],y:s.p[1],x2:jauh?q[0]:s.p[0],y2:jauh?q[1]:s.p[1],ms}:{aksi:'ketuk',x:s.p[0],y:s.p[1]})});
D.addEventListener('click',e=>{const b=e.target.closest('[data-hp]');if(b)hpkirim({aksi:'tombol',isi:b.dataset.hp})});
U.addEventListener('submit',async e=>{e.preventDefault();if(!U.v.value)return;await hpkirim({aksi:'ketik',isi:U.v.value});if(!I.textContent)U.v.value=''});
T.onclick=()=>T.getAttribute('aria-pressed')==='true'?henti():mulai();
const N=document.getElementById('riset'),J=document.getElementById('pesanriset');
async function suruh(u,b,k){k.disabled=true;J.textContent='Mengirim...';try{const r=await fetch(u,{method:'POST',headers:{'X-Kantor':'1'},body:b});J.textContent=await r.text();await segar()}catch{J.textContent='Belum terkirim. Coba lagi.'}k.disabled=false}
N.addEventListener('submit',e=>{e.preventDefault();suruh('/riset',N.t.value,N.k)});N.querySelectorAll('.tag').forEach(b=>b.onclick=()=>{N.t.value=b.textContent;N.t.focus()});
document.getElementById('rencana').onclick=e=>suruh('/rencana','-',e.currentTarget);
const Y=document.getElementById('klip'),X=document.getElementById('buatvideo'),Z=document.getElementById('pesanvideo');let klipkini=Y.innerHTML;
async function klip(){if(document.hidden||document.body.dataset.t!=='sosmed')return;try{const r=await fetch('/klip');if(!r.ok)return;const t=await r.text();if(t!==klipkini&&![...Y.querySelectorAll('video')].some(v=>!v.paused)){Y.innerHTML=t;klipkini=t}}catch{}}
async function pinta(b,k){k.disabled=true;Z.textContent='Mengirim...';try{const r=await fetch('/video',{method:'POST',headers:{'X-Kantor':'1'},body:b});Z.textContent=await r.text();await segar()}catch{Z.textContent='Belum terkirim. Coba lagi.'}k.disabled=false;Z.scrollIntoView({block:'nearest'})}
X.addEventListener('submit',e=>{e.preventDefault();pinta(X.v.value,X.k)});
h.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;if(b.dataset.video)pinta(b.dataset.video,b);if(b.dataset.salin){const s=getSelection(),r=document.createRange();r.selectNodeContents(document.getElementById(b.dataset.salin));s.removeAllRanges();s.addRange(r);b.textContent=document.execCommand('copy')?'Tersalin':'Tekan Cmd+C'}});
const M=document.getElementById('buatkonten'),MP=document.getElementById('pesankonten'),TT=document.getElementById('tentang');
function pilihjenis(){const r=M.querySelector('[name=j]:checked');TT.textContent=r.parentElement.title;M.v.hidden=['cerita','produk'].includes(r.value);M.p.hidden=!['drama','produk'].includes(r.value)}
M.addEventListener('change',pilihjenis);pilihjenis();
async function konten(d,b,lapor){b.disabled=true;lapor('Mengirim...');try{const r=await fetch('/konten',{method:'POST',headers:{'X-Kantor':'1'},body:JSON.stringify(d)});lapor(await r.text());await segar()}catch{lapor('Belum pasti terkirim. Lihat dulu daftar Konten harian sebelum mengulang.')}b.disabled=false}
M.addEventListener('submit',async e=>{e.preventDefault();await konten({aksi:'buat',jenis:M.querySelector('[name=j]:checked').value,topik:M.v.value,produk:M.p.hidden?'':M.p.value},M.k,t=>MP.textContent=t);if(/mulai dibuat/.test(MP.textContent))M.v.value=''});
h.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;if(b.dataset.ide&&confirm('Buat video ini?\\n\\n'+b.dataset.judul))konten({aksi:'ide',id:b.dataset.ide},b,kabar);if(b.dataset.segarkan)konten({aksi:'segarkan'},b,kabar)});
const G=document.getElementById('hasilputus');let jeda;
function kabar(t){G.textContent=t;G.hidden=false;clearTimeout(jeda);jeda=setTimeout(()=>G.hidden=true,15000)}
document.addEventListener('click',async e=>{const b=e.target.closest('button[data-putus]');if(!b)return;const p=b.dataset.putus,k=b.dataset.kode;let a='';
if(p==='setuju'){if(!confirm('Setujui '+k+'?\\n\\n'+b.dataset.tanya))return}else{a=prompt(p==='revisi'?'Apa yang perlu diubah di '+k+'?':'Alasan menolak '+k+' (boleh dikosongkan):','');if(a===null)return;if(p==='revisi'&&!a.trim())return kabar('Tulis dulu yang perlu diubah.')}
const s=[...document.querySelectorAll('button[data-kode="'+k+'"]')];s.forEach(x=>x.disabled=true);kabar('Mengirim...');
try{const r=await fetch('/putuskan',{method:'POST',headers:{'X-Kantor':'1'},body:JSON.stringify({kode:k,putusan:p,alasan:a})});kabar(await r.text())}catch{kabar('Belum pasti terkirim. Lihat statusnya dulu sebelum menekan lagi.')}
s.forEach(x=>x.disabled=false);await segar();klip()});
klip();setInterval(klip,5000);addEventListener('hashchange',klip);
chat();setInterval(chat,2000);addEventListener('hashchange',chat);document.addEventListener('visibilitychange',chat);
document.getElementById('unggah').addEventListener('submit',async e=>{e.preventDefault();const f=e.target,p=document.getElementById('pesan');p.textContent='Mengunggah...';try{const r=await fetch('/impor?pasar='+f.p.value,{method:'POST',headers:{'X-Kantor':'1'},body:await f.b.files[0].text()});p.textContent=await r.text();segar()}catch{p.textContent='Gagal mengunggah. Coba lagi.'}});"""
e = lambda x: escape(str(x))  # noqa: E731
_simpan = {"waktu": 0.0, "isi": []}


def jalankan(*a) -> str:
    try:
        return subprocess.run(a, capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


TAILSCALE = "/Applications/Tailscale.app/Contents/MacOS/Tailscale"


def pemutus(alamat: str, pintu: str) -> tuple[str, str]:
    """Orang di balik perangkat yang menekan tombol keputusan: (ID, nama). Alamat Tailscale tidak bisa dipalsukan.

    Daftarnya di kantor/penyetuju.json: {"akun": {"login tailscale": {"id": "", "nama": ""}}, "perangkat": {"ID perangkat tailscale": {"id": "", "nama": ""}}, "mac_ini": {"id": "", "nama": ""}}.
    HP kantor dan server memakai akun Tailscale yang sengaja tidak didaftarkan, karena HP itu dikendalikan agen.
    """
    try:
        d = json.loads((inti.rumah() / "penyetuju.json").read_text())
        if alamat in ("127.0.0.1", pintu):
            o = d["mac_ini"]
        else:
            w = json.loads(jalankan(TAILSCALE, "whois", "--json", alamat))
            o = d.get("perangkat", {}).get(w["Node"]["StableID"]) or d["akun"][w["UserProfile"]["LoginName"].lower()]
        return str(o["id"]), str(o["nama"])
    except (OSError, ValueError, KeyError, TypeError):
        raise inti.Salah("Perangkat ini belum terdaftar. Pakai perangkat Pemilik atau Mac kantor. Untuk menyetujui, bisa juga lewat topik Persetujuan di Telegram.") from None


def putuskan(isi: str, alamat: str, pintu: str) -> str:
    try:
        d = json.loads(isi)
        m, putusan, alasan = re.fullmatch(r"([PKC])(\d{1,9})", d["kode"]), d["putusan"], " ".join(str(d.get("alasan") or "").split())[:500]
    except (ValueError, KeyError, TypeError, AttributeError):
        raise inti.Salah("Permintaan tidak dikenali.") from None
    if not m or putusan not in ("setuju", "revisi", "tolak"):
        raise inti.Salah("Permintaan tidak dikenali.")
    id_, nama = pemutus(alamat, pintu)
    kode, nomor = m[1], int(m[2])
    return harian.putuskan(nomor, putusan, id_, nama, alasan) if kode == "C" else inti.putuskan(kode, nomor, putusan, id_, nama, alasan)


def tombol(kode: str, tanya: str, putusan=("setuju", "revisi", "tolak")) -> str:
    return '<div class="putus">' + "".join(f'<button class="p-{p}" data-putus="{p}" data-kode="{kode}" data-tanya="{e(tanya)}" aria-label="{n} {kode}">{n}</button>' for p, n in (("setuju", "Setujui"), ("revisi", "Revisi"), ("tolak", "Tolak")) if p in putusan) + "</div>"


def buat_konten(isi: str) -> str:
    """Tombol di tab Konten. Hanya membuat video untuk dinilai; memposting tetap menunggu persetujuan."""
    try:
        d = json.loads(isi)
        aksi = d["aksi"]
        if aksi == "segarkan":
            return harian.minta_ide()
        if aksi == "ide":
            return harian.pakai_ide(int(d["id"]))
        if aksi != "buat" or d["jenis"] not in harian.NAMA:
            raise ValueError
        kata = [d["jenis"]] + ([f"P{int(d['produk'])}"] if d.get("produk") and d["jenis"] in ("drama", "produk") else []) + ([] if d["jenis"] in ("cerita", "produk") else str(d.get("topik") or "").split())
    except (ValueError, KeyError, TypeError):
        raise inti.Salah("Permintaan tidak dikenali.") from None
    return harian.perintah(" ".join(kata), "dashboard")


def kartu_ide(sibuk: bool) -> str:
    ide = harian.ide()
    if not any(ide.values()):
        return f'<p class="r">{"Ide sedang disiapkan, 1-2 menit." if sibuk else "Belum ada ide. Tekan Ide baru."}</p><div class="baris"><button class="kedua" data-segarkan="1">Ide baru</button></div>'
    isi = "".join(f'<div><b>{harian.NAMA[j]}</b><p class="r s">{e(harian.TENTANG[j])}</p>' + ("".join(
        f'<div class="item"><p><b>{e(x["judul"])}</b></p>' + (f'<p class="r s">{e(x["isi"])}</p>' if x["isi"] else "") + f'<button class="kedua" data-ide="{x["id"]}" data-judul="{e(x["judul"])}" aria-label="Buat video: {e(x["judul"])}">Buat video</button></div>' for x in ide[j])
        or '<p class="r s">Ide berikutnya sedang disiapkan.</p>') + "</div>" for j in harian.IDE_JENIS)
    return f'<div class="ide">{isi}</div><div class="baris"><button class="kedua" data-segarkan="1"{" disabled" if sibuk else ""}>{"Ide sedang disiapkan" if sibuk else "Ganti semua ide"}</button></div>'


def tanya_c(h: dict, atp: dict) -> str:
    ke = posting.tujuan(atp, h) if atp["nyala"] else []
    if not ke:
        return "Video dan captionnya disiapkan untuk diposting orang."
    nama = ["Instagram dan Facebook" if a == "instagram" and atp.get("facebook", {}).get("nyala") else posting.NAMA[a] for a in ke]
    return f"HP langsung mempostingnya ke {', '.join(nama)}. Pastikan videonya sudah ditonton."


def kunci_terisi() -> set[str]:
    """Hanya nama kunci yang terisi; nilainya tidak pernah dibawa keluar dari fungsi ini."""
    try:
        baris = (inti.rumah().parent / ".env").read_text().splitlines()
    except OSError:
        return set()
    return {b.split("=", 1)[0] for b in baris if "=" in b and not b.startswith("#") and b.split("=", 1)[1].strip()}


def kesehatan() -> list[tuple[str, str, str]]:
    """[(nama, ok|awas|gagal, keterangan)]"""
    if time.time() - _simpan["waktu"] < 9:
        return _simpan["isi"]
    layanan = [b.split("\t") for b in jalankan("/bin/launchctl", "list").splitlines()]
    bot = any(len(b) == 3 and b[2].startswith("ai.hermes.gateway") and b[0].isdigit() for b in layanan)
    with inti.buka() as db:
        sibuk = db.execute("SELECT 1 FROM pekerjaan WHERE status='jalan' AND diubah>?", (time.time() - 1200,)).fetchone()
        macet = db.execute("SELECT COUNT(*) FROM pekerjaan WHERE status='perlu_dicek'").fetchone()[0]
    try:
        segar = time.time() - (inti.rumah() / "denyut").stat().st_mtime < 60
    except OSError:
        segar = False
    k, h = kunci_terisi(), hp.status()
    tidur = re.search(r"^\s*sleep\s+(\d+)", jalankan("/usr/bin/pmset", "-g", "custom"), re.M)
    n = sum(x in k for x in ("NVIDIA_API_KEY", "NVIDIA_API_KEY_2"))
    g = sum(x in k for x in ("GEMINI_API_KEY", "GEMINI_API_KEY_2"))
    isi = [("Bot Telegram", "ok" if bot else "gagal", "layanan berjalan" if bot else "layanan mati"),
           ("Pekerja kantor", "ok" if bot and (segar or sibuk) else "gagal", "sedang mengerjakan tugas" if sibuk else "siap" if segar else "tidak berdenyut"),
           ("HP Samsung", "ok" if h["tersambung"] else "gagal", f"{h.get('model')}, baterai {h.get('baterai')}%" if h["tersambung"] else h["keterangan"]),
           ("NVIDIA (utama, pemeriksa)", "ok" if n else "gagal", f"{n} kunci terisi"), ("Gemini (penulis)", "ok" if g else "awas", f"{g} kunci terisi"),
           ("Pembuat video", *video.keadaan()),
           ("Mac tidak tidur", "ok" if tidur and tidur[1] == "0" else "awas", "selalu hidup" if tidur and tidur[1] == "0" else "Mac masih bisa tidur"),
           ("Antrean", "gagal" if macet else "ok", f"{macet} pekerjaan perlu dicek" if macet else "tidak ada masalah")]
    try:
        cek = json.loads((inti.rumah() / "akun.json").read_text())
        jam = time.strftime("%d/%m %H:%M", time.localtime(cek["waktu"]))
        for nama, d in cek["akun"].items():
            isi.append((nama, "ok" if d.get("masuk") else "awas", f"{'sudah login' if d.get('masuk') else 'belum login' if d.get('masuk') is False else 'gagal dicek'}, dicek {jam}"))
    except (OSError, ValueError, KeyError):
        isi.append(("Akun di Chrome kantor", "awas", "belum dicek"))
    _simpan.update(waktu=time.time(), isi=isi)
    return isi


def tautan(u, teks):
    return f'<a href="{e(u)}" rel="noreferrer noopener" target="_blank">{e(teks)}</a>' if urlsplit(u or "").scheme == "https" else e(teks)


def tabel(kepala, baris, kosong):
    if not baris:
        return f'<p class="r">{kosong}</p>'
    return ('<div class="w"><table><tr>' + "".join(f"<th>{e(h)}</th>" for h in kepala) + "</tr>" +
            "".join("<tr>" + "".join(f"<td>{s}</td>" for s in b) + "</tr>" for b in baris) + "</table></div>")


def logo(pasar, kelas="ps") -> str:
    return f'<svg class="{kelas} {pasar}" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="{LOGO[pasar]}"/></svg>' if pasar in LOGO else ""


def kartu(tab, judul, isi, ket="") -> str:
    return f'<section class="k" data-p="{tab}"><div class="kh"><h2>{judul}</h2><span class="r s">{ket}</span></div>{isi}</section>'


def lalu(waktu: str) -> str:
    m = max(0, int(time.time() - datetime.fromisoformat(waktu).timestamp()) // 60)
    return "baru saja" if m < 1 else f"{m} menit lalu" if m < 60 else f"{m // 60} jam lalu" if m < 1440 else f"{m // 1440} hari lalu"


def kartu_perbaikan() -> str:
    baris = "".join(f'<details><summary><b>F{x["id"]}</b> {e(x["judul"])} <span class="r s">{e(perbaikan.NAMA[x["status"]])}</span></summary>'
                    + (f'<p>{e(x["ringkas"])}</p>' if x["ringkas"] else "") + (f'<pre>{e(b)}</pre>' if (b := perbaikan.beda(x["id"])) else "") + "</details>" for x in perbaikan.daftar())
    return f'<p class="st {"ok" if perbaikan.aktif() else "awas"}">Laporan eror {"nyala" if perbaikan.aktif() else "mati"}</p>' + (baris or '<p class="r">Belum ada eror yang dilaporkan.</p>')


def kartu_hp() -> str:
    h = hp.status()
    ok, n = h["tersambung"], int(h.get("baterai") or 0)
    warna = "var(--a)" if n > 20 else "var(--m)"
    gambar = (f'<svg viewBox="0 0 132 268" role="img" aria-label="HP Samsung, {"baterai " + str(n) + " persen" if ok else "tidak tersambung"}"><rect x="2" y="2" width="128" height="264" rx="14" fill="#1f2b26" stroke="var(--r)" stroke-width="2"/>'
              f'<rect x="8" y="9" width="116" height="250" rx="8" fill="var(--b)"/><circle cx="66" cy="19" r="3.5" fill="#1f2b26"/>'
              + (f'<rect x="8" y="{259 - 2 * n}" width="116" height="{2 * n}" rx="8" fill="{warna}" opacity=".22"/>' if ok else "")
              + f'<text x="66" y="145" text-anchor="middle" fill="var(--t)" font-size="{30 if ok else 16}" font-weight="700">{f"{n}%" if ok else "Terputus"}</text></svg>')
    baris = [("Status", f'<span class="st {"ok" if ok else "gagal"}">{e(h["keterangan"])}</span>')]
    if h.get("model"):
        baris += [("HP", "Samsung Galaxy S22 Ultra" if h["model"] == "SM-S908E" else e(h["model"])), ("Android", e(h.get("android", "belum ada data")))]
    if ok:
        baris += [("Baterai", f"{n}%, {'sedang mengisi' if h.get('mengisi') else 'tidak mengisi'}"), ("Suhu baterai", f"{h['suhu']:g} °C".replace(".", ",") if h.get("suhu") else "belum ada data")]
    pk = hp.pemakaian()
    baris.append(("Pemakaian", f'<span class="st {"awas" if pk["aktif"] else "ok"}">{e(pk["siapa"])}</span> · {e(pk["proses"])}'))
    if h.get("waktu"):
        baris.append(("Terakhir dicek", time.strftime("%H.%M.%S", time.localtime(h["waktu"]))))
    return f'<div class="hpk">{gambar}<dl>{"".join(f"<dt>{a}</dt><dd>{b}</dd>" for a, b in baris)}</dl></div>'



def kartu_pakai_hp() -> str:
    pk = hp.pemakaian()
    aktif = pk["aktif"]
    durasi = f"{max(0, int(time.time() - pk['mulai']))} detik" if aktif and pk.get("mulai") else "-"
    izin = hp_agen.boleh()
    atp = posting.setelan()
    nyala_pos = [posting.NAMA.get(k, k) for k, v in atp.items() if isinstance(v, dict) and v.get("nyala")]
    baris = [
        ("Status HP", f'<span class="st {"awas" if aktif else "ok"}">{"Sedang dipakai" if aktif else "Kosong · Siap dipakai"}</span>'),
        ("Pemakai aktif", f'<b>{e(pk["siapa"])}</b>'),
        ("Proses berjalan", e(pk["proses"])),
        ("Durasi aktif", e(durasi)),
        ("Akses agen HP", f'<span class="st {"ok" if izin else "gagal"}">{"Nyala" if izin else "Dimatikan (/hp agen nyala)"}</span>'),
        ("Posting otomatis", e(", ".join(nyala_pos)) if nyala_pos else "Semua mati"),
    ]
    return "<dl>" + "".join(f"<dt>{a}</dt><dd>{b}</dd>" for a, b in baris) + "</dl>"


def antrean_hp(b: dict, pos: dict) -> str:
    baris = []
    pk = hp.pemakaian()
    if pk["aktif"]:
        dur = f"{max(0, int(time.time() - pk['mulai']))} dtk" if pk.get("mulai") else "sekarang"
        baris.append(["Aktif", e(pk["siapa"]), e(pk["proses"]), '<span class="st awas">Sedang berjalan</span>', e(dur)])
    for j in b.get("pekerjaan", []):
        if j.get("jenis") in ("pilih_produk", "posting") and j.get("status") in ("jalan", "antri"):
            pemakai = "Agen Riset (Shopee HP)" if j["jenis"] == "pilih_produk" else "Pekerja Posting"
            st = '<span class="st awas">Sedang berjalan</span>' if j["status"] == "jalan" else '<span class="st">Mengantre</span>'
            baris.append([e(j.get("kunci", "")), pemakai, e(j.get("jenis", "")), st, f"coba {j.get('coba', 0)}"])
    for cid, d in pos.items():
        for app, x in d.items():
            if x.get("status") in ("jalan", "antri"):
                st = '<span class="st awas">Sedang berjalan</span>' if x["status"] == "jalan" else '<span class="st">Mengantre</span>'
                baris.append([f"C{cid}", "Pekerja Posting", f"Posting ke {e(posting.NAMA.get(app, app))}", st, e(x.get("keterangan") or "-")])
    return tabel(["Tugas", "Pemakai", "Proses", "Status", "Info"], baris, "Tidak ada antrean. HP Samsung sedang kosong dan siap dipakai.")

def rapi(t):
    return re.sub(r"\*\*([^*\n]+)\*\*", r"<b>\1</b>", e(t))


def isi_laporan(r) -> str:
    waktu = time.strftime("%d/%m/%Y %H.%M", time.localtime(r["waktu"]))
    if r["status"] == "menunggu":
        return f'<p class="st awas">Sedang dikerjakan: {e(r["topik"])}</p>'
    if r["status"] == "gagal":
        return f'<p class="st gagal">{e(r["topik"])}: {e(r["catatan"])}</p>'
    s = r["sumber"]
    isi = re.sub(r"\[(\d+)\]", lambda m: tautan(s[int(m[1]) - 1]["url"], f"[{m[1]}]") if 0 < int(m[1]) <= len(s) else m[0], rapi(r["isi"]))
    return (f'<p class="r s">{waktu}</p>' + (f'<p class="awas">{e(r["catatan"])}</p>' if r["catatan"] else "") + f'<pre class="lap">{isi}</pre>'
            + ("<h3>Sumber</h3>" + "".join(f'<div class="item">[{i}] {tautan(x["url"], x["judul"])} <span class="r s">{e(urlsplit(x["url"]).hostname)}</span></div>' for i, x in enumerate(s, 1)) if s else ""))


def laporan(jenis, kosong) -> str:
    d = riset.daftar(jenis)
    if not d:
        return f'<p class="r">{kosong}</p>'
    # Yang terbaru dan sudah selesai selalu terbuka; sisanya dilipat.
    atas = [r for r in d if r["status"] != "selesai"][:1] if d[0]["status"] != "selesai" else []
    utama = next((r for r in d if r["status"] == "selesai"), None)
    lama = [r for r in d if r["status"] == "selesai" and r is not utama]
    return ("".join(isi_laporan(r) for r in atas) + (f'<h3>{e(utama["topik"])}</h3>{isi_laporan(utama)}' if utama else "")
            + "".join(f'<details id="r{r["id"]}"><summary>{e(r["topik"])} <span class="r s">{time.strftime("%d/%m", time.localtime(r["waktu"]))}</span></summary>{isi_laporan(r)}</details>' for r in lama))


def isi_chat() -> str:
    return "".join(
        f'<div class="g {"orang" if p["peran"] == "orang" else "gagal" if p["status"] == "gagal" else ""}"{" data-tunggu" if p["status"] == "menunggu" else ""}>'
        + ("Hermes sedang menjawab…" if p["status"] == "menunggu" else rapi(p["isi"]) + f'<time>{time.strftime("%d/%m %H.%M", time.localtime(p["waktu"]))}</time>') + "</div>"
        for p in obrolan.daftar()) or '<p class="r">Tanyakan apa saja tentang kantor, misalnya: "Apa yang perlu saya kerjakan hari ini?" atau kirim link produk untuk dicatat.</p>'


def isi_klip() -> str:
    """Terpisah dari bagian yang diperbarui tiap 10 detik, supaya video yang diputar tidak terhenti."""
    atp = posting.setelan()

    def satu(kode, alamat, judul, ket, bawah=""):
        return f'<div><video controls preload="metadata" playsinline aria-label="{e(judul)}" src="{alamat}"></video><p><b>{kode}</b> {e(judul)}</p><p class="r s">{ket}</p><p class="s"><a href="{alamat}" download="{kode}.mp4">Unduh video</a></p>{bawah}</div>'
    isi = [satu(f"C{h['id']}", f"/harian/C{h['id']}.mp4", harian.sebut(h), f"{harian.NAMA[h['jenis']]} · {harian.STATUS[h['status']]}", tombol(f"C{h['id']}", tanya_c(h, atp)) if h["status"] == "menunggu" else "") for h in harian.daftar() if h["status"] in ("menunggu", "disetujui", "tayang") and harian.berkas(h["id"]).is_file()] + \
          [satu(f"V{v['id']}", f"/klip/V{v['id']}.mp4", v["judul"], (f"Untuk K{v['konten_id']} · " if v["konten_id"] else "") + e(v["adegan"])) for v in video.daftar() if v["status"] == "selesai" and video.berkas(v["id"]).is_file()]
    return f'<div class="galeri">{"".join(isi)}</div>' if isi else '<p class="r">Belum ada video. Video yang selesai dibuat tampil di sini dan di Telegram.</p>'


STATUS_POSTING = {"antri": "antre", "jalan": "sedang diposting", "ditekan": "sudah ditekan, belum dipastikan", "tayang": "tayang", "gagal": "gagal"}


def hasil_posting() -> dict[int, dict[str, dict]]:
    with inti.buka() as db:
        keluar: dict[int, dict[str, dict]] = {}
        for x in db.execute("SELECT harian_id,app,status,keterangan,waktu FROM posting ORDER BY waktu"):
            keluar.setdefault(x["harian_id"], {})[x["app"]] = dict(x)
    return keluar


def hidup() -> str:
    b, k, sehat = inti.papan(), inti.kinerja(), kesehatan()
    st = {n: s for n, s, _ in sehat}
    bot, kerja = st["Bot Telegram"] == "ok", st["Pekerja kantor"] == "ok"
    tulis = [j for j in b["pekerjaan"] if j["jenis"] == "konten"]
    jalan = [j["kunci"].split(":")[1] for j in tulis if j["status"] == "jalan"]
    antri = [j["kunci"].split(":")[1] for j in tulis if j["status"] == "antri"]
    P = {s: [p for p in b["produk"] if p["status"] == s] for s in ("baru", "menunggu", "disetujui")}
    K = {s: [c for c in b["konten"] if c["status"] == s] for s in ("ditahan", "menunggu", "disetujui", "tayang")}
    hr = harian.daftar(1000)
    H = {s: [h for h in hr if h["status"] == s] for s in ("menulis", "video", "ditahan", "menunggu", "disetujui", "tayang")}
    pos, atp = hasil_posting(), posting.setelan()
    app_nama = lambda h, a: "Instagram (ikut ke Facebook)" if a == "instagram" and not harian.jualan(h) and atp.get("facebook", {}).get("nyala") else posting.NAMA.get(a, a)
    pesanan = sum(t["pesanan"] for t in k["total"])
    mati = ("gagal", "berhenti")
    agen = [("Koordinator", *(("ok", "siap") if bot else mati), "Menjawab di topik General"),
            ("Riset", *(("ok", "siap") if bot else mati), f"{len(P['baru'])} produk belum diajukan"),
            ("Konten", *(mati if not kerja else ("awas", "mengerjakan " + ", ".join(jalan + [f"C{h['id']}" for h in H["menulis"] + H["video"]])) if jalan or H["menulis"] or H["video"] else ("ok", "siap")), f"{len(antri)} dalam antrean"),
            ("Pemeriksa", *(mati if not kerja else ("ok", "siap")), f"{len(K['ditahan']) + len(H['ditahan'])} konten ditahan"),
            ("Analis", *(("ok", "siap") if bot else mati), f"{pesanan} pesanan tercatat")]
    tim = "".join(f'<div><b>{n}</b><p class="st {c}">{e(s)}</p><p class="r s">{e(d)}</p></div>' for n, c, s, d in agen)

    def kp(p):
        n = p["skor"]["nilai"]
        return f'<div class="item"><b>P{p["id"]}</b> {tautan(p["url"], p["nama"])}<p class="r s">{logo(p["marketplace"])}{inti.NAMA_PASAR[p["marketplace"]]} · {"skor belum ada" if n is None else f"skor {n}"}</p></div>'

    def kk(c):
        return f'<div class="item"><b>K{c["id"]}</b> {tautan(c["url_post"], c["hook"])}<p class="r s">{logo(c["marketplace"])}{e(c["nama"])} · versi {c["versi"]}</p></div>'

    def kh(h, kelas="item"):
        return f'<div class="{kelas}"><b>C{h["id"]}</b> {tautan(h["url_post"], harian.sebut(h))}<p class="r s">{harian.NAMA[h["jenis"]]}</p></div>'
    ditulis = [p for p in P["disetujui"] if f"P{p['id']}" in jalan + antri]
    kolom = [("Riset", [kp(p) for p in P["baru"]]), ("Produk menunggu", [kp(p) for p in P["menunggu"]]), ("Sedang dibuat", [kp(p) for p in ditulis] + [kh(h) for h in H["menulis"] + H["video"]]),
             ("Konten menunggu", [kk(c) for c in K["menunggu"]] + [kk(c).replace('class="item"', 'class="item awas"', 1) for c in K["ditahan"]] + [kh(h) for h in H["menunggu"]] + [kh(h, "item awas") for h in H["ditahan"]]),
             ("Siap diposting", [kk(c) for c in K["disetujui"]] + [kh(h) for h in H["disetujui"]]), ("Tayang", [kk(c) for c in K["tayang"]] + [kh(h) for h in H["tayang"]])]
    alur = "".join(f'<div><h3>{n}</h3><p class="jml">{len(i)}</p>{"".join(i[:8])}{f"<p class=r>dan {len(i) - 8} lagi</p>" if len(i) > 8 else ""}</div>' for n, i in kolom)
    tunggu = [[f"P{p['id']}", tautan(p["url"], p["nama"]), tombol(f"P{p['id']}", "Agen Konten langsung menulis konten untuk produk ini.", ("setuju", "tolak"))] for p in P["menunggu"]] + \
             [[f"K{c['id']}", e(c["hook"]), tombol(f"K{c['id']}", "Naskahnya masuk ke daftar siap diposting.")] for c in K["menunggu"]] + \
             [[f"K{c['id']}", e(c["hook"]) + ' <span class="awas">ditahan pemeriksa</span>', tombol(f"K{c['id']}", "", ("revisi", "tolak"))] for c in K["ditahan"]]
    isi_konten = "".join(
        f'<details id="k{c["id"]}"><summary><b>K{c["id"]}</b> {e(c["hook"])} <span class="r s">{e(c["nama"])} · versi {c["versi"]} · {e(c["status"])}</span></summary>'
        f'<h3>Naskah</h3><pre>{e(c["naskah"])}</pre><h3>Caption</h3><pre>{e(c["caption"])}</pre><h3>Gambar</h3><p>{e(", ".join(json.loads(c["gambar"])))}</p>'
        + (f'<h3>Masalah dari pemeriksa</h3><pre>{e(c["catatan_internal"])}</pre>' if c["catatan_internal"] else "") + f'<p class="r s">Ditulis {e(c["model"])}</p></details>'
        for c in b["konten"]) or '<p class="r">Belum ada konten. Konten ditulis setelah produk disetujui.</p>'
    tunggu += [[f"C{h['id']}", e(harian.sebut(h)) + (' <span class="awas">ditahan pemeriksa</span>' if h["status"] == "ditahan" else ' <a class="s" href="#sosmed">Tonton videonya</a>'), tombol(f"C{h['id']}", tanya_c(h, atp), ("setuju", "revisi", "tolak") if h["status"] == "menunggu" else ("revisi", "tolak"))] for h in H["menunggu"] + H["ditahan"]]
    wh = {"menunggu": "awas", "ditahan": "gagal", "menulis": "awas", "video": "awas", "disetujui": "ok", "tayang": "ok"}
    isi_harian = "".join(
        f'<details id="h{h["id"]}"><summary><b>C{h["id"]}</b> {tautan(h["url_post"], harian.sebut(h))} <span class="r s">{harian.NAMA[h["jenis"]]}{" bagian " + str(h["bagian"]) if h["bagian"] else ""} · {e(h["dibuat"][:10])}</span> <span class="st {wh.get(h["status"], "r")}">{harian.STATUS[h["status"]]}</span></summary>'
        + (f'<p class="r">{e(h["keterangan"])}</p>' if h["keterangan"] else "") + f'<h3>Narasi</h3><pre>{e(chr(10).join(a["narasi"] for a in json.loads(h["adegan"])))}</pre><h3>Caption</h3><pre id="hc{h["id"]}">{e(h["caption"])}</pre><div class="baris"><button class="kedua" data-salin="hc{h["id"]}">Salin caption</button></div>'
        + ("<h3>Fakta dan sumbernya</h3>" + "".join(f'<div class="item">{e(f["isi"])} {tautan(f["url"], urlsplit(f["url"]).hostname)}</div>' for f in json.loads(h["fakta"])) if h["fakta"] != "[]" else "")
        + (f'<h3>Masalah dari pemeriksa</h3><pre>{e(h["catatan_internal"])}</pre>' if h["catatan_internal"] else "") + (f'<p class="r s">Ditulis {e(h["model"])}</p>' if h["model"] else "") + "</details>"
        for h in hr[:40]) or '<p class="r">Belum ada. Konten pertama dibuat sesuai jadwal, atau kirim /harian ilmu di Telegram.</p>'
    minggu = tabel(["Hari", "Jenis"], [[inti.HARI[t.weekday()] + (" (hari ini)" if not i else ""), harian.nama_rencana(harian.rencana(t))] for i, t in enumerate(harian.tujuh_hari())], "")
    layanan = "".join(f'<div class="item"><span class="st {s}">{e(n)}</span><span class="r"> · {e(d)}</span></div>' for n, s, d in sehat)
    bermasalah = [[e(j["kunci"]), e(j["status"].replace("_", " ")), j["coba"], e(j["galat"])] for j in b["pekerjaan"]]
    # ----- ringkasan -----
    sibuk = [f'<div class="item st awas">Agen Konten menulis untuk {e(x)}</div>' for x in jalan] + [f'<div class="item st">Antre ditulis: {e(x)}</div>' for x in antri] + \
            [f'<div class="item st awas">{"Menulis" if h["status"] == "menulis" else "Membuat video"} C{h["id"]}</div>' for h in H["menulis"] + H["video"]] + \
            [f'<div class="item st awas">HP memposting C{i} ke {posting.NAMA.get(a, a)}</div>' for i, d in pos.items() for a, x in d.items() if x["status"] == "jalan"]
    catatan = [(p["dibuat"], "riset", f"<b>P{p['id']} dicatat</b> · {e(p['nama'])}") for p in b["produk"]] + \
              [(c["dibuat"], "konten", f"<b>K{c['id']} ditulis</b> · {e(c['hook'])}") for c in b["konten"]] + \
              [(h["dibuat"], "konten", f"<b>C{h['id']} dibuat</b> · {e(harian.sebut(h))}") for h in hr] + \
              [(x["waktu"], "HP", f"<b>C{i} {posting.NAMA.get(a, a)}</b> · {e(STATUS_POSTING.get(x['status'], x['status']))}") for i, d in pos.items() for a, x in d.items()] + \
              [(d["waktu"], e(d["oleh_nama"]), f"<b>{e(d['kunci'])} {e(d['putusan'])}</b>" + (f" · {e(d['alasan'])}" if d["alasan"] else "")) for d in b["keputusan"]]
    catatan.sort(key=lambda x: datetime.fromisoformat(x[0]), reverse=True)
    kegiatan = "".join(f'<div class="item"><span class="tag">{o}</span> {i} <span class="r s">{lalu(w)}</span></div>' for w, o, i in catatan[:5]) or '<p class="r">Belum ada aktivitas. Kirim link produk di topik Riset Produk untuk memulai.</p>'
    sehari = lambda daftar, kolom: sum(time.time() - datetime.fromisoformat(x[kolom]).timestamp() < 86400 for x in daftar)
    angka = "".join(f"<div><h3>{n}</h3><b>{v}</b><p class='r s'>{d}</p></div>" for n, v, d in [
        ("Produk masuk", sehari(b["produk"], "dibuat"), "24 jam terakhir"), ("Konten dibuat", sehari(b["konten"], "dibuat") + sehari(hr, "dibuat"), "24 jam terakhir"),
        ("Keputusan", sehari(b["keputusan"], "waktu"), "24 jam terakhir"), ("Siap diposting", len(K["disetujui"]) + len(H["disetujui"]), "saat ini"),
        ("Tayang", len(K["tayang"]) + len(H["tayang"]), "total"), ("Komisi", inti.rp(sum(t["komisi"] for t in k["total"])), f"{pesanan} pesanan, total")])
    perlu = [f'<div class="item st {s}">{e(n)}: {e(d)}</div>' for n, s, d in sehat if s != "ok"]
    keputusan = tabel(["Kode", "Isi", "Keputusan"], tunggu, "Tidak ada yang menunggu.")
    riwayat = tabel(["Kode", "Putusan", "Oleh", "Waktu"], [[e(d["kunci"]), e(d["putusan"]) + (f'<p class="r s">{e(d["alasan"])}</p>' if d["alasan"] else ""), e(d["oleh_nama"]), e(d["waktu"][:16].replace("T", " "))] for d in b["keputusan"][:10]], "Belum ada keputusan.")
    produk = tabel(["Kode", "Produk", "Harga", "Komisi", "Skor", "Status"], [[f"P{p['id']}", logo(p["marketplace"]) + tautan(p["url"], p["nama"]), inti.rp(p["harga"]), "belum ada data" if p["komisi_persen"] is None else f"{p['komisi_persen']:g}%", "belum ada" if p["skor"]["nilai"] is None else p["skor"]["nilai"], e(p["status"])] for p in b["produk"]],
                   "Belum ada produk. Kirim link produk beserta harga, komisi, dan faktanya di topik Riset Produk.")
    komisi = tabel(["Marketplace", "Status", "Pesanan", "Komisi"], [[logo(t["marketplace"]) + inti.NAMA_PASAR[t["marketplace"]], e(t["status"]), t["pesanan"], inti.rp(t["komisi"])] for t in k["total"]], "Belum ada komisi tercatat.")
    hasil = tabel(["Konten", "Produk", "Pesanan", "Komisi"], [[c["kode"], logo(c["marketplace"]) + e(c["nama"]), c["pesanan"], inti.rp(c["komisi"])] for c in k["per_konten"]], "Belum ada konten yang tayang.")
    st, sp = inti.setelan(), shopee.keadaan()
    warna = {"selesai": "ok", "gagal": "gagal", "terlewat": "awas", "sedang berjalan": "awas", "dimatikan": "awas"}
    jadwal = tabel(["Jam", "Tugas", "Status"], [[f"{j:02d}.00", f"<b>{e(n)}</b><p class='r s'>{e(d)}</p>", f'<span class="st {warna.get(s, "r")}">{e(s)}</span>'] for j, n, d, s in inti.jadwal_hari_ini(datetime.now())], "")
    ide = tabel(["Ide", "Kata kunci", "Alasan", "Tanggal"], [[f"<b>{e(u['nama'])}</b><p class='r s'>{e(u['ide_video'])}</p>", e(u["kata_kunci"]), e(u["alasan"]), e(u["dibuat"][:10])] for u in inti.usulan_terbaru()], "Belum ada ide. Agen Riset mengirimnya tiap hari sesuai jadwal.")
    corong = "".join(f"<div><h3>{n}</h3><b>{v}</b><p class='r s'>{d}</p></div>" for n, v, d in [
        ("Produk dicatat", len(b["produk"]), "bahan awal"), ("Produk disetujui", len(P["disetujui"]), "boleh dibuat konten"), ("Konten dibuat", len(b["konten"]) + len(hr), "semua versi"),
        ("Konten tayang", len(K["tayang"]) + len(H["tayang"]), "sudah diposting"), ("Pesanan", pesanan, "tercatat"), ("Komisi", inti.rp(sum(t["komisi"] for t in k["total"])), "tercatat")])
    pasar = []
    for x, n in inti.NAMA_PASAR.items():
        j, u = sum(t["pesanan"] for t in k["total"] if t["marketplace"] == x), sum(t["komisi"] for t in k["total"] if t["marketplace"] == x)
        pasar.append([logo(x) + n, sum(p["marketplace"] == x for p in b["produk"]), sum(c["marketplace"] == x for c in K["tayang"]) + sum(h["marketplace"] == x for h in H["tayang"]), j, inti.rp(u), inti.rp(u // j) if j else "belum ada data"])

    def cara(h):
        ke = posting.tujuan(atp, h) if atp["nyala"] else []
        return f"HP mempostingnya ke {' dan '.join(app_nama(h, a) for a in ke)}. Hasilnya ada di kartu Posting lewat HP." if ke else f"Posting otomatis tidak menyala untuk konten ini. Unduh videonya di bawah, posting, lalu kirim /tayang C{h['id']} link di Telegram."
    siap = "".join(
        f'<details id="s{c["id"]}"><summary><b>K{c["id"]}</b> {e(c["hook"])} <span class="r s">{logo(c["marketplace"])}{e(c["nama"])}</span></summary>'
        f'<h3>Caption</h3><pre id="cp{c["id"]}">{e(c["caption"])}</pre><h3>Naskah</h3><pre>{e(c["naskah"])}</pre>'
        f'<div class="baris"><button class="kedua" data-salin="cp{c["id"]}">Salin caption</button><button class="kedua" data-video="K{c["id"]}">Buat klip suasana</button></div>'
        f'<p class="r s">Setelah posting, kirim /tayang K{c["id"]} link di Telegram.</p></details>' for c in K["disetujui"]) + "".join(
        f'<details id="sc{h["id"]}"><summary><b>C{h["id"]}</b> {e(harian.sebut(h))} <span class="r s">{harian.NAMA[h["jenis"]]}</span></summary><h3>Caption</h3><pre id="cs{h["id"]}">{e(h["caption"])}</pre>'
        f'<div class="baris"><button class="kedua" data-salin="cs{h["id"]}">Salin caption</button></div><p class="r s">{cara(h)}</p></details>' for h in H["disetujui"]) or '<p class="r">Belum ada. Konten yang disetujui di Telegram muncul di sini, lengkap dengan caption dan naskahnya.</p>'
    wp = {"tayang": "ok", "gagal": "gagal"}
    lewat_hp = tabel(["Kode", "Aplikasi", "Hasil", "Waktu"], [[f"C{h['id']}", app_nama(h, a), f'<span class="st {wp.get(x["status"], "awas")}">{e(STATUS_POSTING.get(x["status"], x["status"]))}</span>' + (f'<p class="r s">{e(x["keterangan"])}</p>' if x["keterangan"] else ""), lalu(x["waktu"])] for h in hr for a, x in pos.get(h["id"], {}).items()], "Belum ada. Setelah /setuju, hasil tiap aplikasi tampil di sini.")
    fb = atp.get("facebook", {})
    aturan = tabel(["Jenis", "Diposting ke", "Oleh"], [
        ["Produk dan drama dengan produk (kode C)", "Facebook, dengan link komisi" if fb.get("nyala") else "Facebook sedang mati", "HP, setelah /setuju"],
        ["Drama, FYI, dan konten lain tanpa produk (kode C)", " dan ".join(app_nama({"jenis": "ilmu"}, a) for a in atp["akun"]) or "belum ada akun", "HP, setelah /setuju"],
        ["Rekaman sendiri (kode K)", "pilihan Anda", "orang, lalu /tayang"]], "")
    kv = {"selesai": "ok", "gagal": "gagal", "jalan": "awas", "menulis": "awas", "antri": "awas"}
    proses = tabel(["Kode", "Video", "Status"], [[f"V{v['id']}", e(v["judul"] or v["arahan"] or f"untuk K{v['konten_id']}") + f'<p class="r s">diminta {e(v["oleh_nama"])}</p>' + (f'<p class="r s">{e(v["galat"])}</p>' if v["galat"] else ""),
                    f'<span class="st {kv.get(v["status"], "r")}">{e(video.NAMA[v["status"]])}</span>' + (f'<p class="r s">{e(v["maju"])}</p>' if v["maju"] and v["status"] in ("antri", "jalan") else f'<p class="r s">{v["lama"] / 60:.0f} menit</p>' if v["lama"] else "")] for v in video.daftar(8)], "Belum ada permintaan video.")
    mv = video.keadaan()
    return (f'<div data-tunggu="{len(tunggu)}">'
            + kartu("ringkas", "Sedang bekerja di kantor", f'<div class="dua"><div><h3>Aktif saat ini</h3>{"".join(sibuk) or "<p class=r>Tidak ada yang sedang dikerjakan.</p>"}</div><div><h3>Aktivitas terbaru</h3>{kegiatan}</div></div>',
                    "Kantor bekerja" if jalan or H["menulis"] or H["video"] else "Kantor siap" if bot and kerja else "Kantor berhenti")
            + kartu("ringkas", "Status kantor", f'<div class="angka">{angka}</div>')
            + kartu("ringkas", "Menunggu keputusan Anda", keputusan, "Di sini atau di topik Persetujuan")
            + kartu("ringkas", "Jadwal hari ini", jadwal, "Ubah di Telegram dengan /atur")
            + kartu("ringkas", "Perlu perhatian", "".join(perlu) or '<p class="st ok">Semua sistem berjalan baik.</p>')
            + kartu("tim", "Tim agen", f'<div class="tim">{tim}</div>', "Lima agen, satu bot Telegram")
            + kartu("tim", "Alur kerja", f'<div class="alur" tabindex="0" role="region" aria-label="Alur kerja">{alur}</div>')
            + kartu("hp", "HP Samsung", kartu_hp())
            + kartu("hp", "Terakhir dilakukan kantor di HP", tabel(["Kegiatan", "Waktu"], [[e(x["isi"]), lalu(x["waktu"])] for x in hp.kejadian()], "Belum ada. Di Telegram, /buka P1 membuka produk dan /caption K1 menampilkan caption di HP."))
            + kartu("hp_pakai", "Pemakaian HP Samsung saat ini", kartu_pakai_hp(), "Diperbarui otomatis secara langsung")
            + kartu("hp_pakai", "Antrean tugas yang memakai HP", antrean_hp(b, pos), "Urutan giliran HP: satu pemakai pada satu waktu")
            + kartu("hp_pakai", "Riwayat penggunaan HP terakhir", tabel(["Kegiatan", "Waktu"], [[e(x["isi"]), lalu(x["waktu"])] for x in hp.kejadian()], "Belum ada kegiatan HP tercatat."))
            + kartu("riset", "Hasil riset pasar", laporan("pasar", "Belum ada riset. Isi topik di atas, lalu tekan Riset sekarang."), "Dari pencarian web, dengan sumber")
            + kartu("riset", "Rencana marketing", laporan("marketing", "Belum ada rencana. Tekan Buat rencana 7 hari."), "Dari data kantor")
            + kartu("riset", "Dari produk sampai komisi", f'<div class="angka">{corong}</div>')
            + kartu("riset", "Per marketplace", tabel(["Marketplace", "Produk", "Tayang", "Pesanan", "Komisi", "Per pesanan"], pasar, ""))
            + kartu("riset", "Ide produk dari Agen Riset", ide, "Ide untuk dicari, bukan data penjualan")
            + kartu("produk", "Produk", produk, f"{len(b['produk'])} produk") + kartu("produk", "Keputusan terakhir", riwayat)
            + kartu("konten", "Ide siap pakai", kartu_ide(any(j["jenis"] == "ide_konten" and j["status"] in ("antri", "jalan") for j in b["pekerjaan"])), "Tekan Buat video pada ide yang disukai. Diganti tiap Senin")
            + kartu("konten", "Konten harian", isi_harian, "Klik judul untuk membaca narasi, caption, dan sumbernya. Videonya ada di tab Sosial media")
            + kartu("konten", "Tujuh hari ke depan", minggu, "Satu video per hari, jenisnya berganti otomatis")
            + kartu("konten", "Isi konten", isi_konten, "Klik judul untuk membaca naskah dan caption")
            + kartu("sosmed", "Siap diposting", siap, "Kode C diposting HP, kode K diposting orang")
            + kartu("sosmed", "Posting lewat HP", f'<p class="st {"ok" if atp["nyala"] else "awas"}">Posting otomatis {"menyala" if atp["nyala"] else "mati"}</p>' + aturan + lewat_hp, "Ubah di Telegram dengan /hp posting")
            + kartu("sosmed", "Proses video", f'<p class="st {mv[0]}">{e(mv[1])}</p>' + proses, "Satu video dikerjakan setiap kali")
            + kartu("sistem", "Setelan kantor", tabel(["Setelan", "Isi"], [["Konten baru per hari", e(f"maksimal {st.get('jumlah', inti.PER_HARI)}")], ["Gaya konten", e(st.get("gaya", "bawaan"))], ["Topik riset mingguan", e(st.get("topik", "bawaan"))]], ""), "Ubah di Telegram dengan /atur")
            + kartu("sistem", "Perubahan setelan", tabel(["Perubahan", "Oleh", "Waktu"], [[e(x["isi"]), e(x["oleh"]), e(x["waktu"][:16].replace("T", " "))] for x in atur.riwayat()], "Belum ada perubahan."))
            + kartu("komisi", "Shopee Open API", f'<p class="st {sp[0]}">{e(sp[1])}</p>', "Hanya membaca, tiap 6 jam")
            + kartu("komisi", "Komisi", komisi) + kartu("komisi", "Hasil per konten", hasil)
            + kartu("sistem", "Kesehatan sistem", layanan)
            + kartu("sistem", "Perbaikan oleh Claude", kartu_perbaikan(), "Sampai 3 Januari 2027. Dipasang dengan /perbaikan pasang F1")
            + kartu("sistem", "Pekerjaan berjalan atau bermasalah", tabel(["Pekerjaan", "Status", "Percobaan", "Keterangan"], bermasalah, "Tidak ada.")) + "</div>")


def halaman() -> str:
    nav = "".join(f'<a href="#{x}">{e(n)}{"<span id=lencana></span>" if x == "ringkas" else ""}</a>' for x, n in TAB)
    return f"""<!doctype html><html lang="id"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Kantor Affiliate</title><script>try{{if(localStorage.tema)document.documentElement.dataset.tema=localStorage.tema}}catch{{}}</script><style>{GAYA}</style></head><body><main>
<header class="hero"><div><div class="merek"><div class="logo" role="img" aria-label="TikTok dan Shopee"><span>{logo("tiktok", "")}</span><span>{logo("shopee", "")}</span></div><h1>Kantor Affiliate</h1></div><p>Lima agen menyiapkan produk dan konten. Anda menyetujui, HP memposting.</p></div>
<div class="alat"><span id="segar" role="status">Diperbarui tiap 10 detik</span><button id="ulang">Muat ulang</button><button id="tema" aria-label="Ganti tampilan terang atau gelap">◐</button></div></header>
<nav aria-label="Bagian dashboard">{nav}</nav>
<section class="k" data-p="riset"><div class="kh"><h2>Riset pasar dan marketing</h2></div><form id="riset"><label for="topik" class="r">Topik riset</label><div class="baris"><input id="topik" name="t" maxlength="200" placeholder="Misalnya: alat dapur murah yang ramai di TikTok Shop" required><button name="k">Riset sekarang</button></div>
<p class="saran">{"".join(f'<button type="button" class="tag">{x}</button>' for x in SARAN)}</p></form><div class="baris"><button id="rencana" class="kedua">Buat rencana 7 hari</button><span class="r s">Memakai produk, konten, ide, dan riset terbaru kantor.</span></div><p id="pesanriset" role="status"></p></section>
<section class="k" data-p="hp"><div class="kh"><h2>Layar HP</h2><button class="tb" id="lihat" aria-pressed="false">Tampilkan layar</button></div><p id="ketlayar" class="r" role="status">Layar diambil hanya selama ditampilkan. Setelah tampil, layarnya bisa diketuk dan digeser seperti HP biasa.</p><img id="gambarlayar" alt="Layar HP Samsung saat ini" draggable="false" hidden>
<div id="kendali" hidden><div class="putus"><button data-hp="kembali">Kembali</button><button data-hp="beranda">Beranda</button><button data-hp="aplikasi">Aplikasi terbuka</button><button data-hp="bangun">Nyalakan layar</button></div>
<form id="ketikhp"><div class="baris"><input name="v" maxlength="300" aria-label="Teks untuk diketik di HP" placeholder="Ketuk kolom isian di layar HP, lalu tulis di sini" autocomplete="off" autocapitalize="off" autocorrect="off" spellcheck="false"><button name="k">Ketik</button><button type="button" class="kedua" data-hp="hapus">Hapus huruf</button><button type="button" class="kedua" data-hp="enter">Enter</button></div></form><p id="hasilhp" class="gagal" role="status"></p></div></section>
<section class="k" data-p="konten"><div class="kh"><h2>Buat konten baru</h2><span class="r s">Paling banyak {harian.MAKS_SEHARI} video sehari</span></div><form id="buatkonten"><fieldset class="pilih"><legend class="r">Jenis konten</legend>{"".join(f'<label title="{e(harian.TENTANG[j])}"><input type="radio" name="j" value="{j}"{" checked" if j == "drama" else ""}><span>{e(n)}</span></label>' for j, n in harian.NAMA.items())}</fieldset>
<p id="tentang" class="r s">{e(harian.TENTANG["drama"])}</p><div class="baris"><input name="v" maxlength="180" aria-label="Topik atau cerita, boleh dikosongkan" placeholder="Topik atau cerita, boleh dikosongkan"><select name="p" aria-label="Produk"><option value="">Tanpa produk pilihan</option>{"".join(f'<option value="{p["id"]}">P{p["id"]} {e(p["nama"][:40])}</option>' for p in inti.papan()["produk"] if p["status"] == "disetujui")}</select><button name="k">Buat video</button></div></form>
<p id="pesankonten" role="status"></p><p class="r s">Videonya masuk ke Menunggu keputusan dan topik Persetujuan. Tidak diposting sebelum disetujui.</p></section>
<section class="k" data-p="sosmed"><div class="kh"><h2>Buat video suasana</h2><span class="r s">Dibuat di Mac ini dengan LTX, cadangan WanGP. Morph diperiksa otomatis</span></div><form id="buatvideo"><label for="adegan" class="r">Adegan yang diinginkan</label><div class="baris"><input id="adegan" name="v" minlength="10" maxlength="400" placeholder="Misalnya: hujan sore di teras rumah, kopi mengepul di meja" required><button name="k">Buat video</button></div></form>
<p class="r s">Klip sekitar 5 detik tanpa suara, untuk pembuka atau sisipan. AI tidak mengenal produk aslinya. Untuk video produk dengan foto asli, kirim /harian drama P# di Telegram.</p><p id="pesanvideo" role="status"></p></section>
<p id="hasilputus" role="status" hidden></p>
<div id="hidup">{hidup()}</div>
<section class="k" data-p="sosmed"><div class="kh"><h2>Hasil video</h2></div><div id="klip">{isi_klip()}</div></section>
<section class="k" data-p="chat"><div class="kh"><h2>Chat Hermes</h2><button class="tb" id="baru">Mulai percakapan baru</button></div><div id="obrolan" tabindex="0" role="log" aria-label="Percakapan dengan Hermes"></div>
<form id="tulis"><textarea name="p" rows="1" maxlength="{obrolan.MAKS_PESAN}" aria-label="Pesan untuk Hermes" placeholder="Tulis pesan untuk Hermes"></textarea><button name="k">Kirim</button></form><p id="pesanchat" class="awas s" role="status"></p><p class="r s">Percakapan ini terlihat oleh semua yang membuka dashboard. Menyetujui tetap lewat Telegram.</p></section>
<form class="k" id="unggah" data-p="komisi"><div class="kh"><h2>Unggah laporan komisi</h2></div><p class="r">File CSV dengan kolom nomor pesanan dan komisi. Isi kolom Sub ID dengan kode konten, misalnya K5, supaya komisi terhubung ke kontennya.</p>
<label>Marketplace <select name="p">{"".join(f'<option value="{x}">{n}</option>' for x, n in inti.NAMA_PASAR.items())}</select></label><label>File <input type="file" name="b" accept=".csv,text/csv" required></label><button>Unggah</button><p id="pesan" role="status"></p></form>
</main><script>{SKRIP}</script></body></html>"""


class Layanan(BaseHTTPRequestHandler):
    timeout = 30

    def balas(self, kode, isi, jenis="text/html; charset=utf-8"):
        d = isi if isinstance(isi, bytes) else isi.encode()
        self.send_response(kode)
        for h, v in {"Content-Type": jenis, "Content-Length": len(d), "Cache-Control": "no-store", "X-Frame-Options": "DENY",
                     "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer"}.items():
            self.send_header(h, str(v))
        self.end_headers()
        self.wfile.write(d)

    def boleh(self):
        # Mencegah situs lain memakai browser Anda untuk membaca dashboard ini.
        pintu, tuan = self.connection.getsockname()[0], self.headers.get("Host") or ""
        if pintu == "127.0.0.1":
            ya = tuan in (f"127.0.0.1:{PORT}", f"localhost:{PORT}")
        else:
            ya = tuan == f"{pintu}:{PORT}" or bool(re.fullmatch(rf"[a-z0-9-]+(\.[a-z0-9-]+\.ts\.net)?:{PORT}", tuan))
        if not ya:
            self.close_connection = True
            self.balas(403, "Ditolak")
        return ya

    def do_GET(self):
        if not self.boleh():
            return
        if self.path == "/layar":
            # Header khusus membuat situs lain tidak bisa menyisipkan gambar layar ini.
            if self.headers.get("X-Kantor") != "1":
                return self.balas(403, "Ditolak")
            try:
                return self.balas(200, hp.layar(), "image/jpeg")
            except inti.Salah as x:
                return self.balas(503, escape(str(x)))
        if m := re.fullmatch(r"/harian/C(\d{1,9})\.mp4", self.path):
            return self.kirim_klip(harian.berkas(int(m[1])))
        if m := re.fullmatch(r"/klip/V(\d{1,9})\.mp4", self.path):
            return self.kirim_klip(video.berkas(int(m[1])))
        isi = {"/": halaman, "/hidup": hidup, "/chat": isi_chat, "/klip": isi_klip}.get(self.path)
        self.balas(200, isi()) if isi else self.balas(404, "Tidak ada")

    def kirim_klip(self, f: Path):
        """Safari hanya memutar video bila permintaan sebagian (Range) dilayani."""
        try:
            b = open(f, "rb")
        except OSError:
            return self.balas(404, "Tidak ada")
        with b:
            n = os.fstat(b.fileno()).st_size
            m = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range") or "")
            awal, akhir, sebagian = 0, n - 1, bool(m and (m[1] or m[2]))
            if sebagian:
                awal, akhir = (int(m[1]), min(int(m[2] or n - 1), n - 1)) if m[1] else (max(0, n - int(m[2])), n - 1)
                if awal > akhir:
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{n}")
                    self.send_header("Content-Length", "0")
                    return self.end_headers()
            self.send_response(206 if sebagian else 200)
            for h, v in {"Content-Type": "video/mp4", "Content-Length": akhir - awal + 1, "Accept-Ranges": "bytes", "Cache-Control": "private, max-age=86400",
                         "X-Content-Type-Options": "nosniff", "Cross-Origin-Resource-Policy": "same-origin", **({"Content-Range": f"bytes {awal}-{akhir}/{n}"} if sebagian else {})}.items():
                self.send_header(h, str(v))
            self.end_headers()
            b.seek(awal)
            sisa = akhir - awal + 1
            try:
                while sisa and (d := b.read(min(sisa, 1 << 18))):
                    self.wfile.write(d)
                    sisa -= len(d)
            except (BrokenPipeError, ConnectionResetError):  # pemutar video biasa memutus di tengah
                self.close_connection = True

    def do_POST(self):
        u = urlsplit(self.path)
        if not self.boleh():
            return
        if self.headers.get("X-Kantor") != "1" or u.path not in ("/impor", "/chat", "/chat/baru", "/riset", "/rencana", "/video", "/putuskan", "/hp", "/konten"):
            self.close_connection = True
            return self.balas(403, "Ditolak")
        try:
            n = int(self.headers.get("Content-Length") or 0)
            if not 0 < n <= MAKS:
                self.close_connection = True
                raise inti.Salah("File kosong atau lebih dari 5 MB.")
            if u.path != "/impor":
                isi = self.rfile.read(min(n, 20_000)).decode("utf-8", "replace")
                if u.path == "/hp":
                    nama = pemutus(self.client_address[0], self.connection.getsockname()[0])[1]
                    try:
                        d = json.loads(isi)
                    except ValueError:
                        d = None
                    return self.balas(200, escape(hp.kendali(d if isinstance(d, dict) else {}, nama)))
                if u.path == "/putuskan":
                    return self.balas(200, escape(putuskan(isi, self.client_address[0], self.connection.getsockname()[0])))
                if u.path == "/konten":
                    return self.balas(200, escape(buat_konten(isi)))
                if u.path == "/video":
                    if not isi.strip() or isi.lower().split()[0] == "batal":
                        raise inti.Salah("Tulis adegannya. Membatalkan video lewat Telegram: /video batal V1")
                    return self.balas(200, escape(video.minta(isi, "dashboard", "dashboard")))
                if u.path in ("/riset", "/rencana"):
                    return self.balas(200, escape(riset.mulai("pasar", isi) if u.path == "/riset" else riset.mulai("marketing")))
                obrolan.kirim(isi) if u.path == "/chat" else obrolan.bersihkan()
                return self.balas(200, "")
            h = inti.impor_komisi(parse_qs(u.query).get("pasar", [""])[0], self.rfile.read(n).decode("utf-8-sig"))
            pesan = f"{h['baru']} pesanan baru, {h['diperbarui']} diperbarui, {h['tanpa_konten']} belum terhubung ke konten."
        except inti.Salah as e:
            pesan = str(e)
        except UnicodeDecodeError:
            pesan = "File bukan CSV UTF-8. Simpan ulang sebagai CSV UTF-8."
        self.balas(200, escape(pesan))

    def log_message(self, *_):
        pass


def alamat_tailscale() -> str:
    for a in re.findall(r"inet (100\.[0-9.]+)", jalankan("/sbin/ifconfig")):
        if ipaddress.ip_address(a) in ipaddress.ip_network("100.64.0.0/10"):
            return a
    return ""


def pintu_tailscale():
    """Tailscale bisa menyala belakangan atau berganti alamat, jadi dicek terus."""
    kini, layanan = "", None
    while True:
        a = alamat_tailscale()
        if a != kini:
            if layanan:
                layanan.shutdown()
                layanan.server_close()
            kini, layanan = "", None
            if a:
                try:
                    layanan = ThreadingHTTPServer((a, PORT), Layanan)
                    threading.Thread(target=layanan.serve_forever, daemon=True).start()
                    kini = a
                except OSError:
                    pass
        time.sleep(20)


if __name__ == "__main__":
    inti.siapkan()
    obrolan.siapkan()
    riset.siapkan()
    posting.siapkan()
    threading.Thread(target=pintu_tailscale, daemon=True).start()
    ThreadingHTTPServer(("127.0.0.1", PORT), Layanan).serve_forever()
