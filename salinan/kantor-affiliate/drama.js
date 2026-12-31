// Penggambar drama komedi: disambung setelah alat gambar dan benda di animasi.html (sampai "// ---- tokoh ----").
// ---- drama ----
const TK={gue:{baju:'#1F7A7A',celana:'#33464e',kulit:'#E3AE84',rambut:'#2B211E'},bapak:{baju:'#ffffff',celana:'#7B4B94',kulit:'#CF9468',rambut:'#4a4a4a'},ibu:{baju:'#B4517A',celana:'#8E3D60',kulit:'#E3B08A',rambut:'#F0B7C5'},adik:{baju:'#FFC94D',celana:'#E4572E',kulit:'#EDBE96',rambut:'#4A2C1A'}};
const garis=(a,b,c,l,w)=>{p(`M${a}Q${b} ${c}`,0,l+13);p(`M${a}Q${b} ${c}`,0,l,w)};
// titik nol di telapak kaki; tinggi kira-kira 560
function tk(n,x,y,k,t,o={}){const c=TK[n],ex=o.ex||'biasa',nap=sin(t*3+n.length)*5,gm=o.gemetar?sin(t*45)*6:0,L=(o.ke||0)*16,T=o.tangan||[[-125,-170],[125,-170]];
 at(x+gm,y,k,()=>{g.save();if(o.balik)g.scale(-1,1);
 g.globalAlpha=.16;el(0,2,130,20,C.ink,0);g.globalAlpha=1;
 if(n!='ibu'&&n!='bapak')for(const s of[-1,1]){garis(`${s*38}-150`,`${s*40}-80`,`${s*42}-14`,30,c.celana);p(`M${s*42-24} 0Q${s*42-24}-30 ${s*42}-30Q${s*42+40}-26 ${s*42+38} 0Z`,C.w,8)}
 g.translate(0,nap);
 if(n=='bapak'){p('M-92-215L92-215L112-18L-112-18Z',c.celana);g.save();g.clip(new Path2D('M-92-215L92-215L112-18L-112-18Z'));for(let i=-3;i<4;i++){p(`M${i*34}-215L${i*40}-18`,0,6,'#ffffff55')}for(let j=0;j<4;j++)p(`M-120 ${-190+j*48}L120 ${-190+j*48}`,0,6,'#ffd76e88');g.restore();for(const s of[-1,1])el(s*46,-8,36,14,c.kulit,8)}
 if(n=='ibu'){p('M-85-240L85-240L128-16L-128-16Z',c.baju);for(let i=0;i<7;i++)el(-80+i*27+(i%2)*6,-180+(i*61%140),9,9,'#ffffff90',0);for(const s of[-1,1])el(s*42,-8,30,13,c.kulit,8)}
 const bd=n=='bapak'?'M-88-205Q-125-300-58-345L58-345Q125-300 88-205Q40-175 0-175Q-40-175-88-205Z':'M-72-145Q-98-290-55-345L55-345Q98-290 72-145Q0-120-72-145Z';p(bd,c.baju);
 if(n=='bapak'){p('M-34-348L-26-290Q0-270 26-290L34-348Z',c.kulit,7)}if(n=='gue'){p('M-40-345Q0-300 40-345',0,9);p('M-34-230L34-230L44-180L-44-180Z','#17626288',7)}
 if(n=='adik')at(0,-235,.3,()=>B.hati(t));
 for(const s of[0,1]){const h=T[s],sx=s?66:-66;garis(`${sx}-312`,`${(sx+h[0])/2+(s?26:-26)} ${(-312+h[1])/2+24}`,`${h[0]} ${h[1]}`,26,n=='bapak'?c.kulit:c.baju);el(h[0],h[1],21,21,c.kulit,8)}
 g.translate(0,-440);g.rotate(o.miring||0);
 if(n=='ibu')p('M-128 105Q-150-128 0-130Q150-128 128 105Q0 160-128 105Z',c.rambut);
 if(n=='adik')for(const s of[-1,1]){at(s*118,-20,1,()=>{el(0,0,34,46,c.rambut,8);el(s*-24,-24,13,13,C.red,6)},s*.35+sin(t*5)*.05)}
 if(n!='ibu')for(const s of[-1,1])el(s*104,8,19,24,c.kulit,8);
 p('M-106-8Q-108-112 0-112Q108-112 106-8Q104 100 0 100Q-104 100-106-8Z',c.kulit);
 if(n=='gue')p('M-112-22Q-138-120-60-135Q-20-178 40-148Q128-140 112-22Q96-62 62-82Q30-52-10-80Q-50-48-70-72Q-100-52-112-22Z',c.rambut);
 if(n=='adik')p('M-108-18Q-122-128 0-130Q122-128 108-18Q70-78 0-72Q-70-78-108-18Z',c.rambut);
 if(n=='bapak'){for(const s of[-1,1])p(`M${s*108} 2Q${s*132}-52 ${s*96}-84Q${s*92}-40 ${s*108} 2Z`,c.rambut,8);p('M-20-112Q-12-142 6-138M6-112Q16-140 32-130',0,7)}
 if(n=='ibu')p('M-108 0Q-112-116 0-116Q112-116 108 0Q88-84 0-82Q-88-84-108 0Z',c.rambut,8);
 const kd=sin(t*2.3+n.length)>.975,bs=ex=='kaget';
 for(const s of[-1,1]){const X=s*40+L;
  if(ex=='tidur'||kd&&!bs)p(`M${X-18}-8Q${X} 4 ${X+18}-8`,0,9);else if(ex=='senang')p(`M${X-18}-2Q${X}-28 ${X+18}-2`,0,9);
  else{el(X,-8,bs?31:24,bs?35:27,C.w,7);el(X+L*.55,-6+(ex=='sedih'?6:0),bs?8:11,bs?9:13,C.ink,0);if(ex=='licik'||ex=='kesal')p(`M${X-28}-14L${X+28}-14`,0,9)}
  const d=ex=='marah'?18:ex=='sedih'||ex=='takut'?-16:ex=='licik'?(s>0?-6:10):0,u=bs?-24:0;p(`M${X-s*26} ${-46+d+u}L${X+s*26} ${-48-d*.5+u}`,0,n=='bapak'?15:10)}
 if(o.nangis)for(const s of[-1,1])for(let i=0;i<3;i++){const q=(t*1.7+i/3)%1;el(s*(52+q*55)+L,18+q*q*95,9,13,C.air,5)}
 const my=n=='bapak'?56:46;
 if(o.kunyah){el(L-4,my,34+sin(t*13)*6,20,c.kulit,8)}
 else if(o.bicara){const b=8+Math.abs(sin(t*12)*sin(t*4.3+1))*24;el(L,my,ex=='marah'?36:28,b,'#7A2E2E',8);if(b>18)el(L,my+b*.5,14,b*.3,'#F08A8A',0)}
 else if(o.nangis)p(`M${L-34} ${my+16}Q${L}-4 ${L+34} ${my+16}Q${L} ${my+30} ${L-34} ${my+16}Z`,'#7A2E2E',8);
 else if(ex=='kaget')el(L,my+4,16,22,'#7A2E2E',8);else if(ex=='senang')p(`M${L-36} ${my-10}Q${L} ${my+34} ${L+36} ${my-10}Z`,'#7A2E2E',8);else if(ex=='licik')p(`M${L-26} ${my+2}Q${L+10} ${my+16} ${L+32} ${my-10}`,0,9);
 else if(ex=='sedih'||ex=='marah'||ex=='takut')p(`M${L-28} ${my+10}Q${L} ${my-16} ${L+28} ${my+10}`,0,9);else p(`M${L-20} ${my}L${L+20} ${my}`,0,9);
 p(`M${L-3} 12Q${L+14} 24 ${L-2} 28`,0,7);
 if(n=='bapak')p(`M${L} 30Q${L-26} 20 ${L-56} 44Q${L-26} 48 ${L} 40Q${L+26} 48 ${L+56} 44Q${L+26} 20 ${L} 30Z`,C.ink,5);
 if(n=='adik')for(const s of[-1,1])el(s*68,34,15,9,'#F2917E',0);
 if(o.keringat)p('M120-70Q146-28 120-14Q94-28 120-70Z',C.air,7);
 g.restore()})}
const paha=(x,y,k,r=0)=>at(x,y,k,()=>{rr(-9,20,18,70,9,C.w,C.ink,7);el(-9,92,13,12,C.w,7);el(9,92,13,12,C.w,7);p('M-9 34Q-64 10-54-40Q-40-90 8-84Q62-74 54-18Q46 26 9 34Z','#C7762B');p('M-30-36Q-26-62 0-64',0,9,'#F0B163')},r);
const piring=(x,y,k,n,t=0)=>at(x,y,k,()=>{el(0,34,190,44,C.w);el(0,28,140,27,'#e9eef0',5);const X=[-105,-52,0,52,105];for(let i=0;i<n;i++)paha(X[i],-22-(i%2)*10,.86,(i-2)*.16)});
function cemong(x,y,k,t,o={}){const G='#8C97A1',G2='#5F6B75';at(x,y,k,()=>{if(o.balik)g.scale(-1,1);
 if(o.tidur){const q=1+sin(t*2.4)*.03;p('M120-40Q200-20 170 10Q120 26 40 8',0,40);p('M120-40Q200-20 170 10Q120 26 40 8',0,24,G);g.save();g.scale(1,q);p('M-150 12Q-170-110-10-118Q150-112 150 12Z',G);p('M-10-116L-6-78M38-112L38-76M84-96L78-62',0,12,G2);g.restore();g.translate(-95,-52)}
 else{const e=sin(t*4)*18;p(`M70-30Q170-40 ${150+e}-150`,0,40);p(`M70-30Q170-40 ${150+e}-150`,0,24,G);p('M-78 0Q-100-150 0-170Q100-150 78 0Z',G);el(0,-55,36,46,C.w,0);p('M-84-70L-52-66M84-70L52-66M-86-40L-58-40M86-40L58-40',0,11,G2);el(-36,-4,28,16,C.w,8);el(36,-4,28,16,C.w,8);g.translate(0,-205)}
 g.rotate(o.miring||0);p('M-92-14L-96-118L-40-78L40-78L96-118L92-14Q84 70 0 70Q-84 70-92-14Z',G);p('M-20-76L-14-46M0-78L0-42M20-76L14-46',0,10,G2);
 const ex=o.ex||'biasa';for(const s of[-1,1]){const X=s*38;if(ex=='tidur')p(`M${X-18}-6Q${X} 8 ${X+18}-6`,0,8);else if(ex=='senang')p(`M${X-18} 0Q${X}-26 ${X+18} 0`,0,9);else{const r=ex=='melotot'?33:23;el(X,-8,r,r+2,'#FFE27A',7);el(X+(o.lirik||0)*9,-8+(o.atas||0)*-9,ex=='melotot'?16:8,ex=='melotot'?19:17,C.ink,0);if(ex=='kesal')p(`M${X-s*28}-22L${X+s*26}-36`,0,10)}}
 p('M-9 18L9 18L0 28Z',C.pk,5);p(ex=='kesal'?'M-20 48Q0 30 20 48':'M0 28Q-4 44-20 40M0 28Q4 44 20 40',0,7);p('M-58 18L-118 8M-58 32L-116 38M58 18L118 8M58 32L116 38',0,5)})}
// ---- latar satu layar: dinding sampai y 1290 ----
function dapur(t,m,o={}){g.fillStyle=m?'#33506B':'#FFE1B3';g.fillRect(-300,-200,1700,1500);const q=m?'#2B455D':'#FBD193';g.fillStyle=q;for(let i=0;i<9;i++)g.fillRect(-300+i*200,-200,100,1500);
 rr(-300,1010,1700,280,0,m?'#4A6B7C':'#BFE3DA',C.ink,8);for(let i=0;i<18;i++)p(`M${-300+i*95} 1014L${-300+i*95} 1290`,0,4,'#ffffff40');p('M-300 1150L1400 1150',0,4,'#ffffff40');
 g.fillStyle=m?'#5A4438':'#D08E5B';g.fillRect(-300,1290,1700,900);for(let i=0;i<5;i++)p(`M-300 ${1370+i*120}L1400 ${1370+i*120}`,0,5,m?'#4a372d':'#B97845');p('M-300 1290L1400 1290',0,10);
 at(180,640,1,()=>{rr(-130,-170,260,340,14,m?'#16293B':C.ice,C.ink,14);if(m){el(50,-80,42,42,C.ye,0);el(70,-92,36,36,'#16293B',0);el(-70,-110,4,4,C.w,0);el(-30,40,4,4,C.w,0);el(-85,60,3,3,C.w,0)}else{at(30,50,.5,()=>B.awan(t))}p('M0-170L0 170M-130 0L130 0',0,11);p('M-150-190Q-80-150-140 150L-165 150L-165-190ZM150-190Q80-150 140 150L165 150L165-190Z',m?'#8C3B3B':C.red,9)});
 if(!o.polos){at(860,560,1,()=>{rr(-180,0,360,22,6,C.br,C.ink,8);at(-110,-62,.42,()=>B.toples(t));at(0,-66,.42,()=>B.garam(t));at(110,-66,.4,()=>B.botol(t))});at(860,780,.62,()=>B.jam(o.jam||0))}
 }
const gelap=(a=.42)=>{g.fillStyle=`rgba(10,22,48,${a})`;g.fillRect(-400,-300,1900,2600)};
function meja(x=540,y=1120,w=760){rr(x-w/2+50,y+30,44,430,8,'#8a5a35',C.ink,9);rr(x+w/2-94,y+30,44,430,8,'#8a5a35',C.ink,9);rr(x-w/2,y,w,58,16,'#B9774A',C.ink,10);p(`M${x-w/2+30} ${y+18}L${x+w/2-120} ${y+18}`,0,8,'#ffffff50')}
// ---- tulisan ----
function papan(b,t,o={}){const y=o.y||330,k=pop(t,o.saat||0,.35);if(!k)return;const z=o.z||[62,104];at(540,y,k,()=>{g.font=z[1]+'px '+F;let w=0;b.forEach((s,i)=>{g.font=z[i?1:b.length>1?0:1]+'px '+F;w=Math.max(w,g.measureText(s).width)});w=Math.min(930,w+90);const h=b.length>1?z[0]+z[1]+90:z[1]+76;if(o.cap){rr(-w/2-12,-h/2-12,w+24,h+24,22,C.w,o.f||C.red,12);rr(-w/2+6,-h/2+6,w-12,h-12,14,0,o.f||C.red,6)}else{rr(-w/2+8,-h/2+12,w,h,30,C.ink,0);rr(-w/2,-h/2,w,h,30,C.w,C.ink,10)}
 const c=o.f||C.red;if(b.length>1){tx(b[0],0,-h/2+z[0]*.5+38,z[0],C.ink,'center',w-60);tx(b[1],0,h/2-z[1]*.5-30,z[1],c,'center',w-60)}else tx(b[0],0,6,z[1],c,'center',w-60)},(o.r??-.035)+(t-(o.saat||0)<.5?sin(t*50)*.012:0))}
function balon(s,x,y,t,ex,o={}){const k=pop(t,o.saat||0,.35);at(x,y,k,()=>{const z=o.z||66,b=bungkus(s,o.n||14),h=b.length*z*1.22+60;g.font=z+'px '+F;const w=Math.max(...b.map(q=>g.measureText(q).width))+90;rr(-w/2,-h/2,w,h,46,C.w,C.ink,10);p(`M${ex-34} ${h/2-5}L${ex+(o.arah||0)} ${h/2+70}L${ex+34} ${h/2-5}`,C.w,10);g.fillStyle=C.w;g.fillRect(ex-29,h/2-18,58,14);b.forEach((q,i)=>tx(q,0,(i-(b.length-1)/2)*z*1.22+4,z,o.f||C.ink))})}
function kam(t,d,a,b=a,gc=0){const k=ease(t/d*.8)*.35+cl(t/d)*.65,x=mix(a[0],b[0],k),y=mix(a[1],b[1],k),z=mix(a[2],b[2],k);g.translate(540+(gc?sin(t*55)*gc:0),960+(gc?sin(t*47+1)*gc:0));g.scale(z,z);g.translate(-x,-y)}
const sinar=(x,y,t,f='#FFF3C4')=>{g.save();g.translate(x,y);g.rotate(t*.25);g.fillStyle=f;for(let i=0;i<14;i++){g.rotate(PI/7);g.beginPath();g.moveTo(0,0);g.lineTo(-90,-1700);g.lineTo(90,-1700);g.fill()}g.restore()};
const tegang=(t)=>{g.save();g.strokeStyle='#ffffffb0';g.lineWidth=9;for(let i=0;i<26;i++){const a=i*PI/13+.1,r=620+((i*37+Math.floor(t*12)*53)%120);g.beginPath();g.moveTo(540+Math.cos(a)*r,900+sin(a)*r*1.25);g.lineTo(540+Math.cos(a)*1500,900+sin(a)*1500*1.25);g.stroke()}g.restore()};
const ZZ=(x,y,t)=>{for(let i=0;i<3;i++){const q=(t*.45+i/3)%1;g.globalAlpha=1-q;tx('Z',x+q*110+sin(t*3+i)*12,y-q*190,50+q*50,C.ink);g.globalAlpha=1}};
// ---- tempat lain; semuanya satu layar, lantai mulai y 1290 ----
const dinding=(a,b,la,lb)=>{g.fillStyle=a;g.fillRect(-300,-300,1700,1600);g.fillStyle=b;for(let i=0;i<9;i++)g.fillRect(-300+i*200,-300,100,1600);g.fillStyle=la;g.fillRect(-300,1290,1700,1000);for(let i=0;i<5;i++)p(`M-300 ${1370+i*120}L1400 ${1370+i*120}`,0,5,lb);p('M-300 1290L1400 1290',0,10)};
const kaca=(x,y,m)=>at(x,y,1,()=>{rr(-130,-150,260,300,14,m?'#16293B':C.ice,C.ink,14);if(m){el(45,-65,38,38,C.ye,0);el(63,-76,33,33,'#16293B',0)}else el(50,-60,34,34,C.ye,0);p('M0-150L0 150M-130 0L130 0',0,11)});
const langit=(t,m)=>{g.fillStyle=m?'#1D3347':'#BFE6F7';g.fillRect(-300,-300,1700,1700);if(m){for(let i=0;i<40;i++)el((i*197%1600)-250,(i*131%900)-100,4,4,'#ffffffb0',0);at(860,520,.75,()=>B.bulan(t))}else{at(870,530,.75,()=>B.matahari(t));at(250+sin(t*.4)*30,560,.8,()=>B.awan(t))}};
const T={dapur:(t,m)=>dapur(t,m,{jam:t*.2}),
ruang_tamu:(t,m)=>{dinding(m?'#3B4A63':'#F6D9C9',m?'#33415A':'#F1CDB9',m?'#54433B':'#C98F62',m?'#46372f':'#B57E53');kaca(190,660,m);rr(400,520,300,220,10,C.w,C.ink,10);p('M425 715L510 610L565 665L610 620L675 715Z',C.gr,6);el(640,570,20,20,C.ye,5);rr(780,560,250,170,14,C.ink,C.ink,10);rr(800,578,210,134,6,m?'#7CC4E8':'#35505c',0,0);
 rr(120,1010,840,300,50,m?'#7A4038':'#E07A5F',C.ink,11);rr(80,1120,130,220,44,m?'#8C4A40':'#EB8D73',C.ink,11);rr(870,1120,130,220,44,m?'#8C4A40':'#EB8D73',C.ink,11);p('M540 1030L540 1180M215 1185L865 1185',0,8)},
kamar:(t,m)=>{dinding(m?'#33506B':'#D9E8D2',m?'#2B455D':'#CDDFC5',m?'#5A4438':'#D0A26E',m?'#4a372d':'#BB8D5B');kaca(840,640,m);rr(150,540,230,280,8,C.w,C.ink,9);at(265,670,.6,()=>B.bintang(t));
 rr(60,900,50,430,14,C.br,C.ink,10);rr(90,1130,820,170,30,m?'#4A7C9B':C.air,C.ink,11);rr(120,1050,230,120,44,C.w,C.ink,10);rr(890,1080,44,250,12,C.br,C.ink,10)},
kamar_mandi:(t,m)=>{g.fillStyle=m?'#48697a':'#CFE8EC';g.fillRect(-300,-300,1700,1600);for(let y=-300;y<1290;y+=118)p(`M-300 ${y}L1400 ${y}`,0,5,m?'#3d5b6b':'#ffffff');for(let x=-300;x<1400;x+=118)p(`M${x}-300L${x} 1290`,0,5,m?'#3d5b6b':'#ffffff');g.fillStyle=m?'#3b4f58':'#9DB9BF';g.fillRect(-300,1290,1700,1000);p('M-300 1290L1400 1290',0,10);
 rr(70,560,280,330,30,'#eaf7fb',C.ink,13);p('M120 690L210 600M130 780L270 640',0,12,'#ffffff');rr(50,1010,320,70,26,C.w,C.ink,10);rr(180,1080,60,210,10,C.w,C.ink,9);p('M210 1010L210 950L255 950',0,20);p('M210 1010L210 950L255 950',0,8,C.st);
 p('M900 430L900 560L820 560',0,24);p('M900 430L900 560L820 560',0,10,C.st);p('M770 560L870 560L890 610L750 610Z',C.st,9);for(let i=0;i<5;i++){const y=(t*330+i*70)%360;p(`M${765+i*27} ${630+y}l-3 34`,0,7,C.air)}rr(690,1130,330,160,30,C.w,C.ink,11)},
teras:(t,m)=>{langit(t,m);g.fillStyle=m?'#4B3F4F':'#F6E3C5';g.fillRect(-300,760,900,540);p('M-300 760L600 760L600 1290',0,10);p('M-300 780L-300 600L660 600L720 780Z',m?'#6b3b36':'#D9694C',10);rr(150,880,240,410,10,m?'#5e4030':C.br,C.ink,11);el(350,1090,13,13,C.ye,6);rr(430,900,130,150,8,m?C.ye:C.ice,C.ink,9);
 g.fillStyle=m?'#3C5148':'#BFD9A8';g.fillRect(-300,1290,1700,1000);p('M-300 1290L1400 1290',0,10);at(960,1150,1,()=>B.tanaman(t));at(740,1190,.7,()=>B.tanaman(t+1))},
warung:(t,m)=>{dinding(m?'#5b4a45':'#FBE7C6',m?'#52423d':'#F6DDB3',m?'#4d4038':'#C9A27A',m?'#40352e':'#b58e68');for(let i=0;i<9;i++){g.beginPath();g.rect(-120+i*150,440,150,90);g.moveTo(30+i*150,530);g.arc(-45+i*150,530,75,0,PI);g.fillStyle=i%2?C.w:C.red;g.fill();g.lineWidth=8;g.strokeStyle=C.ink;g.stroke()}
 for(const y of[830,1010]){rr(60,y,960,24,6,C.br,C.ink,8)}['toples','botol','garam','toples','botol'].forEach((n,i)=>at(160+i*190,756,.44,()=>B[n](t)));['telur','roti','sabun','telur','mug'].forEach((n,i)=>at(160+i*190,940,.4,()=>B[n](0)));rr(-300,1130,1700,170,0,m?'#6b4a35':'#B9774A',C.ink,10)},
jalan:(t,m)=>{langit(t,m);[[-60,'#E9B872',560],[330,'#8FBFA8',640],[740,'#E89A7A',590]].forEach(([x,f,y],i)=>{rr(x,y+160,360,700,0,m?['#5b4d3c','#3e5550','#5e443b'][i]:f,C.ink,10);p(`M${x-30} ${y+170}L${x+180} ${y}L${x+390} ${y+170}Z`,m?'#4a3030':'#B5523B',10);rr(x+60,y+250,90,110,6,m?C.ye:C.ice,C.ink,8);rr(x+210,y+250,90,110,6,m?C.ye:C.ice,C.ink,8);rr(x+130,y+450,110,260,6,C.br,C.ink,8)});
 g.fillStyle=m?'#39444a':'#9AA7AB';g.fillRect(-300,1290,1700,1000);p('M-300 1290L1400 1290',0,10);for(let i=0;i<6;i++)rr(-250+i*290,1640,160,22,6,C.w,0,0)},
};
// ---- satu penggambar untuk semua cerita: naskahnya data, bukan kode ----
const SIKAP={diam:[[-125,-170],[125,-170]],tunjuk:[[-120,-190],[235,-335]],angkat_tangan:[[-125,-440],[125,-440]],pegang_kepala:[[-98,-440],[98,-440]],pinggang:[[-92,-212],[92,-212]],menangis:[[-62,-400],[62,-400]],memohon:[[-12,-300],[26,-300]],makan:[[-150,-250],[92,-330]],berpikir:[[-120,-190],[34,-352]],memegang:[[-120,-190],[150,-300]],sembunyi:[[-120,-190],[120,-190]],tidur:[[-110,-150],[110,-150]],lari:[[-150,-300],[150,-230]],joget:[[-150,-250],[150,-420]]};
function pemain(q,x,y,k,t,o){const ku=q.nama=='kucing',s=q.sikap,ex=q.ekspresi,lari=s=='lari';if(lari){x+=o.arah*mix(-420,120,cl(t/1.1));y-=Math.abs(sin(t*13))*34}if(s=='joget'){x+=sin(t*6)*26;y-=Math.abs(sin(t*6))*22}
 if(ku){const tidur=s=='tidur'||ex=='tidur';cemong(x,y,k*(tidur?1.12:1),t,{tidur,ex:tidur?'tidur':{kaget:'melotot',takut:'melotot',marah:'kesal',licik:'kesal',kesal:'kesal',senang:'senang'}[ex]||'biasa',lirik:o.ke,miring:s=='joget'?sin(t*6)*.16:s=='memohon'?-.1:0,balik:lari&&o.arah<0});if(tidur)ZZ(x+30,y-250,t);return}
 const h=SIKAP[s].map(v=>[...v]);if(s=='tunjuk')h[1][1]+=sin(t*20)*8;if(s=='joget'){h[0][1]+=sin(t*9)*110;h[1][1]-=sin(t*9)*110}if(s=='lari')h.forEach((v,i)=>v[1]+=sin(t*13+i*3)*50);if(s=='memegang')h[1][1]+=sin(t*3)*6;
 const balik=o.ke<0&&(s=='tunjuk'||s=='memegang'||s=='makan'||s=='berpikir');
 tk(q.nama,x,y,k,t,{ex:s=='tidur'?'tidur':ex,tangan:balik?[[-h[1][0],h[1][1]],[-h[0][0],h[0][1]]]:h,ke:o.ke,bicara:o.bicara,nangis:s=='menangis',kunyah:s=='makan',keringat:ex=='takut'||s=='memohon'||ex=='kaget'&&s=='makan',gemetar:ex=='takut',miring:s=='memohon'?.12:s=='joget'?sin(t*6)*.12:s=='menangis'?sin(t*9)*.04:0});
 if(s=='tidur')ZZ(x+60,y-560*k,t);if(s=='sembunyi'){rr(x-220*k,y-250*k,440*k,330*k,24,'#6B4A38',C.ink,10);rr(x-180*k,y-205*k,360*k,110*k,14,'#7d5844',C.ink,7)}}
const barang=(n,x,y,k,t)=>n=='ayam_goreng'?piring(x,y+60*k,k*1.05,5):n=='paha_ayam'?paha(x,y,k*1.5,sin(t*3)*.08):benda(n,x,y,k,t,n.startsWith('foto_produk')?'melayang':'diam');
const LATAR_WARNA=['#CDE8E1','#FFE3A6','#F9CFC2','#D5DDF5'];
// papan penjelas untuk konten informasi: tanpa tokoh, tulisannya menjadi keterangan gambar
function jelas(t,a){const f=LATAR_WARNA[a.i%4],b=a.benda,w=a.tulisan,z=1+cl(t/a.dur)*.05;g.save();g.fillStyle=f;g.fillRect(0,0,W,H);sinar(540,930,t,'#ffffff55');g.translate(540,900);g.scale(z,z);g.translate(-540,-900);
 if(a.letak=='banding'){[0,1].forEach(i=>{const x=i?805:275,k=pop(t,.05+i*a.dur*.3);at(x,860,k,()=>{rr(-235,-330,470,690,44,i?'#FFF6DF':C.w,C.ink,11)},i?.02:-.02);benda(b[i],x,790,1.18*k,t+i,'goyang');if(w[i])label(w[i],x,1120,k,i?C.ye:C.mint,50,C.ink,430)});at(540,860,pop(t,a.dur*.3),()=>{el(0,0,74,74,C.or);tx('VS',0,4,58,C.w)})}
 else if(a.letak=='urut'){const n=b.length,q=n==3?300:400;b.forEach((o,i)=>{const y=880+(i-(n-1)/2)*q,k=pop(t,.05+i*a.dur*.27);at(540,y,k,()=>rr(-430,-q*.43,860,q*.86,40,i%2?'#FFF6DF':C.w,C.ink,11));benda(o,290,y,(n==3?.68:.9)*k,t+i,i==n-1?'denyut':'diam');if(w[i])at(690,y,k,()=>{const s=bungkus(w[i],10);s.forEach((l,j)=>tx(l,0,(j-(s.length-1)/2)*68+4,58,C.ink,'center',430))});if(i)panah(540,y-q/2,.62*k,PI/2)})}
 else{const n=w.length;w.forEach((s,i)=>{const y=880+(i-(n-1)/2)*250,k=pop(t,.05+i*a.dur*.25);at(540,y,k,()=>{rr(-450,-100,900,200,40,C.w,C.ink,11);el(-345,0,62,62,[C.or,C.teal,'#5B4B9A'][i],8);tx('ABC'[i],-345,5,70,C.w);tx(s,-250,5,64,C.ink,'left',660)},i%2?.012:-.012)});if(b[0])benda(b[0],900,880-(n-1)*125-170,.6*pop(t,.3),t,'goyang')}
 g.restore();return()=>0}
function layar(t,a){if(['banding','urut','daftar'].includes(a.letak))return jelas(t,a);const n=a.tokoh.length,b=a.benda[0],lt=n?a.letak:'besar',m=a.waktu=='malam',sorot=a.efek=='sinar',kget=a.efek=='kaget',polos=sorot||kget;
 // letak pemain: selalu saling menghadap
 let X=n==1?[b&&lt!='tangan'?300:540]:n==2?(b&&lt=='meja'?[205,885]:[285,800]):[215,540,865];const kk=n==3?1:n==2?1.24:1.38,yy=1455;
 if(b&&lt=='besar'&&n)X=n==1?[250]:n==2?[190,890]:X;
 const rebah=q=>q&&q.nama=='kucing'&&(q.sikap=='tidur'||q.ekspresi=='tidur');X=X.map((x,i)=>rebah(a.tokoh[i])?Math.max(x,n==1?400:n==2?360:x):x);
 const ke=X.map((x,i)=>n==1?(b&&lt!='tangan'?1:0):Math.sign(540-x)),kucing=n&&a.tokoh[0].nama=='kucing';
 const fx=n?(n==1&&b&&lt!='tangan'?mix(X[0],700,.45):X[0]):540,mk=kucing?1210:yy-440*kk; // tinggi wajah tokoh pertama
 let A0=[540,980,1.02],A1=[540,985,1.13];if(a.kamera=='dekat'){const q=n==1?fx:mix(540,X[0],n==2?.1:.35);A0=[q,1030,n>1?1.08:1.24];A1=[q,1020,n>1?1.2:1.38]}else if(a.kamera=='sangat_dekat'&&n==1&&b&&lt!='tangan'){A0=[fx,1030,1.16];A1=[fx,1020,1.28]}else if(a.kamera=='sangat_dekat'&&n){A0=[X[0],mk+75,1.62];A1=[X[0],mk+70,1.86]}
 if(b&&lt=='besar'&&!n){A0=[540,960,1];A1=[540,960,1.12]}
 g.save();if(polos){const f=kget?'#F26B3A':LATAR_WARNA[a.i%4];g.fillStyle=f;g.fillRect(0,0,W,H);sinar(540,930,t,kget?'#FF8A55':'#ffffff70')}
 kam(t,a.dur,A0,A1,(a.kamera=='gempar'||kget)&&t<.42?13:0);
 if(!polos){T[a.latar](t,m);if(m)gelap(.26)}
 const meja1=b&&lt=='meja'&&n<3;
 if(b&&lt=='besar'){const k=n?1.55:2.05,x=n==1?705:540,y=n?800:930;if(n==2||n==3)barang(b,540,690,1.05*pop(t,.05),t);else barang(b,x,y,k*pop(t,.05),t);if(sorot)for(let i=0;i<4;i++)kilau([x-300,x+300,x+260,x-270][i],[y-290,y-240,y+280,y+240][i],1.1*Math.max(0,sin(t*4+i*1.7)))}
 a.tokoh.forEach((q,i)=>pemain(q,X[i],q.sikap=='sembunyi'?yy+70:yy+(q.nama=='adik'?16:0),(q.nama=='kucing'?1.12:q.nama=='adik'?.84:1)*kk*(n==3&&q.nama=='kucing'?.95:1),t+i*.7,{ke:ke[i],arah:X[i]<=540?1:-1,bicara:i==0&&!!a.ucapan&&t<Math.max(1.6,a.dur-.5)}));
 if(meja1){const x=n==1?745:545,w=n==1?560:400;meja(x,1180,w);barang(b,x,1180-150*(n==1?1.05:.86)+8,n==1?1.05:.86,t);if(a.benda[1]&&n==1)barang(a.benda[1],x+190,1180-150*.5+4,.5,t)}
 else if(b&&lt=='meja'||b&&lt=='lantai')barang(b,n==1?(rebah(a.tokoh[0])?850:760):540,n==1?1325:1540,n==1?.95:.72,t);
 else if(b&&lt=='tangan'&&!kucing){const h=SIKAP[a.tokoh[0].sikap=='makan'?'makan':'memegang'][1],s=ke[0]<0?-1:1;barang(b,X[0]+s*h[0]*kk,yy+h[1]*kk-40,.56,t)}
 else if(b&&lt=='tangan')barang(b,X[0]+190,yy-70,.5,t);
 g.restore();if(kget&&t<1.1)tegang(t);
 // tulisan atau balon: tidak pernah dua-duanya
 if(a.ucapan&&n)return()=>{const sx=A1[2]*(X[0]-A1[0])+540;balon(a.ucapan,540,390,t,cl(sx-540,-250,250),{saat:.12,n:a.ucapan.length>18?13:10,z:a.ucapan.length>18?74:88,arah:sx<540?-50:50,f:['marah','kaget'].includes(a.tokoh[0].ekspresi)?C.red:C.ink})};
 if(a.tulisan.length)return()=>papan(a.tulisan,t,{saat:.12,cap:a.cap||kget,z:a.tulisan.length>1?[62,Math.max(...a.tulisan.map(s=>s.length))>13?84:104]:[62,a.tulisan[0].length>12?88:120],f:kget||a.cap?C.red:[C.teal,C.or,'#5B4B9A',C.gr][a.i%4],r:a.i%2?.03:-.035})}
let D,FOTO=[];
function bungkus(s,n){const b=[];let k='';for(const w of s.split(' ')){if(k&&(k+' '+w).length>n){b.push(k);k=w}else k=k?k+' '+w:w}if(k)b.push(k);return b}
function gambar(T0){let i=0;while(i<D.adegan.length-1&&T0>=D.adegan[i+1].mulai)i++;const a=D.adegan[i],t=T0-a.mulai;g.setTransform(1,0,0,1,0,0);g.globalAlpha=1;g.fillStyle='#FFE1B3';g.fillRect(0,0,W,H);
 const f=layar(t,a);if(f)f();
 let q=null;for(const x of a.kata)if(T0>=x[0]-.04)q=x;if(q){const u=T0-q[0]+.04;at(540,1475,mix(.82,1,ease(u/.12)),()=>{let z=98;g.font=z+'px '+F;const w=g.measureText(q[1]).width;if(w>960)z*=960/w;g.font=z+'px '+F;g.textAlign='center';g.textBaseline='middle';g.lineJoin='round';g.lineWidth=26;g.strokeStyle=C.ink;g.strokeText(q[1],0,0);g.fillStyle=q[2]?C.ye:C.w;g.fillText(q[1],0,0)})}
 rr(170,1570,740,46,23,'#17323Ac0',0);tx(D.kaki,540,1594,25,C.w,'center',700,'Arial')}
(async()=>{D=await(await fetch('/data')).json();for(const u of D.foto||[]){const m=new Image();m.src=u;await m.decode();FOTO.push(m)}const kirim=async(u,m)=>{const b=await new Promise(r=>c.toBlob(r,'image/jpeg',m));await fetch(u,{method:'POST',body:b})};
if(D.cek)for(const x of D.cek){gambar(x);await kirim('/s'+x,.85)}else{const n=Math.round(D.akhir*30);for(let f=0;f<n;f++){gambar(f/30);await kirim('/f'+f,.92)}}
await fetch('/habis',{method:'POST'})})().catch(e=>fetch('/galat',{method:'POST',body:String(e.stack)}));
</script>
