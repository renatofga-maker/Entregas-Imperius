"""Testes de regressão do Speed Delivery Imperius.

Cada teste protege uma correção já feita. Rodar ANTES de publicar qualquer versão:
    python3 testes/regressao.py
Se algum der FALHOU, não publicar: a mudança nova quebrou algo que já funcionava.
Precisa: Python 3, Playwright e Google Chrome (acha sozinho no Linux, Windows e Mac; ou defina a variável CHROME).
"""
import asyncio, re, sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness

T = []
def teste(cod, versao, oque, url, js, espera, nada_de_erro=True, vw=390, vh=0):
    T.append(dict(cod=cod, v=versao, oque=oque, url=url, js=js, espera=espera, ne=nada_de_erro, vw=vw, vh=vh))

W = lambda ms: f"await new Promise(r=>setTimeout(r,{ms}));"
# entregas de teste perto da loja
MK = ("let o=ORG(),mk=(id,k,x)=>Object.assign({id,rua:'Rua '+id,num:'1'+k,cli:'Cli '+id,"
      "c:[o[0]+.004*k,o[1]+.003*(k%3)],drv:0,rd:1,type:'r',done:0,vf:1},x||{});")
LINHAS12 = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'linhas12.txt'), encoding='utf-8').read()

# ---------- versão e atualização ----------
teste('VER', '7.52', 'VER do app = V do sw.js (senão o aviso de atualização não funciona)', 'index.html',
      "(async()=>{let t=await (await fetch('sw.js')).text();let m=t.match(/V=\"([\\d.]+)\"/);return VER+'='+(m&&m[1])})()",
      r'^([\d.]+)=\1$')
teste('UPD', '7.54', 'Aviso de nova versão existe (upChk) e aparece em qualquer tela', 'index.html',
      "typeof upChk=='function'&&typeof upGo=='function'?'ok':'faltando'", r'^ok$')

# ---------- rota e viagens ----------
teste('ORD', '7.47', 'Depois de entregas feitas, a ordem do que falta = ordem da rota inteira (parada não some)', 'index.html?m=1',
      "(()=>{"+MK+"S.items=[1,2,3,4,5,6].map(k=>mk('P'+k,k));S.trip=[1,1];S.out=[true,false];save();let all=st(0,1).rt.map(i=>i.id);"
      "let a=S.items.find(i=>i.id==all[0]),b=S.items.find(i=>i.id==all[1]);a.done=1;a.doneTs=Date.now()-9e4;b.done=1;b.doneTs=Date.now();"
      "let pend=st(0).rt.map(i=>i.id);return JSON.stringify(all.slice(2))==JSON.stringify(pend)?'ok':'all='+all+' pend='+pend})()", r'^ok$')
teste('NE1', '7.55', 'Não entregue na ÚLTIMA parada: viagem fecha e a parada vai para a próxima como prioridade', 'index.html?m=1',
      "(async()=>{"+MK+"window.sheet=(m,L,cb)=>cb('Fechado');S.items=[mk('A',1),mk('B',2)];S.trip=[1,1];S.out=[true,false];S.day=today();"
      "S.items[0].done=1;S.items[0].doneTs=Date.now();save();notDel(S.items[1]);"+W(900)+"let b=S.items.find(i=>i.id=='B');"
      "return 'trip='+S.trip[0]+' out='+S.out[0]+' rd='+b.rd+' pri='+b.pri})()", r'^trip=2 out=false rd=2 pri=true$')
teste('NE2', '7.55', 'Não entregue no meio: vai para a próxima viagem como prioridade, a viagem continua', 'index.html?m=1',
      "(async()=>{"+MK+"window.sheet=(m,L,cb)=>cb('Fechado');S.items=[mk('A',1),mk('B',2),mk('C',3)];S.trip=[1,1];S.out=[true,false];save();"
      "notDel(S.items[1]);"+W(900)+"let b=S.items.find(i=>i.id=='B');return 'trip='+S.trip[0]+' rd='+b.rd+' pri='+b.pri+' atual='+st(0).rt.map(i=>i.id)})()",
      r'^trip=1 rd=2 pri=true atual=(A,C|C,A)$')
teste('PROM', '7.67', 'Viagem atual vazia + entregas na próxima: elas viram a viagem atual (cartão mostra a próxima parada)', 'index.html?m=1',
      "(async()=>{"+MK+"S.items=[1,2,3].map(k=>mk('P'+k,k,{rd:2}));S.trip=[1,1];S.out=[true,false];save();setTab('rotas');R();"+W(900)+
      "return st(0).rt.length+' '+!!document.querySelector('#nextc [data-a=done]')})()", r'^3 true$')
teste('URG', '7.68', 'Motorista marca urgente no ⋯ e ela vira a próxima parada', 'index.html?m=1',
      "(async()=>{"+MK+"S.items=[1,2,3,4,5].map(k=>mk('P'+k,k));S.trip=[1,1];S.out=[true,false];save();setTab('rotas');R();"+W(600)+
      "let last=st(0).rt.slice(-1)[0];window.sheet=(t,o,cb)=>cb('pri');let b=document.createElement('button');b.dataset.a='more';b.dataset.id=last.id;"
      "document.body.appendChild(b);b.click();b.remove();"+W(2500)+"return st(0).rt[0].id==last.id?'ok':'primeira='+st(0).rt[0].id})()", r'^ok$')
LOC = ("let mk2=(id,la,lo,p)=>({id,rua:'Rua '+id,num:'1',c:[la,lo],drv:0,rd:1,type:'r',done:0,vf:1,pri:!!p});"
       "S.items=[mk2('S4',-21.1377,-50.4260,1),mk2('S5',-21.168,-50.468),mk2('S6',-21.183,-50.455),mk2('S7',-21.197,-50.443)];"
       "S.trip=[1,1];S.out=[true,false];S.from=[{la:-21.195,lo:-50.440,ts:Date.now(),t:1,day:S.day}];save();")
teste('PERTO', '7.69', 'Refazer rota de onde o motorista está: a parada do lado vem primeiro (caso de 16/12)', 'index.html?m=1',
      "(()=>{"+LOC+"return st(0).rt.map(i=>i.id).join(',')})()", r'^S7,S6,S5,S4$')
teste('PERTO2', '7.69', 'Urgente marcado à mão continua passando na frente', 'index.html?m=1',
      "(()=>{"+LOC+"S.items[0].priM=1;save();return st(0).rt[0].id})()", r'^S4$')

# ---------- motorista ----------
teste('GATE', '7.63', 'Motorista não abre o Waze antes de tocar Saiu para entrega (aviso piscando)', 'index.html?m=1',
      "(async()=>{"+MK+"S.items=[mk('A',1),mk('B',2)];S.trip=[1,1];S.out=[false,false];save();setTab('rotas');R();"+W(500)+
      "window.__op=[];window.open=u=>__op.push(u);let top=!!document.querySelector('#nxtop .outtop');document.querySelector('#nextc a.wz').click();"+W(300)+
      "let g=document.querySelector('#outg').classList.contains('on');document.querySelector('#outgo').click();"+W(500)+
      "return 'botao='+top+' aviso='+g+' saiu='+S.out[0]+' waze='+__op.length})()", r'^botao=true aviso=true saiu=true waze=1$')
teste('ENC', '7.83', 'Encaixe: entrega de última hora da próxima viagem entra na viagem atual, rota refeita saindo da loja', 'index.html?m=1',
      "(async()=>{"+MK+"S.items=[mk('A',1),mk('B',2),mk('C',3),mk('N',4,{rd:2})];S.trip=[1,1];S.out=[true,false];S.day=today();"
      "S.items[0].done=1;S.items[0].doneTs=Date.now();save();setTab('rotas');R();"+W(500)+
      "window.sheet=(t,o,cb)=>{window.__o=o.map(x=>x.v).join();cb('addcur')};let b=document.createElement('button');b.dataset.a='more';b.dataset.id='N';"
      "document.body.appendChild(b);b.click();b.remove();"+W(2500)+"let n=S.items.find(i=>i.id=='N'),f=S.from[0],og=ORG();"
      "return 'menu='+__o.startsWith('addcur')+' rd='+n.rd+' lc='+n.lc+' loja='+(km([f.la,f.lo],og)<.1)+' rota='+st(0).rt.some(i=>i.id=='N')+' A='+S.items[0].done})()",
      r'^menu=true rd=1 lc=1 loja=true rota=true A=1$')
teste('WZ', '8.00', 'Cartão (janela própria): van em cima, na largura toda; Waze e Google Maps lado a lado logo abaixo, acima do Entregue (tudo sem rolar)', 'index.html?m=1',
      "(async()=>{"+MK+"S.items=[mk('A',1),mk('B',2)];S.trip=[1,1];S.out=[true,false];save();setTab('rotas');R();dcOpen();"+W(600)+
      "let w=document.querySelector('#nextc .hero .wz').getBoundingClientRect(),e=document.querySelector('#nextc .hero .b-ok').getBoundingClientRect();"
      "let n=document.querySelector('#nextc .hero .nvgo').getBoundingClientRect();return (w.top>=n.bottom&&n.width>w.width*1.8&&(g=>Math.abs(g.top-w.top)<2&&g.left>=w.right&&e.top>=g.bottom&&e.top-g.bottom<20)(document.querySelector('#nextc .hero .gmd').getBoundingClientRect())&&e.bottom<innerHeight)?'ok':'wz='+w.top+'/'+w.left+' nav='+n.top+'/'+n.left+' ok='+e.top+'/'+e.bottom})()", r'^ok$')
teste('TOPO', '8.00', 'Depois de Entregue, o cartão (janela própria) continua aberto, já com a próxima parada, no topo', 'index.html?m=1',
      "(async()=>{"+MK+"S.items=[1,2,3,4,5,6,7,8].map(k=>mk('P'+k,k));S.trip=[1,1];S.out=[true,false];save();setTab('rotas');R();window.sheet=(m,L,cb)=>cb(1);"+W(500)+
      "dcOpen();"+W(200)+"let c=document.querySelector('#dcb');c.scrollTop=900;"+W(200)+"document.querySelector('#nextc [data-a=done]').click();"+W(900)+"return 'y='+c.scrollTop+' '+document.body.classList.contains('dco')+' '+/P2/.test(document.querySelector('#nextc .big2').textContent)})()", r'^y=0 true true$')
teste('AQUI', '7.66', '📍 Estou aqui salva o GPS do cliente (memória de todos + agenda) e recusa GPS impreciso', 'index.html?m=1',
      "(async()=>{"+MK+"S.items=[mk('A',1,{cli:'Cliente Teste'}),mk('B',2)];S.trip=[1,1];S.out=[true,false];save();setTab('rotas');R();"+W(400)+
      "navigator.geolocation.getCurrentPosition=ok=>ok({coords:{latitude:-21.19,longitude:-50.46,accuracy:300}});MYP=null;hereSave(S.items[0]);"+W(200)+
      "let ruim=JSON.stringify(S.items[0].c);navigator.geolocation.getCurrentPosition=ok=>ok({coords:{latitude:-21.188,longitude:-50.4692,accuracy:12}});hereSave(S.items[0]);"+W(300)+
      "let i=S.items[0],g=GC[GCK(i.rua,i.num,i.bai)];return 'impreciso_nao_mudou='+(ruim!='[-21.19,-50.46]')+' c='+i.c+' manual='+(g&&g[5])+' agenda='+!!CL[norm('Cliente Teste')]})()",
      r'^impreciso_nao_mudou=true c=-21.188,-50.4692 manual=1 agenda=true$')

# ---------- endereços ----------
teste('SPLIT', '7.57', 'Jd Brasil + número no nome do cliente não partem a linha; duas ruas de verdade ainda partem', 'index.html',
      "splitAddr('Avenida Waldemar Alves, 1646, Jd Brasil, cliente Companhia Filial 45').length+' '+splitAddr('Rua Tiradentes 100 Rua Bandeirantes 200').length",
      r'^1 2$')
teste('LOOP', '7.57', 'Registrar todas com 12 linhas parecidas com as de 16/12 (nomes trocados) registra tudo (sem ciclo IA ↔ leitor)', 'index.html',
      "(async()=>{TOK='t';S.items=[];save();openF();document.querySelector('[data-fm=\"2\"]').click();let ta=document.querySelector('#inp');"
      "ta.value="+json.dumps(LINHAS12)+";AILAST=ta.value.trim();let n=0;for(;n<4&&!S.items.length;n++){document.querySelector('#gob').click();"+W(1500)+"}"
      "return 'toques='+n+' itens='+S.items.length})()", r'^toques=[12] itens=12$')
# ---------- outras cidades ----------
teste('CID1', '7.84', 'Cidade no Bairro: "Centro - Birigui", "Birigui", "Cidade Birigui" viram Birigui; "Jardim Guararapes" e Rua Birigui (Araçatuba) não', 'index.html',
      "JSON.stringify([cityIn('Centro - Birigui'),cityIn('Birigui'),cityIn('Cidade Birigui'),cityIn('Centro, Penápolis'),cityIn('Guararapes SP'),cityIn('Jardim Guararapes'),cityIn('Centro'),cityIn('Araçatuba'),cityStrip('Centro - Birigui'),cityStrip('Birigui')])",
      r'^\["birigui","birigui","birigui","penapolis","guararapes",null,null,null,"Centro",""\]$')
teste('CID2', '7.84', 'Entrega em Birigui é localizada em Birigui (não em Araçatuba) e o Waze leva para Birigui', 'index.html',
      "(async()=>{S.items=[{id:'B1',rua:'Rua Saudades',num:'1639',bai:'Centro - Birigui',cli:'Loja Teste',c:null,drv:null,done:0}];save();q.push('B1');pump();"+W(6000)+
      "let it=S.items.find(i=>i.id=='B1'),d=it.c?km(it.c,CIDS.birigui.c):-1;it.appr=1;"
      "return 'cid='+it.cid+' bai='+it.bai+' perto='+(d>=0&&d<3)+' waze='+/Birigui/.test(decodeURIComponent(wz(it)))+' err='+(it.err||'')})()",
      r'^cid=Birigui bai=Centro perto=true waze=true err=$')
teste('CID3', '7.84', 'IA: cidade que vem separada (ou "Cidade Birigui" na observação) entra junto do bairro', 'index.html',
      "JSON.stringify([aiLine({rua:'Rua Saudades',num:'1639',bai:'Centro',cidade:'Birigui',cli:'X'}),aiLine({rua:'Rua Saudades',num:'1639',bai:'Centro',obs:'Cidade Birigui',cli:'X'}),aiLine({rua:'Rua Birigui',num:'10',bai:'Centro',cli:'X'})])",
      r'Centro - Birigui.*Centro - Birigui.*Rua Birigui, 10, Centro, cliente X"\]$')
teste('CID4', '7.84', 'Campo Cidade na Nova entrega: "Birigui" localiza em Birigui; em branco fica em Araçatuba', 'index.html',
      "(async()=>{S.items=[];save();openF();document.querySelector('[data-fm=\"1\"]').click();let f=(r,n,c)=>{$('#rua').value=r;$('#num').value=n;$('#cid').value=c;$('#go').click()};f('Rua Saudades','1639','Birigui');"+W(300)+"f('Rua Floriano Peixoto','250','');"+W(7000)+
      "let a=S.items.find(i=>i.rua=='Rua Saudades'),b=S.items.find(i=>i.rua=='Rua Floriano Peixoto');return 'a='+a.cid+' perto='+(a.c&&km(a.c,CIDS.birigui.c)<3)+' b='+(b.cid||'Araçatuba')+' bperto='+(b.c&&km(b.c,ORG())<12)+' campo='+JSON.stringify($('#cid').value)})()",
      r'^a=Birigui perto=true b=Araçatuba bperto=true campo=""$')
teste('CID5', '7.84', 'Corrigir só este endereço tem o campo Cidade; salvar com Birigui leva a entrega para Birigui', 'index.html',
      "(async()=>{let o=ORG();S.items=[{id:'E1',rua:'Rua Saudades',num:'1639',bai:'Centro',cli:'Loja',c:o.slice(),drv:0,rd:1,done:0,vf:1}];save();R();IED='E1';IEV={rua:'Rua Saudades',num:'1639',bai:'Centro',cid:'',cli:'Loja'};R();iedMount();"+W(300)+
      "let has=!!$('#ied_cid');IEV.cid='Birigui';iedSave();"+W(6000)+"let it=S.items.find(i=>i.id=='E1');return 'campo='+has+' cid='+it.cid+' perto='+(it.c&&km(it.c,CIDS.birigui.c)<3)})()",
      r'^campo=true cid=Birigui perto=true$')
teste('CID6', '7.84', 'Foto da nota: o leitor pede a cidade à IA e "Cidade: Birigui" vira entrega em Birigui (qualquer cidade com "Cidade:")', 'index.html',
      "(async()=>{TOK='t';aiImg=async()=>'x';aiCall=async(t)=>{window.__t=t;return{entregas:[{rua:'Rua Saudades',num:'1639',bai:'Centro',cli:'Loja',obs:'Cidade: Birigui'},{rua:'Rua Sete',num:'10',bai:'Centro',cli:'Y',obs:'Cidade: Bilac'},{rua:'Rua Oito',num:'20',bai:'Centro',cli:'Z',obs:''}]}};"
      "let r=await phAI(new Blob([new Uint8Array(3000)],{type:'image/jpeg'}));let it={bai:'Centro - Cidade: Bilac'};cidDet(it);return /CIDADE/.test(__t)+' | '+r.split('\\n').map(x=>x.split(',')[2]).join(' | ')+' | '+it.cid+'/'+it.bai})()",
      r'^true \|  Centro - Birigui \|  Centro - Cidade: Bilac \|  Centro \| Bilac/Centro$')
teste('TX', '7.84', 'Aviso (toast) tem ✕ no canto de cima à direita e fecha na hora', 'index.html?m=1',
      "(async()=>{toast('Local salvo para um cliente com um nome bem comprido. Da próxima vez o app vai direto.',()=>{});"+W(300)+"let t=document.querySelector('#toast').getBoundingClientRect(),x=document.querySelector('#tx').getBoundingClientRect(),canto=x.right>=t.right-14&&x.top<=t.top+14;"
      "document.querySelector('#tx').click();"+W(200)+"return 'canto='+canto+' '+getComputedStyle(document.querySelector('#toast')).display})()", r'^canto=true none$')
teste('CID7', '7.85', 'Autocorreção: entrega com Birigui (no Bairro ou na Cidade) que ficou no mapa em Araçatuba é localizada de novo em Birigui (desde a v7.89 pelo IBGE de Birigui: Rua Sete fica a ~5 km do centro)', 'index.html',
      "(async()=>{let o=ORG();S.items=[{id:'V1',rua:'Rua Saudades',num:'1639',bai:'Centro - Birigui',cli:'Loja',c:[o[0]-.01,o[1]-.01],appr:1,vf:1,drv:0,rd:1,done:0},{id:'V2',rua:'Rua Sete',num:'20',bai:'Centro',cid:'Birigui',cli:'Y',c:o.slice(),vf:1,drv:0,rd:1,done:0},{id:'V3',rua:'Rua Birigui',num:'5',bai:'Centro',cli:'Z',c:o.slice(),vf:1,drv:0,rd:1,done:0}];save();cidChk();"+W(9000)+
      "let g=id=>S.items.find(i=>i.id==id),ok=i=>i.cid+':'+(i.c&&km(i.c,CIDS.birigui.c)<8);return ok(g('V1'))+' '+ok(g('V2'))+' V3='+(g('V3').cid||'Araçatuba')+':'+(km(g('V3').c,o)<1)+' n='+cidChk()})()",
      r'^Birigui:true Birigui:true V3=Araçatuba:true n=0$')
teste('CID8', '7.85', 'Rua não achada em Birigui: entrega fica em Birigui (aproximada) e o Waze procura o endereço com a cidade', 'index.html',
      "(async()=>{let o=J;J=async u=>{if(/tomtom|nominatim|photon/.test(u))return /tomtom/.test(u)?{results:[]}:/photon/.test(u)?{features:[]}:[];return o(u)};S.items=[{id:'N1',rua:'Rua Inexistente',num:'9',bai:'Centro',cid:'Birigui',cli:'Q',c:null,drv:null,done:0}];save();q.push('N1');pump();"+W(5000)+"J=o;"
      "let i=S.items.find(x=>x.id=='N1');return 'perto='+(i.c&&km(i.c,CIDS.birigui.c)<1)+' appr='+i.appr+' waze='+/Inexistente 9, Centro, Birigui SP/.test(decodeURIComponent(wz(i)))})()",
      r'^perto=true appr=1 waze=true$')
teste('FIX', '7.58/7.59', 'Pontos conferidos: Faria Lima 350 e Olegário Ferraz (sem número)', 'index.html',
      "JSON.stringify([!!fixPt('Rua Brigadeiro Faria Lima','350'),!!fixPt('Via Olegario Ferraz',''),!!fixPt('Rua Brigadeiro Faria Lima','351')])",
      r'^\[true,true,false\]$')
teste('MAN', '7.66', 'Local salvo à mão (pino / Estou aqui / correção) vale mais que o ponto conferido do código', 'index.html',
      "(()=>{gcPut(GCK('Rua Brigadeiro Faria Lima','350','Parque Industrial'),[-21.188,-50.4692],0,1);let r=gcGet('Rua Brigadeiro Faria Lima','350','Parque Industrial','');return r.src+' '+r.c})()",
      r'^pino manual -21.188,-50.4692$')
teste('AVISO', '7.60', 'Paradas com ponto conferido ou pino manual não aparecem no aviso "não achou exato"', 'index.html',
      "(()=>{"+MK+"S.items=[mk('A',1,{src:'pino manual',chk:'bairro no mapa: X'}),mk('B',2,{src:'ponto conferido',appr:1})];S.trip=[1,1];save();let v=vInfo(0);return v?v.pts.length:'sem'})()",
      r'^0$')
teste('COORD', '7.61', 'Lê coordenadas: número colado, link do Google com @, ordem trocada; texto comum não', 'index.html',
      "JSON.stringify([lfCoord('-21.137714, -50.425957'),lfCoord('https://www.google.com/maps/place/X/@-21.1377,-50.4259,17z'),lfCoord('21.1377 50.4259'),lfCoord('rua 350, numero 12')])",
      r'^\[\[-21.137714,-50.425957\],\[-21.1377,-50.4259\],\[-21.1377,-50.4259\],null\]$')
teste('IACORR', '7.62', 'Caixa da IA: "corrige o endereço da <cliente>" + coordenadas corrige sozinho; linha de entrega normal continua sendo entrega', 'index.html',
      "(async()=>{TOK='t';"+MK+"S.items=[mk('N',1,{cli:'Caminhoes Teste'}),mk('W',2,{cli:'Cliente B'})];save();R();openF();document.querySelector('[data-fm=\"2\"]').click();"
      "let ta=document.querySelector('#inp');ta.value='corrige o endereço da Caminhoes Teste -21.2019, -50.47195';document.querySelector('#gob').click();"+W(1500)+
      "return S.items[0].c+' '+S.items[0].src+' '+lfIntent('Rua Paraguai, 306, Jardim Brasilia, cliente Adriana #cartão 50')})()",
      r'^-21.2019,-50.47195 pino manual false$')

# ---------- fotos ----------
teste('FOTOS', '7.56/7.57', 'Fotos em lote: botão + fica à esquerda, várias fotos e Ler todas juntas', 'index.html',
      "(async()=>{TOK='t';openF();document.querySelector('[data-fm=\"2\"]').click();document.querySelector('#inp').value='';let mkf=n=>new Promise(r=>{let cv=document.createElement('canvas');cv.width=300;cv.height=400;let g=cv.getContext('2d');g.fillStyle='#fe9';g.fillRect(0,0,300,400);g.fillStyle='#000';g.font='30px sans-serif';g.fillText('Recibo '+n,20,200);"
      "cv.toBlob(b=>r(new File([b],'r'+n+'.jpg',{type:'image/jpeg'})),'image/jpeg',.9)});for(let i=1;i<=3;i++)phAdd([await mkf(i)]);"
      "let first=document.querySelector('.phth').firstElementChild.classList.contains('phadd');document.querySelector('[data-phgo]').click();"+W(2500)+
      "return 'mais_a_esquerda='+first+' fila='+PHQ.length+' linhas='+document.querySelector('#inp').value.split('\\n').filter(Boolean).length})()",
      r'^mais_a_esquerda=true fila=0 linhas=3$')

# ---------- painel ----------
teste('PAINEL', '7.64', 'Painel mostra Viagens de hoje com as entregas da viagem atual', 'index.html',
      "(async()=>{"+MK+"S.items=[mk('A',1,{cli:'Cliente A',done:1,doneTs:Date.now()}),mk('B',2)];S.trip=[1,1];S.out=[true,false];S.hist=[];save();setTab('hoje');let p=document.querySelector('#pai');p.closest('details').open=true;p.closest('details').dispatchEvent(new Event('toggle'));R();"+W(500)+
      "let t=document.querySelector('#pai').innerText;return /Viagens de hoje/i.test(t)&&/Cliente A/.test(t)?'ok':'faltando'})()", r'^ok$')

# ---------- v7.70 ----------
teste('PAINEL2', '7.70', 'Linha de cada viagem no painel é texto corrido (não quebra em colunas)', 'index.html',
      "(async()=>{"+MK+"S.items=[mk('A',1,{cli:'Cliente A',done:1,doneTs:Date.now()}),mk('B',2)];S.trip=[1,1];S.out=[true,false];S.hist=[];save();setTab('hoje');let p=document.querySelector('#pai');p.closest('details').open=true;R();"+W(500)+
      "let sm=p.querySelector('details summary');return sm&&getComputedStyle(sm).display=='block'&&/Viagem 1/.test(sm.textContent)?'ok':'ruim'})()", r'^ok$')
teste('SAIUAUTO', '7.70', 'Saiu sozinho: esteve na loja e agora está a 600 m andando, com entregas', 'index.html?m=1',
      "(async()=>{"+MK+"S.items=[mk('A',1),mk('B',2)];S.trip=[1,1];S.out=[false,false];save();let g=ORG();LASTIN=0;MYP={la:g[0],lo:g[1],ac:10,sp:0,ts:Date.now()};arrChk();"
      "MYP={la:g[0]+.006,lo:g[1],ac:10,sp:6,ts:Date.now()};arrChk();"+W(300)+"return 'out='+S.out[0]})()", r'^out=true$')
teste('SAIUCASA', '7.70', 'Não marca Saiu sozinho se o motorista não passou pela loja (ex.: abriu o app em casa)', 'index.html?m=1',
      "(async()=>{"+MK+"S.items=[mk('A',1)];S.trip=[1,1];S.out=[false,false];save();let g=ORG();LASTIN=0;MYP={la:g[0]+.03,lo:g[1],ac:10,sp:8,ts:Date.now()};arrChk();"+W(200)+"return 'out='+S.out[0]})()", r'^out=false$')
teste('VOLTOU', '7.70', 'De volta na loja: aviso piscando "Voltou?"; Sim fecha a viagem sem segunda pergunta', 'index.html?m=1',
      "(async()=>{"+MK+"S.items=[mk('A',1,{done:1,doneTs:Date.now()}),mk('B',2)];S.trip=[1,1];S.out=[true,false];S.ots=[Date.now()-12e5,0];save();ARRR=0;let g=ORG();MYP={la:g[0],lo:g[1],ac:10,sp:0,ts:Date.now()};arrChk();"+W(200)+
      "let on=document.querySelector('#outg').classList.contains('on')&&/Você está na loja/.test(document.querySelector('#outg').textContent);document.querySelector('#outgo').click();"+W(400)+"return 'aviso='+on+' out='+S.out[0]+' trip='+S.trip[0]})()",
      r'^aviso=true out=false trip=2$')
teste('ENTLOC', '7.70', 'Entregue → opção "Assinado + confirmar o local" marca entregue e salva o GPS do cliente', 'index.html?m=1',
      "(async()=>{"+MK+"S.items=[mk('A',1,{pg:'ass',cli:'Cliente A'}),mk('B',2)];S.trip=[1,1];S.out=[true,false];save();setTab('rotas');R();"+W(400)+
      "navigator.geolocation.getCurrentPosition=ok=>ok({coords:{latitude:-21.2001,longitude:-50.4401,accuracy:10}});MYP=null;let ops='';window.sheet=(t,o,cb)=>{ops=o.map(x=>x.l).join('|');cb(2)};"
      "let a=S.items[0];let b=document.createElement('button');b.dataset.a='done';b.dataset.id=a.id;document.body.appendChild(b);b.click();b.remove();"+W(500)+
      "return 'opcao='+/confirmar o local/.test(ops)+' feito='+a.done+' local='+a.c+' '+a.src})()", r'^opcao=true feito=1 local=-21.2001,-50.4401 pino manual$')
teste('DRVTXT', '7.70', 'Texto do motorista: "Quando voltar à loja" (não o texto da loja) e sem aviso técnico do IBGE', 'index.html?m=1',
      "(async()=>{"+MK+"S.items=[mk('A',1),mk('B',2)];S.trip=[1,1];S.out=[true,false];S.ots=[Date.now(),0];save();setTab('rotas');R();"+W(500)+
      "let t=document.body.innerText;return 'motorista='+/Quando voltar à loja/.test(t)+' loja='+/Quando ele chegar/.test(t)+' ibge='+/fora do cadastro/.test(t)})()",
      r'^motorista=(true|false) loja=false ibge=false$')

teste('PINOVELHO', '7.72', 'Pino salvo antes da v7.66 (sem marca de manual) perto do ponto conferido continua valendo; posição errada antiga, longe, não', 'index.html',
      "(()=>{let k=GCK('Via de Acesso Olegário Ferraz','','Aeroporto');GC[k]=[-21.1390,-50.4275,0,Date.now(),1];let a=gcGet('Via de Acesso Olegário Ferraz','','Aeroporto');GC[k]=[-21.2073,-50.4389,0,Date.now(),1];let b=gcGet('Via de Acesso Olegário Ferraz','','Aeroporto');return a.c+' '+a.src+' | '+b.src})()",
      r'^-21.139,-50.4275 memória \| ponto conferido$')

teste('PROTEGE', '7.73', 'Local salvo à mão não é trocado por resultado do mapa ("Tentar de novo") nem apagado quando a memória enche', 'index.html',
      "(()=>{let k=GCK('Rua Teste Prot','10','');gcPut(k,[-21.2,-50.44],0,1);gcPut(k,[-21.25,-50.49],0);let a=GC[k][0];for(let i=0;i<1600;i++)GC['auto '+i]=[-21.2,-50.44,0,Date.now()+i,1];gcPut('outra 1',[-21.2,-50.44],0);return a+' '+(GC[k]&&GC[k][5])})()",
      r'^-21.2 1$')
teste('PINMIG', '7.73', 'Pinos de hoje (entregas com "pino manual") ganham a marca de salvo à mão na memória de todos', 'index.html',
      "(()=>{"+MK+"S.items=[mk('A',1,{src:'pino manual'})];let i=S.items[0],k=GCK(i.rua,i.num,i.bai);GC[k]=[i.c[0],i.c[1],0,1,1];pinMig();return ''+GC[k][5]})()",
      r'^1$')

teste('VOLTANDO', '7.74', '"Voltando" some depois de 60 min e no novo dia (não fica preso na tela de Rotas)', 'index.html',
      "(async()=>{"+MK+"S.items=[];S.trip=[8,1];S.out=[false,false];S.ret=[Date.now()-2*36e5,0];save();setTab('rotas');R();"+W(400)+"let a=/Voltando/.test(document.body.innerText);S.ret=[Date.now()-6e5,0];R();"+W(300)+"let b=/Voltando/.test(document.body.innerText);newDay(0);R();"+W(300)+"return 'velho='+a+' recente='+b+' novo_dia='+/Voltando/.test(document.body.innerText)})()",
      r'^velho=false recente=true novo_dia=false$')
teste('KMDIA', '7.74', 'Km rodados hoje: viagens fechadas + entregas feitas da viagem atual; aparece no painel', 'index.html',
      "(async()=>{"+MK+"S.items=[mk('A',1,{done:1,doneTs:Date.now(),rd:2})];S.trip=[2,1];S.out=[true,false];S.hist=[{day:S.day,drv:0,trip:1,n:3,km:12.5,ak:'x',ts:Date.now()}];save();setTab('hoje');let p=document.querySelector('#pai');p.closest('details').open=true;R();"+W(400)+"let k=kmDia();return (k>12.5&&k<15?'ok':'k='+k)+' '+/rodados hoje/.test(p.innerText)})()",
      r'^ok true$')
teste('RESUMO', '7.74', 'Resumo do dia abre em tela (como o Caixa) com Enviar como imagem e como texto; a imagem é gerada', 'index.html',
      "(async()=>{"+MK+"S.items=[mk('A',1,{done:1,doneTs:Date.now(),pg:'car',vl:50,rcv:1})];S.trip=[1,1];save();document.querySelector('#rsm').click();"+W(300)+"let t=document.querySelector('#rpp').innerText,c=rsCanvas();return /Km rodados/.test(t)+' '+!!document.querySelector('[data-a=rsimg]')+' '+!!document.querySelector('[data-a=rstxt]')+' '+(c.width==1080&&c.height>500)})()",
      r'^true true true true$')

teste('VOZBAR', '7.75', 'Várias entregas: barra com 📷 🖼 e 🎤; ao falar o 🎤 vira ■ vermelho com ondas; volta ao normal no fim', 'index.html',
      "(async()=>{openF();document.querySelector('[data-fm=\"2\"]').click();let b=document.querySelector('#vbtn');vbS('rec');let r=b.dataset.st+' '+document.querySelector('#vwave').classList.contains('on')+' '+!!b.querySelector('.sq');vbS('idle');return r+' | '+b.dataset.st+' '+document.querySelector('#vwave').classList.contains('on')+' '+!!document.querySelector('.cbar label[for=phc]')+' '+!!document.querySelector('.cbar label[for=phf]')})()",
      r'^rec true true \| idle false true true$')

teste('UMATELA', '7.78', 'Tela + cabe no iPhone com zoom (320×693, sobrando ~60 px do entalhe/topo): Várias e Uma entrega; mostra "Powered by AI"', 'index.html',
      "(async()=>{openF();document.querySelector('[data-fm=\"2\"]').click();document.querySelector('#vbox').style.display='flex';"+W(300)+"let a=Math.round(document.querySelector('#gob').getBoundingClientRect().bottom),ai=/Powered by AI/.test(document.querySelector('#fp2').innerText);document.querySelector('[data-fm=\"1\"]').click();"+W(300)+"let b=Math.round(document.querySelector('#go').getBoundingClientRect().bottom);return (a<=600&&b<=600?'cabe':'passa varias='+a+' uma='+b)+' '+ai})()",
      r'^cabe true$', vh=693, vw=320)

teste('ONDAS', '7.80', 'Ondas do microfone: paradas em silêncio; mexem só quando há fala (por código, funciona com "Reduzir movimento")', 'index.html',
      "(async()=>{openF();document.querySelector('[data-fm=\"2\"]').click();vbS('rec');let B=[...document.querySelectorAll('#vwave i')],hs=()=>B.map(b=>parseInt(b.style.height)||0),av=a=>a.reduce((x,y)=>x+y,0)/a.length;"+W(300)+"let q1=hs();"+W(200)+"let q2=hs();vbPulse();"+W(150)+"let f1=hs();"+W(150)+"let f2=hs();vbS('idle');return 'silencio_parado='+(JSON.stringify(q1)==JSON.stringify(q2)&&av(q2)<=4)+' fala_mexe='+(JSON.stringify(f1)!=JSON.stringify(f2)&&av(f2)>6)})()",
      r'^silencio_parado=true fala_mexe=true$')

teste('ASKAI', '7.86', 'Mais › ✨ Ask AI: lista as entregas de hoje com a origem do local (📍 salvo à mão etc.), link do Google Maps e copiar; a IA recebe a origem do local', 'index.html',
      "(async()=>{TOK='t';"+MK+"S.items=[mk('A',1,{cli:'Cliente A',src:'pino manual'}),mk('B',2,{cli:'Cliente B',src:'tomtom'})];save();setTab('mais');R();"+W(300)+"document.querySelector('#askb').click();"+W(300)+"document.querySelector('[data-k=locs]').click();"+W(200)+
      "let p=document.querySelector('#rpp').innerText,l=locList(),c=aiCtx('x');return /Ask AI/.test(document.body.innerText)+' '+/salvo à mão: 1 de 2/.test(p)+' '+/maps.google.com\/\?q=/.test(l)+' '+/salvo à mão/.test(c)})()",
      r'^true true true true$')

teste('ASKCTX', '7.86', 'Ask AI recebe o histórico: clientes que mais recebem, lugares mais visitados, mais longe, por mês; e busca empresa pelo nome no mapa', 'index.html',
      "(async()=>{TOK='t';"+MK+"S.items=[];S.log=[1,2,3].map(k=>Object.assign(mk('H'+k,k,{cli:'Cliente Fiel',done:1}),{day:S.day,ak:S.day+'_0_1'})).concat([Object.assign(mk('L',9,{cli:'Longe Ltda',done:1}),{day:S.day,ak:S.day+'_0_1'})]);save();let c=await askCtx('endereço da empresa Oral Unic');"
      "return /Cliente Fiel \\(3\\)/.test(c)+' '+/MAIS LONGE/.test(c)+' '+/BUSCA PELO NOME 'Oral Unic'/.test(c)+' '+(c.length<=8000)})()",
      r'^true true true true$')

teste('ASKVOZ', '7.86', 'Ask AI por voz: 🎤 vira ■ com ondas, o que é falado aparece na caixa; ■ para e deixa corrigir (não envia); ➤ envia e a resposta aparece na conversa', 'index.html',
      "(async()=>{TOK='t';VMODE='pt';window.SpeechRecognition=window.webkitSpeechRecognition=function(){let r=this;window.__R=r;r.start=()=>{};r.stop=()=>{setTimeout(()=>r.onend&&r.onend(),10)}};setTab('mais');R();"+W(200)+"askOpen();"+W(200)+"document.querySelector('#askmic').click();let st=document.querySelector('#askmic').dataset.st+' '+document.querySelector('#askwave').classList.contains('on');"
      "__R.onresult({results:[Object.assign([{transcript:'quantas entregas hoje'}],{isFinal:true})]});let tx=document.querySelector('#askq').value;document.querySelector('#askmic').click();"+W(400)+"let me1=document.querySelectorAll('#askmsgs .bub.me').length,kept=document.querySelector('#askq').value;window.aiCall=async()=>({resposta:'Hoje são 3 entregas.'});document.querySelector('#askgo').click();"+W(800)+"return st+' | '+tx+' | '+me1+' '+kept+' | '+document.querySelectorAll('#askmsgs .bub.me').length+' '+/3 entregas/.test(document.querySelector('#askmsgs').innerText)})()",
      r'^rec true \| quantas entregas hoje \| 0 quantas entregas hoje \| 1 true$')

teste('ASKMAP', '7.87', 'Ask AI mostra no mapa cada viagem de hoje (fechadas e a atual), pelo botão ou pedindo "mostre a viagem 1 do motorista 1"', 'index.html',
      "(async()=>{TOK='t';"+MK+"let ak=S.day+'_0_1';S.items=[mk('C',3)];S.trip=[2,1];S.items[0].rd=2;S.hist=[{day:S.day,drv:0,trip:1,n:2,km:8.4,ak,ts:Date.now()-36e5}];S.log=[1,2].map(k=>Object.assign(mk('H'+k,k,{done:1,doneTs:Date.now()-k*6e5}),{day:S.day,ak}));save();setTab('mais');R();"+W(200)+"askOpen();"+W(300)+"document.querySelector('[data-k=trips]').click();"+W(200)+
      "let nb=document.querySelectorAll('.asktc [data-tk]').length;document.querySelector('#askq').value='mostre no mapa a viagem 1 do motorista 1';document.querySelector('#askgo').click();"+W(500)+"let t=document.querySelector('#asktm').innerText;return 'viagens='+nb+' '+/Motorista 1 · Viagem 1/.test(t)+' '+/2 de 2 entregues/.test(t)+' '+!!document.querySelector('#askmap')})()",
      r'^viagens=2 true true true$')

teste('TIDY', '7.88', 'Na caixa de Várias entregas, "limpe e deixe só rua, número, bairro e cidade" tira lista numerada, ✓, links, coordenadas e linhas de origem', 'index.html',
      "(async()=>{openF();"+W(150)+"let ta=document.querySelector('#inp');ta.value='*Entregas de 17/12 — locais no mapa*\\n\\n1. ✓ Loja Teste Ltda — Rua das Flores, 120 (Centro)\\n   📍 salvo à mão (pino / Estou aqui) · https://maps.google.com/?q=-21.245713,-50.435187\\n2. Cli B — Avenida Brasil, 55 (Vila Nova - Birigui)\\n   🧠 memória -21.20000,-50.40000\\n\\nSalvos à mão: 1 de 2';"
      "let w=TIDYW.test('limpe tudo e deixe só o nome das ruas, números, bairro e cidade')&&!TIDYN.test('limpe tudo e deixe só o nome das ruas, números, bairro e cidade');tidyDo(false);return w+' | '+ta.value.replace(/\\n/g,' / ')})()",
      r'^true \| Rua das Flores, 120, Centro, Araçatuba / Avenida Brasil, 55, Vila Nova, Birigui$')
teste('TIDYREG', '7.88', 'A linha limpa "Rua, número, Bairro, Araçatuba" registra com o bairro certo, sem virar outra cidade', 'index.html',
      "(async()=>{openF();"+W(150)+"try{document.querySelector('[data-fm=\"2\"]').click()}catch(_){}document.querySelector('#inp').value='Rua das Flores, 120, Centro, Araçatuba';document.querySelector('#gob').click();"+W(2500)+"try{document.querySelectorAll('.sheet button,#sh button').forEach(b=>{if(/registrar|confirm|sim/i.test(b.textContent))b.click()})}catch(_){}"+W(1500)+"let i=S.items[0];return i?(i.rua+'|'+i.num+'|'+i.bai+'|'+(i.cid||'')):'nada'})()",
      r'^Rua das Flores\|120\|Centro\|$')
teste('DELTRIP', '7.88', 'Zona de cuidado: apagar só UMA viagem (fechada ou em andamento); as outras ficam', 'index.html',
      "(async()=>{"+MK+"window.sheet=(m,L,cb)=>cb(1);let ak=S.day+'_0_1';S.items=[mk('C',3,{rd:2})];S.trip=[2,1];S.hist=[{day:S.day,drv:0,trip:1,n:2,km:8,ak,ts:Date.now()-36e5}];S.log=[1,2].map(k=>Object.assign(mk('H'+k,k,{done:1,doneTs:Date.now()}),{day:S.day,ak}));save();setTab('mais');R();tstR();"+W(200)+
      "let nb=document.querySelectorAll('[data-a=deltrip]').length;document.querySelector('[data-a=deltrip][data-c=\"1\"]').click();"+W(200)+"let a='h='+S.hist.length+' log='+S.log.length+' items='+S.items.length;"
      "document.querySelector('[data-a=deltrip][data-c=\"0\"]').click();"+W(200)+"return 'botoes='+nb+' '+a+' depois='+S.items.length})()",
      r'^botoes=2 h=0 log=0 items=1 depois=0$')

teste('TIDY2', '7.89', 'Limpar lista com tudo numa linha separada por ";" e no formato do Ask AI ("Rua X 899, Bairro – Cliente (assinar)") dá um endereço por linha', 'index.html',
      "(async()=>{openF();"+W(150)+"let ta=document.querySelector('#inp');ta.value='Rua das Flores 899, Jardim Teste; Rua Dois 120, Centro; Rodovia Tres 527, Campus Teste\\n1. Rua Quatro 10, Centro – Loja Teste Ltda (assinar) 2. Avenida Cinco 22, Vila Nova – Cli X';"
      "let w=TIDYW.test('So I want you to clean up this information and give me address one by one line');tidyDo(false);return w+' | '+ta.value.replace(/\\n/g,' / ')})()",
      r'^true \| Rua das Flores, 899, Jardim Teste, Araçatuba / Rua Dois, 120, Centro, Araçatuba / Rodovia Tres, 527, Campus Teste, Araçatuba / Rua Quatro, 10, Centro, Araçatuba / Avenida Cinco, 22, Vila Nova, Araçatuba$')
teste('CIDSP', '7.89', 'Cadastro IBGE das 645 cidades de SP: "Centro - Bauru" vira cidade Bauru (bairro "Planalto" sozinho não), e o endereço de Bauru sai do IBGE de Bauru', 'index.html',
      "(async()=>{await cspLoad();let n=Object.keys(CSPK).length,a=cityIn('Jardim Araruna - Bauru'),b=cityIn('Planalto'),c=cInfo('Bauru');let r=await geo('Alameda Amor Perfeito','11','Jardim Araruna','Bauru');"
      "return n+' '+a+' '+b+' '+(c&&c.code)+' '+(r&&r.src)+' '+(r&&Math.abs(r.c[0]+22.32)<.2&&Math.abs(r.c[1]+49.08)<.2)})()",
      r'^644 bauru null 3506003 IBGE Bauru true$')
teste('VLANG', '7.91', 'Botão de voz ao lado do 🎤: 🌐 Auto (IA ouve PT e EN juntos) → 🇧🇷 PT → 🇬🇧 EN → Auto; fica guardado', 'index.html',
      "(async()=>{openF();"+W(150)+"try{document.querySelector('[data-fm=\"2\"]').click()}catch(_){}"+W(100)+"let b=document.querySelector('#vbox .clang'),o=[b.textContent];for(let k=0;k<3;k++){b.click();o.push(b.textContent+':'+VLANG)}return o.join(' ')+' '+localStorage.eVmode})()",
      r'^(🌐)? Auto 🇧🇷 PT:pt-BR 🇬🇧 EN:en-US 🌐 Auto:pt-BR auto$')
teste('VOZAI', '7.91', 'Voz pela IA: 🎤 grava, ■ manda o áudio para a IA (modo voz) e o texto entendido entra na caixa como entrega; sem entender, avisa e não muda nada', 'index.html',
      "(async()=>{TOK='t';try{Object.defineProperty(navigator,'mediaDevices',{value:{getUserMedia:async()=>null},configurable:true})}catch(_){}window.MediaRecorder=window.MediaRecorder||function(){};VMODE='auto';let modes=[];window.aiRecStart=async(cb)=>{cb(.5);return{mt:'audio/mp4',stop:async()=>new Blob([new Uint8Array(5000)],{type:'audio/mp4'})}};window.aiCall=async(t,m,c,ex)=>{modes.push(m+(ex&&ex.audio?'+audio':''));if(m=='voz')return{texto:'Rua Alfa 10, Centro, cliente Ana'};return null};openF();"+W(150)+"try{document.querySelector('[data-fm=\"2\"]').click()}catch(_){}"+W(100)+
      "let ta=document.querySelector('#inp');ta.value='';document.querySelector('#vbtn').click();"+W(200)+"let st=document.querySelector('#vbtn').dataset.st;document.querySelector('#vbtn').click();"+W(1500)+"return st+' | '+modes.join(',')+' | '+/Rua Alfa/.test(ta.value)})()",
      r'^rec \| voz\+audio.* \| true$')
teste('BOXAI', '7.90', 'Caixa de Várias entregas: pedido que a correção linha a linha não entende vai para a IA geral (português ou inglês) e a lista volta refeita, com Desfazer', 'index.html',
      "(async()=>{TOK='t';openF();"+W(150)+"let ta=document.querySelector('#inp');ta.value='Rua Um 10, Centro; Rua Dois 20, Vila Nova';let asked=[];"
      "window.aiCall=async(t,m,c)=>{asked.push(m);if(m=='corrigir')return{acoes:[],resumo:'Nenhuma ação reconhecida'};return{resposta:'LISTA:\\n1. Rua Um, 10, Centro, Araçatuba\\n2. Rua Dois, 20, Vila Nova, Araçatuba'}};"
      "await vFix('please put each address on its own line');return asked.join(',')+' | '+ta.value.replace(/\\n/g,' / ')})()",
      r'^corrigir,pergunta \| Rua Um, 10, Centro, Araçatuba / Rua Dois, 20, Vila Nova, Araçatuba$')
teste('BOXASK', '7.90', 'Pergunta falada com a caixa vazia ("how many deliveries today?") vai para o Ask AI e não vira endereço; a IA recebe as instruções de idioma', 'index.html',
      "(async()=>{TOK='t';let got='';window.aiCall=async(t,m,c)=>{got=m+' '+/idioma em que a pergunta/.test(c);return{resposta:'You have 3 deliveries today.'}};openF();"+W(150)+"vl=1;vtxt='how many deliveries do we have today';vint='';vfin();"+W(800)+
      "return got+' | '+document.querySelector('#inp').value.length+' | '+/3 deliveries/.test((document.querySelector('#askmsgs')||{}).innerText||'')})()",
      r'^pergunta true \| 0 \| true$')

teste('ASKKM', '7.92', 'Ask AI em conversa: a IA recebe os km de hoje e as viagens (com horários), e a 2ª pergunta leva a conversa anterior', 'index.html',
      "(async()=>{TOK='t';"+MK+"let ak=S.day+'_0_1';S.items=[];S.trip=[2,1];S.hist=[{day:S.day,drv:0,trip:1,n:2,km:8.4,ak,ts:Date.now()-36e5}];S.log=[1,2].map(k=>Object.assign(mk('H'+k,k,{done:1,doneTs:Date.now()-k*6e5}),{day:S.day,ak}));save();let C=[],T=[];window.aiCall=async(t,m,c)=>{T.push(t);C.push(c);return{resposta:'Foram 8,4 km.'}};askOpen();"+W(200)+
      "let q=document.querySelector('#askq');q.value='total distance today?';document.querySelector('#askgo').click();"+W(500)+"q.value='and per trip?';document.querySelector('#askgo').click();"+W(500)+
      "return /KM RODADOS HOJE.*8,4/.test(C[0])+' '+/Viagem 1: fechada/.test(C[0])+' '+/CONVERSA ATÉ AGORA[\\s\\S]*total distance today[\\s\\S]*8,4 km/.test(T[1])+' '+document.querySelectorAll('#askmsgs .bub.me').length})()",
      r'^true true true 2$')

teste('STOPT', '7.93', 'Tempo parado por entrega: chegada pelo GPS perto da parada, saída pelo GPS (app aberto) ou pelo toque no Waze; média no painel e para a IA', 'index.html?m=1',
      "(async()=>{"+MK+"S.items=[mk('A',1),mk('B',2)];S.trip=[1,1];S.out=[true,false];save();let A=S.items[0],B=S.items[1],t0=Date.now();"
      "STFG=1;MYP={la:A.c[0],lo:A.c[1],ac:10,sp:0,ts:t0};stopTrack();A.done=1;A.doneTs=t0+120e3;MYP={la:A.c[0]+.004,lo:A.c[1],ac:10,sp:8,ts:t0+200e3};STPV=t0+190e3;stopTrack();"
      "STFG=1;MYP={la:B.c[0],lo:B.c[1],ac:10,sp:0,ts:t0+400e3};stopTrack();B.done=1;B.doneTs=t0+500e3;B.arr=t0+400e3;stopDep();B.dep=B.arr+300e3;save();"
      "let x=stopStats(stopToday());return Math.round(stopDur(A))+' '+(A.arr==t0)+' '+x.n+' '+Math.round(x.avg)+' '+/TEMPO PARADO POR ENTREGA.*4 min 10 s/.test(aiKm())})()",
      r'^200 true 2 250 true$')
teste('NAVAHEAD', '7.93', 'Navegação: o tracejado começa no motorista e mostra só o caminho à frente (nada do trecho já passado nem linha reta até o início da rota)', 'index.html',
      "(()=>{let P=[];for(let k=0;k<=10;k++)P.push([-21.2+k*.001,-50.44]);P.push([-21.19,-50.43]);let M={pts:P},me=[-21.1949,-50.44002],A=navAhead(M,me),first=A[0],behind=A.some(p=>p[0]<-21.1951);"
      "return A.length+' '+(Math.abs(first[0]+21.1949)<2e-4)+' '+behind+' '+M.pi})()",
      r'^7 true false 5$')

teste('ICONS', '7.94', 'Emojis da interface viram ícones de linha (SVG); caixa de texto, pergunta do usuário e textos enviados continuam com emoji', 'index.html',
      "(async()=>{let d=document.createElement('div');d.innerHTML='<button>📍 Local</button><textarea>📍 nota</textarea><div class=\"bub me\">📍 minha</div>';document.body.appendChild(d);"+W(100)+"let b=d.querySelector('button'),t=d.querySelector('textarea'),m=d.querySelector('.me');"
      "return !!b.querySelector('svg.ik')+' '+b.textContent.trim()+' | '+t.value+' | '+m.textContent})()",
      r'^true Local \| 📍 nota \| 📍 minha$')
teste('NAVSTY', '7.96', 'Mapa do motorista: noturno também fora da navegação e em tela cheia (não volta ao claro); navegando: 3D e PT/EN; seta da curva com ponta', 'index.html?m=1',
      "(async()=>{setTab('map');R();"+W(300)+"let c=document.querySelector('#mapclip');NAVON=0;navStyle();let a=c.classList.contains('ndark')+' '+document.querySelectorAll('#nsty [data-ns]').length;NAVON=1;navStyle();let cls=c.classList.contains('ndark')+' '+c.classList.contains('ntilt')+' '+document.querySelectorAll('#nsty [data-ns]').length;"
      "let P=[[-21.2,-50.44],[-21.199,-50.44],[-21.198,-50.44],[-21.198,-50.439],[-21.198,-50.438]],A=navSeg(P,200,260),h=navHead(A);"
      "document.querySelector('[data-ns=t]').click();let t2=NTILT+' '+localStorage.eNtilt;document.querySelector('[data-ns=t]').click();NAVON=0;navStyle();"
      "return a+' | '+cls+' | '+A.length+' '+(h&&h.length)+' | '+t2+' | '+c.classList.contains('ndark')+' '+c.classList.contains('ntilt')})()",
      r'^true 1 \| true true 4 \| 3 3 \| false 0 \| true false$')
teste('MAPMISS', '7.96', 'Mapa do motorista avisa as paradas da viagem que não aparecem (sem local ou agendadas)', 'index.html?m=1',
      "(async()=>{"+MK+"S.items=[mk('A',1),mk('B',2,{c:null}),mk('C',3,{ag:'15:00'})];S.trip=[1,1];save();setTab('map');R();"+W(300)+"drawMap();let b=document.querySelector('#mmiss');return b?b.textContent.trim():'nada'})()",
      r'^(⚠️ ?)?2 paradas desta viagem fora do mapa$')
teste('NAVVOZ', '7.95', 'Voz da navegação: "Em 50 metros, vire à direita" e, com outra curva logo depois, "e logo na sequência, à esquerda"; em inglês "In 50 metres, turn right, then left"; a menos de 35 m, sem a distância', 'index.html',
      "(()=>{let r={m:'TURN_RIGHT',o:100,st:'Rua A'},l={m:'TURN_LEFT',o:160},f={m:'TURN_LEFT',o:400},ro={m:'ROUNDABOUT_RIGHT',o:300,ex:2};NVL='pt';let a=nvFala(r,52,l),b=nvFala(r,48,f),c=nvFala(r,290,l,1),d=nvFala(ro,55,null),z=nvFala(r,20,l),d1=nvFala({m:'ROUNDABOUT_LEFT',o:50,ex:1},50,null);NVL='en';let e=nvFala(r,50,l),g=nvFala(ro,50,null);NVL='pt';return [a,b,c,d,d1,e,g,z].join(' | ')})()",
      r'^Em 50 metros, vire à direita, e logo na sequência, à esquerda\. \| Em 50 metros, vire à direita\. \| Em 300 metros, vire à direita\. \| Em 50 metros, na rotatória, pegue a segunda saída\. \| Em 50 metros, na rotatória, pegue a primeira saída\. \| In 50 metres, turn right, then left\. \| In 50 metres, at the roundabout, take the second exit\. \| Vire à direita, e logo na sequência, à esquerda\.$')

teste('NAVAU', '7.97', 'Voz no iPhone: tocar Navegar/🔊/PT-EN liga o som mudo (voz como mídia) e a fala usa uma voz do idioma escolhido', 'index.html?m=1',
      "(async()=>{NVWA=false;let said=[];window.SpeechSynthesisUtterance=function(t){this.text=t};Object.defineProperty(window,'speechSynthesis',{configurable:true,value:{speaking:false,pending:false,cancel(){},getVoices(){return[{lang:'en-US',name:'Samantha'},{lang:'pt-BR',name:'Luciana'},{lang:'en-GB',name:'Daniel'}]},speak(u){said.push((u.voice&&u.voice.name)+':'+u.text)}}});HTMLMediaElement.prototype.play=function(){this.__p=1;return Promise.resolve()};window.nvClip=()=>Promise.reject(new Error('off'));NVOZ=1;navAudio(1);NVL='pt';navSay('Em 50 metros, vire à direita.');await new Promise(r=>setTimeout(r,60));NVL='en';navSay('In 50 meters, turn right.');await new Promise(r=>setTimeout(r,60));NVL='pt';"
      "return !!(NAU&&NAU.__p&&NAU.loop)+' | '+said.filter(x=>!/: $/.test(x)).join(' | ')})()",
      r'^true \| Luciana:Em 50 metros, vire à direita\. \| Daniel:In 50 meters, turn right\.$')

teste('VOZCLIP', '7.99', 'Voz em áudio gravado (funciona no iPhone): a fala é tocada em partes ("Em 50 metros," + "vire à direita" + "e logo na sequência, à esquerda"), na ordem, no idioma escolhido; poucas frases por idioma', 'index.html?m=1',
      "(async()=>{NVWA=false;let pl=[];HTMLMediaElement.prototype.play=function(){let a=this;if(!/^data:/.test(a.src))pl.push(a.src.replace(/^.*?clip:/,''));setTimeout(()=>a.onended&&a.onended(),5);return Promise.resolve()};window.nvClip=(L,t)=>Promise.resolve('https://x/clip:'+L+':'+t);let r={m:'TURN_RIGHT',o:100,st:'Rua A'},l={m:'TURN_LEFT',o:160};NVOZ=1;NVL='pt';navSay(nvFala(r,52,l),nvParts(r,52,l));await new Promise(z=>setTimeout(z,200));NVL='en';navSay(nvFala(r,290,null,1),nvParts(r,290,null,1));await new Promise(z=>setTimeout(z,200));NVL='pt';"
      "return pl.map(decodeURIComponent).join(' | ')+' | '+nvAll('pt').length+' '+nvAll('en').length})()",
      r'^pt:Em 50 metros, \| pt:vire à direita \| pt:e logo na sequência, \| pt:à esquerda \| en:In 300 metres, \| en:turn right \| \d+ \d+$')

teste('NAVGO', '7.99', 'Cartão da próxima parada tem o botão da van (ao lado do Waze): antes do "Saiu para entrega" pede para tocar nele; depois abre o mapa do app em navegação', 'index.html?m=1',
      "(async()=>{"+MK+"S.items=[mk('A',1),mk('B',2)];S.trip=[1,1];S.out=[0,0];save();R();dcOpen();"+W(200)+"let b=document.querySelector('#nextc [data-a=navgo]');if(!b)return 'sem botão';let t1=b.querySelector('img').getAttribute('src');b.click();let g=document.querySelector('#outg.on')?'pede saiu':'abriu direto';document.querySelector('#outgx').click();S.out[0]=Date.now();R();"+W(200)+"document.querySelector('#nextc [data-a=navgo]').click();"+W(300)+"return t1+' | '+g+' | '+TAB+' '+MEF+' '+document.body.classList.contains('dco')})()",
      r'^van\.png \| pede saiu \| map 1 false$')

teste('DCARD', '8.00', 'Motorista: a aba começa com o botão laranja e a lista; tocar na 1ª parada abre o cartão em tela cheia (✕ fecha); tocar em outra abre o cartão dela', 'index.html?m=1',
      "(async()=>{"+MK+"S.items=[mk('A',1),mk('B',2),mk('C',3)];S.trip=[1,1];S.out=[0,0];save();setTab('rotas');R();"+W(300)+"let top=!!document.querySelector('#nxtop .outtop'),vis=getComputedStyle(document.querySelector('#dcp')).display;let f=document.querySelector('#cols .it.nx');let lb=f?f.querySelector('.nxl').textContent:'';f.click();"+W(200)+"let op=getComputedStyle(document.querySelector('#dcp')).display,cx=document.querySelector('#dcp [data-a=dcx]').getBoundingClientRect();let hd=document.querySelector('#dct').textContent.trim();document.querySelector('#dcp [data-a=dcx]').click();"+W(100)+"let cl=getComputedStyle(document.querySelector('#dcp')).display;let q=[...document.querySelectorAll('#cols .it')].find(e=>!e.classList.contains('nx')&&/B|C/.test(e.textContent));q&&q.click();"+W(100)+"return top+' '+vis+' | '+lb+' | '+op+' '+(cx.top>=0&&cx.bottom<120)+' '+hd+' | '+cl+' '+getComputedStyle(document.querySelector('#dcp')).display})()",
      r'^true none \| Próxima parada · toque para abrir \| flex true 1 de 3 \| none flex$')

teste('SHFS', '8.00', 'Loja: Registrar todas abre o mapa em tela cheia para ver as rotas sendo montadas; botão ✕ Sair da tela cheia volta', 'index.html',
      "(async()=>{let b=document.querySelector('#fab')||document.querySelector('.fab');openF&&0;document.querySelector('[data-fm=\"2\"]')&&0;$('#inp').value='Rua Alfa, 120, Centro';$('#gob').click();"+W(600)+"let a=TAB+' '+document.body.classList.contains('mfs')+' '+getComputedStyle(document.querySelector('#shfx')).display;document.querySelector('#shfx').click();"+W(200)+"return a+' | '+document.body.classList.contains('mfs')})()",
      r'^map true flex \| false$')

teste('RPFIX', '8.00', 'Painéis (Ask AI etc.) em tela cheia: o topo com ✕ fica fixo e só o meio rola', 'index.html',
      "(async()=>{askOpen();"+W(200)+"let b=document.querySelector('#rpb');b.insertAdjacentHTML('afterbegin','<div style=\"height:3000px\"></div>');b.scrollTop=2000;"+W(100)+"let x=document.querySelector('#rpp [data-a=rpx]').getBoundingClientRect(),p=document.querySelector('#rpp').getBoundingClientRect();return (x.top>=0&&x.bottom<100)+' '+(b.scrollTop>1000)+' '+Math.round(p.height)+'='+innerHeight})()",
      r'^true true (\d+)=\1$')

teste('DCFIT', '8.01', 'Cartão do motorista sem barra de cima (sem ✕ e sem "Próxima parada") e compacto: cabe inteiro no iPhone com zoom (320×693), sem rolar; o tracinho do topo volta para a lista', 'index.html?m=1',
      "(async()=>{"+MK+"S.items=[mk('A',1,{bai:'Saudade'}),mk('B',2),mk('C',3)];S.trip=[1,1];S.out=[1,0];save();setTab('rotas');R();"+W(300)+"dcOpen();"+W(400)+"let b=document.querySelector('#dcb'),h='none',fit=document.querySelector('#nextc').getBoundingClientRect().bottom<=innerHeight-80;window.__h=Math.round(document.querySelector('#nextc').getBoundingClientRect().bottom);document.querySelector('#dcp [data-a=dcx]').click();"+W(100)+"return h+' '+fit+' '+document.body.classList.contains('dco')+' '+__h})()",
      r'^none true false \d+$', vh=693, vw=320)

teste('URGTAP', '8.02', 'Motorista toca numa entrega da lista e o cartão dela tem "★ Urgente"; tocando, ela vira a próxima parada (rota refeita)', 'index.html?m=1',
      "(async()=>{"+MK+"S.items=[1,2,3,4,5].map(k=>mk('P'+k,k));S.trip=[1,1];S.out=[true,false];save();setTab('rotas');R();"+W(600)+"let last=st(0).rt.slice(-1)[0];let row=[...document.querySelectorAll('#cols .it')].find(e=>e.dataset.id==last.id);row.click();"+W(200)+"let u=document.querySelector('#nextc [data-a=pri]');if(!u||document.querySelector('#nextc .b-ok').dataset.id!=last.id)return 'sem botão';let t1=u.textContent.trim();u.click();"+W(2500)+"return t1+' | '+(st(0).rt[0].id==last.id?'virou a próxima':'primeira='+st(0).rt[0].id)})()",
      r'^★ Urgente \| virou a próxima$')

# ---------- auditoria 2026-12-17 ----------
teste('LIMPM', '8.03', 'Horário "até 3" na lista = 15:00 (horário comercial), não 3 da manhã; "até 12h" continua 12:00', 'index.html',
      "(async()=>{S.items=[];save();openF();let ta=$('#inp');ta.value='Rua Tupi, 627, Centro, cliente Joao até 3\\nRua Aguapeí, 420, Centro, cliente Maria até 12h';"
      "for(let k=0;k<3&&!S.items.length;k++){gob0();"+W(300)+"}return S.items.map(i=>i.lim).join(',')})()", r'^900,720$')
teste('GOBVAZ', '8.03', 'Registrar todas com a caixa vazia não diz "Registradas" nem pula para o mapa', 'index.html',
      "(async()=>{S.items=[];save();openF();$('#inp').value='';$('#tmsg').textContent='';gob0();"+W(300)+"return /Registradas/.test($('#tmsg').textContent)?'falso sucesso':'ok'})()", r'^ok$')
teste('TRIPMAP', '8.03', 'Ask AI › Viagens no mapa: o mapa da viagem desenha (antes dava erro: TP/ti não existiam fora do initMap)', 'index.html',
      "(async()=>{"+MK+"let E=[];let d0=dErr;window.dErr=(w,e)=>{E.push(w+': '+e)};dErr=window.dErr;S.items=[mk('A',1,{done:1,doneTs:Date.now()}),mk('B',2)];S.trip=[1,1];S.out=[true,false];save();"
      "if(!$('#asktm')){let b=document.createElement('div');b.id='asktm';document.body.appendChild(b)}let T=tripsDay();if(!T.length)return 'sem viagem';tripMap(0);"+W(200)+"dErr=d0;"
      "return E.length?E.join(' | '):($('#askmap')?'ok':'sem mapa')})()", r'^ok$')

teste('BAKOK', '8.03', 'Importar backup: recusa arquivo que não é backup do app (ex.: cópia do Firebase) e aceita o "Baixar backup completo"', 'index.html',
      "[okBak({}),okBak([]),okBak({gc:{},cli:{}}),okBak({items:[],day:'x'}),okBak(JSON.parse(JSON.stringify(S)))].join(',')", r'^false,false,false,false,true$')

# ---------- v8.04 ----------
teste('VOZMIN', '8.04', 'Voz econômica: percorrendo 400 m até uma curva fala só 2 vezes (300 m e 50 m); rota recalculada não repete; chegada e "siga em frente" não falam', 'index.html?m=1',
      "(()=>{let said=[];navSay=t=>said.push(t);NVL='pt';let S1={},n={m:'TURN_RIGHT',o:400,p:'a'},x={m:'TURN_LEFT',o:440,p:'b'};for(let d=400;d>3;d-=11)nvCall(n,d,x,S1,0);for(let d=250;d>3;d-=11)nvCall({...n},d,{...x},S1,3);"
      "for(let d=39;d>3;d-=11)nvCall(x,d,null,S1,1);for(let d=400;d>3;d-=11){nvCall({m:'ARRIVE',o:900,p:'c'},d,null,S1,2);nvCall({m:'STRAIGHT',o:900,p:'d'},d,null,S1,2)}return said.join(' | ')})()",
      r'^Em 300 metros, vire à direita\. \| Em 50 metros, vire à direita, e logo na sequência, à esquerda\.$')
teste('CHEGOU', '8.04', 'Chegada na navegação: botão Entregue livre (nenhum botão do mapa por cima), abre as opções de assinatura/pagamento e, respondendo, a navegação segue para a próxima', 'index.html?m=1',
      "(async()=>{"+MK+"S.items=[mk('A',1,{pg:'ass',rua:'Avenida Do Fico',num:'906',cli:'Boi Gordo Restaurante'}),mk('B',2)];S.trip=[1,1];S.out=[true,false];save();setTab('map');let a=st(0).rt[0];MYP={la:a.c[0],lo:a.c[1],ac:5,sp:0,hd:0,ts:Date.now()};MEF=1;fsSet(1);navOn();drawMe();"+W(700)+
      "let b=document.querySelector('#navb .nvok'),r=b.getBoundingClientRect(),pin=$('#lg').style.cssText='display:none!important',livre=[.05,.5,.95].every(f=>b.contains(document.elementFromPoint(r.left+r.width*f,r.top+r.height/2)));b.click();"+W(200)+"let ab=$('#sheet').classList.contains('on')&&/assinou/.test($('#shT').textContent);document.querySelector('#shB [data-sh]').click();"+W(1500)+"drawMe();return [livre,ab,a.id!=meNext().id,!!NAVON].join()})()", r'^true,true,true,true$', vw=320, vh=693)
teste('CENTRO', '8.04', 'Centralizar volta sempre ao zoom padrão (16), mesmo depois de afastar o mapa com os dedos', 'index.html?m=1',
      "(async()=>{"+MK+"S.items=[mk('A',5)];S.trip=[1,1];S.out=[true,false];save();setTab('map');MYP={la:o[0],lo:o[1],ac:5,sp:9,hd:0,ts:Date.now()};MEF=1;fsSet(1);navOn();let Z=[];let sv=map.setView.bind(map);map.setView=(c,z,x)=>{Z.push(z);return sv(c,z,x)};NAVZO=-2.5;navOff();MEF=1;navOn();let a=Z.slice(-1)[0];NAVZO=-3;document.querySelector('[data-ns=\"c\"]').click();return a+' '+Z.slice(-1)[0]+' '+NAVZO})()", r'^16 16 0$')
teste('STOPLOG', '8.04', 'Tempo parado não se perde quando a viagem fecha (inclusive na última parada, que não tem saída medida)', 'index.html?m=1',
      "(async()=>{"+MK+"let n=Date.now();S.items=[mk('A',1,{done:1,arr:n-9e5,doneTs:n-7e5,dep:n-6.6e5}),mk('B',2,{done:1,arr:n-4e5,doneTs:n-1e5})];S.trip=[1,1];S.out=[true,false];S.day=today();closeTrip(0,0);let x=stopStats(stopToday());return S.log.length+' '+x.n+' '+Math.round(x.avg)})()", r'^2 2 270$')
teste('NAO1', '8.04', '"1 não" na viagem: não conta falha de outro dia nem entrega que depois foi feita; conta a falha real de hoje', 'index.html',
      "(()=>{"+MK+"let D=today();S.day=D;S.items=[];S.hist=[{day:D,drv:0,trip:1,ak:'h1',ts:Date.now()}];S.log=[{...mk('X',1),day:'2020-01-01',ne:{t:1,r:'Ausente'},ak:'v'},{...mk('Y',2),day:D,done:1,doneTs:1,ne:{t:1,r:'Fechado'},ak:'h2'},{...mk('Z',3),day:D,done:1,doneTs:1,ak:'h1'}];let a=/\\d não entregues?<\\/span>/.test(tripsHtml());S.items=[mk('W',4,{ne:{t:1,r:'Ausente'},rd:2})];return a+' '+/1 não entregue<\\/span>/.test(tripsHtml())})()", r'^false true$')
teste('JUNTAR', '8.04', 'Ask AI: juntar as viagens do dia no mesmo mapa, uma cor por viagem, dá para tirar e pôr; outro dia também', 'index.html',
      "(async()=>{"+MK+"let D=today();S.day=D;S.items=[];S.hist=[1,2,3].map(t=>({day:D,drv:0,trip:t,ak:'h'+t,ts:Date.now(),km:5}));S.log=[1,2,3].flatMap(t=>[1,2].map(k=>({...mk('T'+t+k,k),day:D,done:1,doneTs:k,ak:'h'+t})));S.hist.push({day:'2026-12-01',drv:0,trip:1,ak:'old',ts:1});S.log.push({...mk('O',1),day:'2026-12-01',done:1,ak:'old'});askOpen();askTrips();document.querySelector('.askj').click();"+W(500)+
      "let a=$('#asktm').textContent;document.querySelector('.asktc [data-tk=\"1\"]').click();"+W(100)+"let b=$('#asktm').textContent;let d=document.querySelector('.askd');d.value='2026-12-01';d.onchange({target:d});return /3 viagens juntas6 paradas/.test(a)+' '+/6 de 6 paradas/.test(a)+' '+/2 viagens juntas4 paradas/.test(b)+' '+document.querySelectorAll('.asktc [data-tk]').length+' '+tripsDay().length})()", r'^true true true 1 3$')
teste('FOTO1', '8.04', 'Uma entrega: foto do recibo preenche os campos para conferir', 'index.html',
      "(async()=>{TOK=TOK||{};openF();window.tok=async()=>'x';await phOne(new File([new Uint8Array(10)],'r.jpg',{type:'image/jpeg'})).catch(e=>0);aiImg=async()=>'x';await phOne(new File([new Uint8Array(2000)],'r.jpg',{type:'image/jpeg'}));return [$('#rua').value,$('#num').value,$('#bai').value,$('#cli').value].join('|')+' '+/Foto lida/.test($('#ph1st').textContent)})()", r'^Rua Humaitá\|835\|Vila Mendonça\|Oral Unic true$')
teste('NALOJA', '8.04', 'Com viagem já feita mostra "Dia em andamento"; "Voltando" vira botão e, tocando, o motorista fica na loja pronto para a próxima', 'index.html',
      "(async()=>{"+MK+"let D=today();S.day=D;S.items=[];S.trip=[3,1];S.out=[false,false];S.ret=[Date.now()-6e5,0];S.hist=[1,2].map(t=>({day:D,drv:0,trip:t,n:1,ak:'h'+t,ts:Date.now()-6e5}));S.log=[1,2].map(t=>({...mk('T'+t,t),day:D,done:1,doneTs:1,ak:'h'+t}));save();R();let a=/Dia em andamento/.test($('#home').textContent)&&!/Comece o dia/.test($('#home').textContent),n=document.querySelectorAll('#home .dback').length;setTab('rotas');R();let b=document.querySelector('#cols .dback');if(!b)return 'sem botão';b.click();"+W(700)+"return a+' '+n+' '+S.ret[0]+' '+document.querySelectorAll('.dback').length+' '+/pronto para a Viagem 3/.test($('#cols').textContent)})()", r'^true 1 0 0 true$')
teste('FECHADA', '8.04', 'Ruas fechadas do TomTom aparecem no mapa (só categoria 8)', 'index.html',
      "(()=>{let n=[],pl=L.polyline;L.polyline=(p,o)=>{n.push(p[0].join());return pl(p,o)};let g=t=>({geometry:{type:'LineString',coordinates:[[-50.44,-21.2],[-50.45,-21.21]]},properties:{iconCategory:t,from:'A',to:'B'}});closDraw([g(8),g(6)]);L.polyline=pl;return n.length+' '+n[0]})()", r'^2 -21\.2,-50\.44$')

teste('MAPMAX', '8.05', 'Viagens no mapa: botão Tela cheia leva o mapa para cima de tudo e o botão Fechar (ou Esc) devolve ao lugar', 'index.html',
      "(async()=>{"+MK+"let D=today();S.day=D;S.items=[];S.hist=[1,2].map(t=>({day:D,drv:0,trip:t,ak:'h'+t,ts:Date.now(),km:5}));S.log=[1,2].flatMap(t=>[1,2].map(k=>({...mk('T'+t+k,k),day:D,done:1,doneTs:k,ak:'h'+t})));askOpen();askTrips();document.querySelector('.asktc [data-tk=\"0\"]').click();"+W(300)+
      "let m=()=>document.querySelector('.askmap'),a=m().parentNode.id;document.querySelector('.amx').click();"+W(200)+"let f=m().classList.contains('full')&&m().parentNode==document.body&&document.querySelector('.amx').textContent.includes('Fechar')&&getComputedStyle(m()).position=='fixed';document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape'}));"+W(200)+
      "let b=!m().classList.contains('full')&&m().parentNode.id==a;document.querySelector('.askj').click();"+W(300)+"document.querySelector('.amx').click();"+W(100)+"let c=m().classList.contains('full');document.querySelector('.amx').click();return f+' '+b+' '+c+' '+!m().classList.contains('full')})()", r'^true true true true$')

teste('MAPEXP', '8.06', 'Mapa em tela cheia: escolher o dia e várias viagens (de dias diferentes) e juntar no mesmo mapa; Todas do dia; Limpar; Fechar volta ao normal', 'index.html',
      "(async()=>{"+MK+"let D=today(),O=new Date(Date.now()-3*864e5),Y=O.getFullYear()+'-'+String(O.getMonth()+1).padStart(2,'0')+'-'+String(O.getDate()).padStart(2,'0');S.day=D;S.items=[];S.hist=[];S.log=[];for(const [dy,n] of [[D,2],[Y,3]])for(let t=1;t<=n;t++){S.hist.push({day:dy,drv:0,trip:t,ak:dy+'_'+t,ts:Date.now(),km:5});for(let k=1;k<=2;k++)S.log.push({...mk('T'+dy+t+k,k),day:dy,done:1,doneTs:k,ak:dy+'_'+t})}askOpen();askTrips();document.querySelector('.asktc [data-tk=\"0\"]').click();"+W(300)+
      "document.querySelector('.amx').click();"+W(600)+"let p=()=>document.querySelector('.amp'),a=!!p()&&AMS.size==1&&p().querySelectorAll('.amd option').length>=2;document.querySelector('[data-am=all]').click();let b=AMS.size;let s=p().querySelector('.amd');s.value=Y;s.dispatchEvent(new Event('change',{bubbles:true}));"+W(400)+"document.querySelector('[data-am=all]').click();let c=AMS.size,d=p().querySelectorAll('.amc [data-am=t].on').length;document.querySelector('[data-am=none]').click();let z=AMS.size;document.querySelector('[data-am=t][data-j=\"1\"]').click();let w=AMS.size;document.querySelector('.amx').click();"+W(300)+"return [a,b,c,d,z,w,!document.querySelector('.askmap.full'),!!document.querySelector('.askmap')].join()})()", r'^true,2,5,3,0,1,true,true$')

teste('MAPRUA', '8.06', 'Mapa em tela cheia: a linha de cada viagem segue as ruas (rota TomTom loja → paradas na ordem feita → loja), não retas', 'index.html',
      "(async()=>{"+MK+"let D=today();S.day=D;S.items=[];S.hist=[{day:D,drv:0,trip:1,ak:'h1',ts:Date.now(),km:5}];S.log=[1,2,3].map(k=>({...mk('T'+k,k),day:D,done:1,doneTs:k,ak:'h1'}));askOpen();askTrips();document.querySelector('.asktc [data-tk=\\\"0\\\"]').click();"+W(300)+"window.__PL.length=0;document.querySelector('.amx').click();"+W(1500)+"let n=window.__PL.filter(x=>x.p.length>6).length;return n>0?'ruas':'retas '+window.__PL.map(x=>x.p.length).join()})()", r'^ruas$')

teste('MAPLINHA', '8.07', 'Escolha as viagens: cada viagem ocupa uma linha só (nome e paradas lado a lado)', 'index.html',
      "(async()=>{"+MK+"let D=today();S.day=D;S.items=[];S.hist=[1,2].map(t=>({day:D,drv:0,trip:t,ak:'h'+t,ts:Date.now(),km:5}));S.log=[1,2].flatMap(t=>[1,2].map(k=>({...mk('T'+t+k,k),day:D,done:1,doneTs:k,ak:'h'+t})));askOpen();askTrips();document.querySelector('.asktc [data-tk=\"0\"]').click();"+W(300)+"document.querySelector('.amx').click();"+W(600)+"let b=[...document.querySelectorAll('.amc [data-am=t]')];return String(b.length>=2&&b.every(x=>x.getBoundingClientRect().height<46&&x.scrollWidth<=x.clientWidth+1))})()", r'^true$')

teste('MAPZOOM', '8.08', 'Os 4 mapas das viagens (no card, juntas, tudo em 1 e tela cheia) dão zoom em passos de 1/4 de nível (≈1,2× por toque em +)', 'index.html',
      "(()=>{let t=[...document.scripts].map(x=>x.textContent).join('\\n');let a=t.split('ASKM=').filter(x=>/^(window\\.)?(L|W)\\.map\\(/.test(x));return a.length+' '+a.filter(x=>/zoomSnap:\\.25,zoomDelta:\\.25/.test(x.slice(0,200))).length})()", r'^4 4$')

teste('MARCA', '8.09', 'Marca Entrega Certeira: título, logo e nome no topo, cor do fundo #0B1026 e o topo cabe em 320 px sem sair da tela', 'index.html',
      "(async()=>{"+W(300)+"let w=document.querySelector('header .brand .wm'),l=document.querySelector('header .logo img'),bg=getComputedStyle(document.documentElement).getPropertyValue('--bg').trim().toUpperCase(),h=document.querySelector('header.ab');return [document.title,!!(w&&w.complete&&w.naturalWidth),!!(l&&l.complete&&l.naturalWidth),bg,h.scrollWidth<=h.clientWidth+1].join('|')})()", r'^Entrega Certeira\|true\|true\|#0B1026\|true$', vw=320)

teste('MAPAUTO', '8.11', 'Perguntar à IA › Viagens no mapa: tocar numa viagem abre o mapa direto em tela cheia', 'index.html',
      "(async()=>{"+MK+"let D=today();S.day=D;S.items=[];S.hist=[{day:D,drv:0,trip:1,ak:'h1',ts:Date.now(),km:5}];S.log=[1,2,3].map(k=>({...mk('T'+k,k),day:D,done:1,doneTs:k,ak:'h1'}));askOpen();askTrips();window.__AUTOFS=1;document.querySelector('.asktc [data-tk=\\\"0\\\"]').click();"+W(500)+"return String(!!document.querySelector('.askmap.full'))})()", r'^true$')

teste('IAROTA', '8.12', 'Ask AI: o app calcula os km das viagens e as mesmas entregas numa viagem só (melhor ordem), e a viagem única nunca é maior', 'index.html',
      "(async()=>{"+MK+"let D=today();S.day=D;S.items=[];S.hist=[];S.log=[1,2,3,4,5,6].map(k=>({...mk('R'+k,k),day:D,done:1,doneTs:k,trip:k<4?1:2,ak:'h'+(k<4?1:2)}));"
      "let t=await aiRoutes(D,0),m=t.match(/TOTAL ([\\d,]+) km/),u=t.match(/VIAGEM SÓ[^:]*: ([\\d,]+) km/),f=v=>+v.replace(',','.');return (m&&u&&f(u[1])<=f(m[1])&&/2 viagens/.test(t)&&/Ordem da viagem única: 1\\./.test(t))?'ok':t.slice(0,300)})()", r'^ok$')
teste('IACALC', '8.12', 'IA pede um cálculo (CALCULAR: {...}), o app faz a conta e pergunta de novo com o resultado', 'index.html',
      "(async()=>{"+MK+"let D=today();S.day=D;S.items=[];S.hist=[];S.log=[1,2,3].map(k=>({...mk('C'+k,k),day:D,done:1,doneTs:k,trip:1,ak:'c1'}));let n=0,last='',oc=window.aiCall;"
      "window.aiCall=async(t)=>{n++;last=t;return n==1?{resposta:'CALCULAR: {\"dia\":null,\"motorista\":1,\"viagens\":null,\"enderecos\":null}'}:{resposta:'pronto'}};"
      "try{let d=await aiSmart('pergunta','ctx');return n+' '+d.resposta+' '+/RESULTADO DO CÁLCULO[\\s\\S]*Motorista 1/.test(last)}finally{window.aiCall=oc}})()", r'^2 pronto true$')
teste('IADIA', '8.12', 'IA entende o dia da pergunta (ontem, data)', 'index.html',
      "(()=>{let y=new Date();y.setDate(y.getDate()-1);let iso=y.getFullYear()+'-'+String(y.getMonth()+1).padStart(2,'0')+'-'+String(y.getDate()).padStart(2,'0');return [aiDay('quantos km ontem?')==iso,aiDay('km yesterday')==iso,aiDay('hoje')==S.day].join(' ')})()", r'^true true true$')

teste('FORMFS', '8.13', 'Botão + abre a Nova entrega em tela cheia e tudo cabe sem rolar até Registrar entrega (iPhone 320×693)', 'index.html',
      "(async()=>{openF();"+W(600)+"let f=document.querySelector('#fsheet .fsc'),g=document.querySelector('#go').getBoundingClientRect(),r=f.getBoundingClientRect();return [Math.round(r.top)==0&&Math.round(r.height)==innerHeight,g.bottom<=innerHeight,f.scrollHeight<=f.clientHeight+1].join(' ')})()", r'^true true true$', vw=320, vh=693)
teste('PGSIZE', '8.13', 'Campo Pagamento (Assinar) com a mesma largura do campo de cima', 'index.html',
      "(async()=>{openF();"+W(500)+"let a=document.querySelector('#pg').getBoundingClientRect(),b=document.querySelector('#lim').getBoundingClientRect(),c=document.querySelector('#bai').getBoundingClientRect();return [Math.abs(a.width-b.width)<2,Math.abs(a.width-c.width)<2,Math.abs(a.left-b.left)<2].join(' ')})()", r'^true true true$', vw=320, vh=693)
teste('AIINS', '8.13', 'Pedido escrito na caixa (limpe/deixe só rua e CEP) é reconhecido como pedido e não como endereço; CEP pede busca nos Correios', 'index.html',
      "[AIINS.test('limpe a lista e deixe só a rua e o CEP'),AIINS.test('give me only street and number'),AIINS.test('Rua Paraguai, 306'),AICEPW.test('only street and CEP'),aiAddr('Rua Teste, 306, Centro, Birigui, cliente Fulano').cid].join(' ')", r'^true true false true Birigui$')

teste('HOJEASK', '8.14', 'Tela Hoje tem o botão Ask AI (abre a mesma conversa do Mais) e o texto novo do botão', 'index.html',
      "(async()=>{setTab('hoje');"+W(300)+"let b=document.querySelector('[data-a=askopen]');if(!b)return 'sem botão';b.click();"+W(300)+"return [!!document.querySelector('#askmsgs'),/Faça qualquer análise/.test(b.textContent)].join(' ')})()", r'^true true$')
teste('ROTAS', '8.17', 'Depois de registrar várias entregas, o app abre o Mapa em tela cheia (decisão do Renato; volta ao 8.00)', 'index.html',
      "(()=>{let t=[...document.scripts].map(x=>x.textContent).join('\\n');return /Registradas\\. Montando as rotas…/.test(t)&&/SHFS=1;setTab\\(\"map\"\\);scrollTo\\(0,0\\);toast\\(\"Registradas/.test(t)?'ok':'não'})()", r'^ok$')
teste('HERE', '8.14', 'Longe da loja, a cidade vazia vira a cidade onde o celular está', 'index.html',
      "(()=>{let o=HERE;hereSet({c:[-22.9,-47.06],n:'Campinas',k:'campinas',uf:'SP',cc:'BR',ts:Date.now()});let r=hereCid()+' '+document.querySelector('#cid').placeholder;hereSet(o);return r})()", r'^Campinas Campinas$')

teste('IDIOMA', '8.15', 'Idioma do app: em inglês os textos principais trocam (tradutor), em português nada muda', 'index.html',
      "[i18t('Registrar entrega'),i18t('Motorista 1 · Viagem 2'),i18t('Amanhã — dom 20/12'),i18t('Rua Hoje 12'),LANG,!!document.querySelector('.langsw [data-lang=en]')].join('|')", r'^Add delivery\|Driver 1 · Trip 2\|Tomorrow — Sun 20/12\|\|pt\|true$')

teste('NOMOVE', '8.16', 'Otimizar a rota / marcar urgente só reordena: as 8 paradas do Motorista 1 continuam com ele (antes viravam 5 e 3 iam para o Motorista 2)', 'index.html',
      "(async()=>{"+MK+"S.day=today();let r=[];for(const pri of [false,true]){S.items=[1,2,3,4,5,6,7,8].map(k=>mk('A'+k,k,{c:[o[0]+(k%2?.012:-.012)*(k/3)+.002*k,o[1]+.01*(k%4)-.015],pri:pri&&k<=3}));S.out=[false,false];S.trip=[1,1];S.hist=[];S.log=[];reopt([0]);"+W(1500)+"r.push(S.items.filter(i=>i.drv==0&&cur(i)).length)}return r.join()})()", r'^8,8$')

teste('NAVREST', '8.18', 'Navegação: km/min de baixo diminuem chegando perto; rua, número e cliente inteiros; faixas coladas no topo e no fim da tela (320 px)', 'index.html?m=1',
      "(async()=>{"+MK+"S.items=[mk('A',5,{rua:'Rua Professor Ademar Rodrigues de Aguiar',num:'1234',cli:'Cliente de Nome Bem Comprido Ltda'})];S.trip=[1,1];S.out=[true,false];save();setTab('map');MYP={la:o[0],lo:o[1],ac:5,sp:9,hd:0,ts:Date.now()};MEF=1;fsSet(1);navOn();drawMe();"+W(900)+"let x=meNext(),m=[o[0]+(x.c[0]-o[0])*.8,o[1]+(x.c[1]-o[1])*.8];MEL={id:x.id,pts:[o,x.c],km:4,min:8,ins:[],from:o,ts:Date.now(),st0:''};let g=()=>document.querySelector('#mebar small').textContent,meio=p=>{MYP={...MYP,la:p[0],lo:p[1],ts:Date.now()};meUI();return parseFloat(g().split('·')[1])*(g().split('·')[1].includes('km')?1000:1)};let a=meio(o),b=meio(m),e=document.querySelector('#mebar'),r=e.getBoundingClientRect(),n=document.querySelector('#navb'),t=e.textContent;return [a>b,t.includes('Aguiar, 1234'),t.includes('Ltda'),Math.abs(innerHeight-r.bottom)<2,r.left<1,!n||n.getBoundingClientRect().top<2,document.documentElement.scrollWidth<=innerWidth].join()})()", r'^true,true,true,true,true,true,true$')

teste('CARDROT', '8.19', 'Loja: o cartão do motorista com as paradas (e Apagar entregas) fica em Rotas, não mais embaixo do Mapa', 'index.html',
      "(async()=>{"+MK+"S.day=today();S.items=[mk('A',1),mk('B',2),mk('N',3,{rd:2})];S.trip=[1,1];S.out=[true,false];save();document.querySelector('[data-tab=rotas]').click();R();"+W(300)+"let v=document.querySelector('#v-rotas'),m=document.querySelector('#v-map');return [v.querySelectorAll('.it[data-id]').length,!!v.querySelector('[data-a=selon]'),m.querySelectorAll('.it').length,document.documentElement.scrollWidth<=innerWidth].join()})()", r'^3,true,0,true$')

teste('MAPFS', '8.19', 'Mapa sempre abre em tela cheia com a rota atual inteira; ✕ Sair volta; tocar Mapa de novo abre cheia; outra aba desliga', 'index.html',
      "(async()=>{"+MK+"S.day=today();S.items=[mk('A',1),mk('B',2)];S.trip=[1,1];save();MV='nx';let F=0,fb=map.fitBounds.bind(map);map.fitBounds=(...a)=>{F++;return fb(...a)};let fs=()=>document.body.classList.contains('mfs'),tab=x=>document.querySelector('[data-tab='+x+']').click();tab('map');"+W(700)+"let r=[fs(),MV,F>0,getComputedStyle(document.querySelector('#shfx')).display];document.querySelector('#shfx').click();r.push(fs());tab('map');r.push(fs());setTab('rotas');r.push(fs());return r.join()})()", r'^true,cur,true,flex,false,true,false$')

teste('MAPFSM', '8.19', 'Motorista: o Mapa abre em tela cheia sem começar a navegar, e o ✕ sai da tela cheia', 'index.html?m=1',
      "(async()=>{"+MK+"S.day=today();S.items=[mk('A',1),mk('B',2)];S.trip=[1,1];save();document.querySelector('[data-tab=map]').click();"+W(700)+"let fs=()=>document.body.classList.contains('mfs'),r=[fs(),!!NAVON,!!MEF];document.querySelector('#mebar .mfsx').click();"+W(100)+"r.push(fs());return r.join()})()", r'^true,false,false,false$')

teste('TUDO1', '8.19', 'Viagens no mapa › Tudo em 1 viagem: junta todas as paradas (sem repetir), desenha e compara km e tempo pelas ruas; tocar numa viagem volta ao normal', 'index.html',
      "(async()=>{"+MK+"let D=today();S.day=D;S.items=[];S.hist=[1,2,3].map(t=>({day:D,drv:0,trip:t,ak:'h'+t,ts:Date.now(),km:5}));S.log=[1,2,3].flatMap(t=>[1,2].map(k=>({...mk('T'+t+k,k*2+t),day:D,done:1,doneTs:k,ak:'h'+t})));askOpen();askTrips();document.querySelector('.ask1').click();let e=document.querySelector('#onet').textContent.includes('Calculando');"+W(1500)+"let c=[...document.querySelectorAll('.one tr')].map(r=>[...r.cells].map(x=>x.textContent)),n=x=>parseFloat(x.replace(',','.')),z=[e,c[1][0],document.querySelectorAll('#onel li').length,n(c[2][1])<n(c[1][1]),Math.abs(n(c[1][1])-n(c[2][1])-n(c[3][1]))<.11,c[3][0],document.querySelector('#onet p').textContent.startsWith('Pelas ruas')];document.querySelector('.asktc [data-tk=\"0\"]').click();z.push(!document.querySelector('.one'),!document.querySelector('.ask1.on'));return z.join('|')})()", r'^true\|Como foi \(3 viagens\)\|6\|true\|true\|Economia\|true\|true\|true$')

teste('CARDMAPA', '8.20', 'Chegou: o cartão da entrega abre no mapa (endereço, cliente, pagamento, Entregue, Não entregue, Estou aqui); não pisca com o GPS; Não entregue abre os motivos e segue navegando para a próxima', 'index.html?m=1',
      "(async()=>{"+MK+"S.day=today();S.items=[mk('A',1,{pg:'din',vl:30,tr:50,cli:'Cliente Exemplo'}),mk('B',4)];S.trip=[1,1];S.out=[true,false];save();setTab('map');let a=st(0).rt[0],at=m=>{MYP={la:a.c[0]+m/111200,lo:a.c[1],ac:5,sp:0,hd:0,ts:Date.now()};drawMe()};MYP={la:a.c[0],lo:a.c[1],ac:5,sp:0,hd:0,ts:Date.now()};MEF=1;fsSet(1);navOn();at(5);"+W(500)+
      "document.querySelector('#lg').style.cssText='display:none!important';let q=x=>document.querySelector('#navb '+x),t=document.querySelector('#navb').textContent,z=[t.includes(a.cli),/COBRAR EM DINHEIRO/.test(t),!!q('.nvok'),!!q('.nvhe')],no=q('.nvno');at(9);z.push(q('.nvno')===no);at(60);z.push(!!q('.nvno'));at(120);z.push(!q('.nvno'));at(5);q('.arrm').click();z.push(!q('.nvhe')&&!!q('.nvno'));q('.nvno').click();"+W(150)+"z.push(document.querySelector('#sheet').classList.contains('on'));document.querySelector('#shB [data-sh]').click();"+W(400)+"drawMe();z.push(!!a.ne||!!S.items.find(i=>i.id==a.id).ne,meNext().id!=a.id,!!NAVON,TAB=='map');return z.join()})()", r'^(true,){12}true$', vw=320, vh=693)

teste('LADO', '8.20', 'Navegação: botões do lado ficam entre a faixa de cima e o painel de baixo, sem cobrir nada (320×693), também com o cartão diminuído', 'index.html?m=1',
      "(async()=>{"+MK+"S.day=today();S.items=[mk('A',5,{rua:'Rua Professor Ademar Rodrigues de Aguiar',num:'1234',cli:'Cliente Bem Comprido Ltda'})];S.trip=[1,1];S.out=[true,false];save();setTab('map');MYP={la:o[0],lo:o[1],ac:5,sp:9,hd:0,ts:Date.now()};MEF=1;fsSet(1);navOn();drawMe();"+W(1500)+"drawMe();let R=e=>e.getBoundingClientRect(),ck=()=>{let B=[...document.querySelectorAll('#trb,#ovb,#lgb,#nsty button')].filter(e=>e.offsetParent).map(R).sort((x,y)=>x.top-y.top),t=R(document.querySelector('#navb')).bottom,m=R(document.querySelector('#mebar')).top;return B.length+':'+B.every((r,i)=>r.top>=t&&r.bottom<=m&&(!i||r.top>=B[i-1].bottom-1))};let a=ck(),x=meNext();MYP={...MYP,la:x.c[0],lo:x.c[1],ts:Date.now()};drawMe();let b=ck();document.querySelector('.arrm').click();return a+' '+b+' '+ck()})()", r'^[56]:true 0:true [56]:true$', vw=320, vh=693)

teste('SEMPLAYER', '8.21', 'Tela bloqueada sem player de música: a voz da navegação toca pelo Web Audio, em ordem, sem nenhum <audio>; ao sair da navegação o som para', 'index.html?m=1',
      "(async()=>{let el=0,st=[];HTMLMediaElement.prototype.play=function(){el++;return Promise.resolve()};let w=n=>{let N=800*n,b=new Uint8Array(44+N),v=new DataView(b.buffer),t=(o,x)=>[...x].forEach((c,i)=>b[o+i]=c.charCodeAt(0));t(0,'RIFF');v.setUint32(4,36+N,true);t(8,'WAVEfmt ');v.setUint32(16,16,true);v.setUint16(20,1,true);v.setUint16(22,1,true);v.setUint32(24,8000,true);v.setUint32(28,8000,true);v.setUint16(32,1,true);v.setUint16(34,8,true);t(36,'data');v.setUint32(40,N,true);b.fill(128,44);return URL.createObjectURL(new Blob([b]))},U={a:w(1),b:w(2)};window.nvClip=(L,t)=>U[t]?Promise.resolve(U[t]):Promise.reject(1);let S0=AudioBufferSourceNode.prototype.start;AudioBufferSourceNode.prototype.start=function(){if(!this.loop)st.push(this.buffer.duration.toFixed(1));return S0.call(this)};NVOZ=1;navAudio(1);navSay('a b',['a','b']);"+W(900)+"let on=AC.state;navOff();"+W(200)+"return [NVWA,el,NAU,NVA,st.join('+'),on,AC.state].join()})()", r'^true,0,,,0\.1\+0\.2,running,suspended$')

teste('VANBT', '8.22', 'Botão da van em qualquer cartão do motorista: navega até a entrega tocada (não a 1ª), sem mudar a ordem; marcada Entregue ou Não entregue, volta à ordem normal', 'index.html?m=1',
      "(async()=>{"+MK+"S.day=today();S.items=[mk('A',1),mk('B',3),mk('C',5)];S.trip=[1,1];S.out=[Date.now(),false];save();MYP={la:o[0],lo:o[1],ac:5,sp:5,hd:0,ts:Date.now()};R();"+W(1600)+"let L=st(0).rt.map(i=>i.id),y=st(0).rt[1],z=[],q=x=>document.querySelector(x);XP=y.id;R();let b=q('.it[data-id=\"'+y.id+'\"] [data-a=navgo]');z.push(!!b&&!!b.querySelector('img[src=\"van.png\"]'),b.parentNode.scrollWidth<=b.parentNode.clientWidth+1);b.click();"+W(1500)+"drawMe();z.push(meNext().id==y.id,!!NAVON,q('#mebar').textContent.includes(y.rua),!!MEL&&MEL.id==y.id,st(0).rt.map(i=>i.id).join()==L.join());y=S.items.find(i=>i.id==y.id);y.done=1;y.doneTs=Date.now();save();R();z.push(meNext().id==st(0).rt[0].id&&meNext().id!=y.id);let c=S.items.find(i=>i.id==st(0).rt[1].id);navGo(c.id);notDel(c);document.querySelector('#shB [data-sh]').click();"+W(300)+"z.push(meNext().id==st(0).rt[0].id&&meNext().id!=c.id);return z.join()})()", r'^(true,){8}true$', vw=320, vh=693)

H823 = "let tap=(a,id)=>{let b=document.createElement('button');b.dataset.a=a;if(id)b.dataset.id=id;document.body.appendChild(b);b.click();b.remove()},ord=(n)=>st(0,0,n||0).rt.map(i=>i.id).join(''),sh=k=>document.querySelectorAll('#shB [data-sh]')[k].click(),I=id=>S.items.find(i=>i.id==id);S.day=today();S.trip=[1,1];S.out=[false,false];"
teste('URNUM', '8.23', 'Urgentes numeradas: a nova entra por último entre as urgentes; escolher 1º muda a rota de verdade; tirar uma renumera; vale também com o motorista na rua', 'index.html',
      "(async()=>{"+MK+H823+"S.items=[mk('A',1),mk('B',2),mk('C',3),mk('D',4),mk('E',5)];save();setTab('rotas');R();let z=[];for(const x of ['C','A','E']){tap('pri',x);"+W(150)+"while(REOB)await new Promise(r=>setTimeout(r,100));"+W(200)+"}z.push(ord().slice(0,3));let b=document.querySelector('.it[data-id=E] .urn');z.push(b.textContent.replace(/\\s+/g,' ').trim());b.click();sh(0);"+W(200)+"z.push(ord().slice(0,3));I('E').done=1;I('E').doneTs=Date.now();S.out[0]=true;save();R();z.push(ord().slice(0,2));S.from=[{la:o[0]+.03,lo:o[1]+.03,ts:Date.now()+1,t:1,day:S.day}];R();z.push(ord().slice(0,2));tap('pri','C');"+W(200)+"z.push(ord()[0],[...document.querySelectorAll('#cols .urn')].map(x=>x.textContent.trim()).join('+'));return z.join('|')})()", r'^CAE\|! URGENTE 3º ▾\|ECA\|CA\|CA\|A\|! URGENTE$')

teste('TROCAV', '8.23', 'Passar da viagem atual para a próxima e trazer de volta, com desfazer; a última que falta não sai; com o motorista na rua pergunta se o pacote já está na van', 'index.html?m=1',
      "(async()=>{"+MK+H823+"S.items=[mk('A',1),mk('B',2),mk('N',4,{rd:2,hold:2})];save();setTab('rotas');XP='B';R();let z=[!!document.querySelector('.it[data-id=B] [data-a=tonx]')||!!document.querySelector('#nextc [data-a=tonx]')];tap('tonx','B');z.push(rdOf(I('B')),ord(),ord(1).length);document.querySelector('#tund').click();z.push(rdOf(I('B')));tap('tonx','B');tap('tonx','A');z.push(rdOf(I('A')));tap('tocur','N');z.push(rdOf(I('N')),!I('N').lc);S.out[0]=true;save();tap('tocur','B');z.push(document.querySelector('#sheet').classList.contains('on'));sh(0);z.push(rdOf(I('B')),!!(S.from&&S.from[0]));return z.join()})()", r'^true,2,A,2,1,1,1,true,true,1,false$')

teste('ROTASV', '8.23', 'Rotas salvas: salva a rota (sem valores), carrega na ordem salva só os marcados, não repete quem já está na lista, desfaz, renomeia e apaga; o botão Otimizar solta a ordem', 'index.html',
      "(async()=>{"+MK+H823+"RTS.d={};S.items=[mk('A',5,{pg:'din',vl:30}),mk('B',1),mk('C',3),mk('D',2)];save();setTab('rotas');R();let q1=x=>document.querySelector(x),z=[!!q1('[data-a=rtsave]')];q1('[data-a=rtsave]').click();q1('#rtn').value='Terça Teste';q1('[data-a=rtok]').click();"+W(300)+"let k=Object.keys(RTS.d)[0],v=RTS.d[k];z.push(v.n,v.L.length,/vl|pg/.test(JSON.stringify(v.L)));v.L=['A','B','C','D'].map(x=>v.L.find(i=>i.cli=='Cliente '+x)||v.L.find(i=>i.rua.endsWith(x)));let want=v.L.map(i=>i.rua+i.num);S.items=S.items.filter(i=>i.id=='A');save();R();q1('[data-a=rtlist]').click();"+W(200)+"q1('.rtu').click();let c=[...document.querySelectorAll('.rts input')];z.push(c.map(x=>+x.checked).join(''));c[0].checked=true;S.items=[];c[3].click();q1('[data-a=rtadd]').click();"+W(300)+"z.push(S.items.length,st(0).rt.map(i=>i.rua+i.num).join()==want.slice(0,3).join(),S.items.every(i=>i.c&&i.drv===0&&!i.vl));reopt([0]);z.push(S.items.every(i=>!i.so));while(REOB)await new Promise(r=>setTimeout(r,100));q1('[data-a=rtlist]').click();q1('[data-a=rtren]').click();q1('#rtn').value='Quarta';q1('[data-a=rtok]').click();z.push(rtAll()[0].n);q1('[data-a=rtdel]').click();sh(0);z.push(rtAll().length,!!RTS.d[k]);return z.join()})()", r'^true,Terça Teste,4,false,0111,3,true,true,true,Quarta,0,true$')

teste('V823L', '8.23', 'Cartões novos cabem em 320 px (loja), com a van que abre o mapa na entrega', 'index.html',
      "(async()=>{"+MK+H823+"S.items=[mk('A',1,{pri:true,po:1,priM:1}),mk('B',2,{pri:true,po:2,priM:1}),mk('C',3)];save();document.querySelector('[data-tab=rotas]').click();XP='A';R();"+W(300)+"let z=[document.documentElement.scrollWidth<=innerWidth,[...document.querySelectorAll('.it.open .acts>*,.rtr button,.mvt,.urn')].every(e=>e.scrollWidth<=e.clientWidth+1)];document.querySelector('.it.open [data-a=vgo]').click();"+W(500)+"z.push(TAB,!!document.querySelector('#gobar'));return z.join()})()", r'^true,true,map,true$', vw=320, vh=693)

for _c, _u in (('GMROTAM', 'index.html?m=1'), ('GMROTAL', 'index.html')):
    teste(_c, '8.25', 'Google Maps do cartão: rota inteira começando pela entrega da tela, anteriores no fim, volta à loja; mais de 9 abre as 9 seguintes; só uma ou local aproximado vai só até ela; próxima viagem não se mistura', _u,
      "(async()=>{"+MK+H823+"let f=p=>(+p[0]).toFixed(6)+','+(+p[1]).toFixed(6),set=n=>{S.items=[];for(let k=0;k<n;k++)S.items.push(mk('ABCDEFGHIJKL'[k],k+1));S.items.push(mk('N',14,{rd:2,hold:2,manual:1}),mk('M',15,{rd:2,hold:2,manual:1}));S.out=[Date.now(),false];save();R()},g=id=>{dcOpen(id);let p=new URL(document.querySelector('#nextc .gmd').href).searchParams,w=p.get('waypoints');return{o:p.get('origin'),d:p.get('destination'),w:w?w.split('|').map(c=>(S.items.find(i=>f(i.c)==c)||{}).id).join(''):''}},rt=()=>st(0).rt.map(i=>i.id).join(''),z=[];"
      "set(4);"+W(1600)+"let r=rt(),a=g(r[2]);z.push(r.length,a.w==r.slice(2)+r.slice(0,2),a.d==f(ORG()),a.o);let n=g('N');z.push([...n.w].sort().join(''),n.w[0]);I(r[1]).appr=1;a=g(r[1]);z.push(a.w==''&&a.d.includes(I(r[1]).rua));set(12);"+W(300)+"r=rt();a=g(r[0]);z.push(a.w+S.items.find(i=>f(i.c)==a.d).id==r.slice(0,9));set(1);"+W(300)+"a=g('A');z.push(a.w==''&&a.d==I('A').c.join());return z.join()})()",
      r'^4,true,true,,MN,N,true,true,true$')

teste('OTIMCARD', '8.26', 'Motorista: "Otimizar daqui" no cartão refaz a ordem a partir do GPS e mostra a nova primeira entrega; não aparece na próxima viagem', 'index.html?m=1',
      "(async()=>{"+MK+H823+"S.items=[mk('A',1),mk('B',4),mk('C',9),mk('N',14,{rd:2,hold:2,manual:1})];S.out=[Date.now(),false];save();R();"+W(1600)+"let q1=x=>document.querySelector(x),far=I('C').c;Object.defineProperty(navigator,'geolocation',{configurable:true,value:{getCurrentPosition:f=>f({coords:{latitude:far[0],longitude:far[1],accuracy:5}}),watchPosition:()=>1,clearWatch(){}}});dcOpen('A');let z=[!!q1('#nextc [data-a=fromme]')];q1('#nextc [data-a=fromme]').click();"+W(1200)+"z.push(st(0).rt[0].id,q1('#nextc .b-ok').dataset.id,q1('#dct span').textContent,document.body.classList.contains('dco'));dcOpen('N');z.push(!!q1('#nextc [data-a=fromme]'));return z.join()})()", r'^true,C,C,1 de 4,true,false$')
for _c, _u in (('VANCICLO', 'index.html?m=1'), ('VANCICLOL', 'index.html')):
    teste(_c, '8.29', 'Botão da van anda mesmo com as animações do CSS desligadas (Reduzir Movimento do iPhone): entra pela esquerda, para antes do pino, o pino some, sai pela direita e recomeça', _u,
      "(async()=>{"+MK+H823+"document.head.insertAdjacentHTML('beforeend','<style>*{animation:none!important;transition:none!important}</style>');S.items=[mk('A',1),mk('B',2)];save();setTab('rotas');R();dcOpen('A');"+W(400)+"let q1=x=>document.querySelector(x),X=()=>q1('#nextc .nvr img').getBoundingClientRect().left+'|'+q1('#nextc .nvs i').getBoundingClientRect().left+'|'+q1('#nextc .nvgo>svg').style.opacity,seen=new Set;for(let k=0;k<16;k++){seen.add(X());"+W(200)+"}let z=[seen.size>4];cancelAnimationFrame(VNF);"
      "let g=q1('#nextc .nvgo'),b=g.getBoundingClientRect(),v=s=>{vanAt(g,s);return q1('#nextc .nvr img').getBoundingClientRect()},op=s=>(v(s),Math.round(getComputedStyle(q1('#nextc .nvgo>svg')).opacity)),p=(v(2),q1('#nextc .nvgo>svg').getBoundingClientRect());z.push(v(0).right<=b.left+1);let m=v(3.8),m2=v(4.9);z.push(m.right<=p.left+2&&p.left-m.right<30,Math.abs(m.left-m2.left)<1,b.right-p.right<24,v(7.2).left>=b.right-1,[0,1,3.5,4.9,6,7.9].map(op).join(''));dcClose();"+W(100)+"dcOpen('B');z.push(!!VNF);return z.join()})()", r'^(true,){6}011000,true$', vw=320, vh=693)
for _c, _u in (('VANVIAJA', 'index.html?m=1'), ('VANVIAJAL', 'index.html')):
    teste(_c, '8.26', 'Cartão: a cidade passa atrás da van, só no cartão, sem pular quando a tela se refaz; textos com folga dentro dos botões', _u,
      "(async()=>{"+MK+H823+"S.items=[mk('A',1),mk('B',2)];save();setTab('rotas');R();dcOpen('A');"+W(500)+"for(;;){let f=Date.now()/1000%8;if(f>.4&&f<2)break;await new Promise(r=>setTimeout(r,50))}let q1=x=>document.querySelector(x),i=q1('#nextc .nvs i:nth-child(2)'),X=()=>new DOMMatrix(getComputedStyle(i).transform).e,x1=X();"+W(300)+"let x2=X(),z=[x2<x1&&x1-x2<60?true:x1+'>'+x2];R();z.push(Math.abs(new DOMMatrix(getComputedStyle(q1('#nextc .nvs i:nth-child(2)')).transform).e-x2)<8);z.push([...document.querySelectorAll('#nextc .gmd,#nextc .dc2 button')].every(b=>{let g=document.createRange();g.selectNodeContents(b);return g.getBoundingClientRect().width*1.12+(b.matches('.gmd')?25:0)<=b.clientWidth}));let v=q1('#nextc .nvgo');z.push(getComputedStyle(v).overflow,q1('#nextc').scrollWidth<=q1('#nextc').clientWidth+1);return z.join()})()", r'^true,true,true,hidden,true$', vw=320, vh=693)

teste('SUAVE', '8.27', 'Navegação: entre os pontos do GPS o carro segue a rua sem trancos nem voltar, a curva gira aos poucos; parado não treme; fora da rota segue o GPS; mapa em 512 px (2x)', 'index.html?m=1',
      "(async()=>{"+MK+"let K=Math.cos(o[0]*RD),P=(x,y)=>[o[0]+y/110574,o[1]+x/(111320*K)],xy=p=>[(p[1]-o[1])*111320*K,(p[0]-o[0])*110574];S.items=[mk('A',1,{c:P(200,100)})];S.trip=[1,1];S.out=[Date.now(),false];save();setTab('map');"
      "MEL={id:'A',pts:[P(0,0),P(0,100),P(200,100)],km:.4,min:2,ins:[],from:o,ts:Date.now(),st0:''};let T=Date.now(),fix=(x,y,h,sp,first)=>{T+=1000;MYP={la:P(x,y)[0],lo:P(x,y)[1],hd:h,sp,ac:5,ts:T};nvFix(first)},z=[],mx=0,mn=9,mg=0,go=n=>{for(let i=1;i<=n;i++){let a=xy(NVS.p),h=NVS.h;nvStep(NVS,1/60,i/60);let b=xy(NVS.p),v=Math.hypot(b[0]-a[0],b[1]-a[1])*60;mx=Math.max(mx,v);mn=Math.min(mn,v);mg=Math.max(mg,Math.abs(nvDf(NVS.h,h))*60)}};"
      "fix(2,0,3,10,1);for(let s=1;s<=15;s++){go(60);let d=s*10,e=s%2?3:-3;d<100?fix(e,d,(e+360)%360,10):fix(d-100,100+e,90+e,10)}go(60);let a=xy(NVS.p);z.push(mx<16,mn>5,mg<270,Math.abs(a[0]-60)<5&&Math.abs(a[1]-100)<.5,Math.abs(nvDf(NVS.h,90))<1);"
      "fix(61,102,90,0);go(120);let p0=xy(NVS.p),h0=NVS.h;fix(58,98,200,0);go(120);let p1=xy(NVS.p);z.push(Math.hypot(p1[0]-p0[0],p1[1]-p0[1])<4,Math.abs(nvDf(NVS.h,h0))<.1);"
      "fix(70,160,0,10);go(60);fix(70,170,0,10);go(60);z.push(NVS.m===null,Math.abs(xy(NVS.p)[1]-180)<4,window.MTU.includes('tileSize=512'));return z.join()})()", r'^(true,){9}true$')

teste('DEDOS', '8.30', 'Navegação (Leaflet de verdade, 3D): arrastar, girar e aproximar sem sair dela (o lugar fica embaixo do dedo); só pinça continua seguindo; Centralizar volta à van; Rota mostra tudo e volta', 'index.html?m=1&leaflet=real',
      "(async()=>{"+MK+"document.head.insertAdjacentHTML('beforeend','<style>#lg{display:none!important}</style>');let q1=x=>document.querySelector(x),w=ms=>new Promise(r=>setTimeout(r,ms)),K=Math.cos(o[0]*RD),P=(x,y)=>[o[0]+y/110574,o[1]+x/(111320*K)];window.meRoute=()=>{};S.items=[mk('A',1,{c:P(300,400)})];S.trip=[1,1];S.out=[Date.now(),false];save();setTab('map');NTILT=true;"
      "MEL={id:'A',pts:[P(0,0),P(0,400),P(300,400)],km:.7,min:2,ins:[{o:400,m:'TURN_RIGHT',t:'Vire',st:'Rua B'}],from:o,ts:Date.now(),st0:''};MYP={la:P(1,50)[0],lo:P(1,50)[1],ac:5,sp:0,hd:30,ts:Date.now()};MEF=1;fsSet(1);navOn();"+W(500)+
      "let c=q1('#mapclip').getBoundingClientRect(),cx=c.left+c.width/2,ev=(k,L)=>{let T=L.map((p,i)=>new Touch({identifier:i,target:q1('#map'),clientX:p[0],clientY:p[1]}));q1('#map').dispatchEvent(new TouchEvent(k,{bubbles:true,cancelable:true,touches:k=='touchend'?[]:T,changedTouches:T}))},ll=p=>nvLL(nvGr(p[0],p[1]),NAVA,map.getZoom()),dm=(a,b)=>mdist(a,b),drag=async(A,B,n=12)=>{ev('touchstart',A);let g=A.map(ll),e=0;for(let i=1;i<=n;i++){let N=A.map((p,j)=>[p[0]+(B[j][0]-p[0])*i/n,p[1]+(B[j][1]-p[1])*i/n]);ev('touchmove',N);await w(20)}let G=B.map(ll);await w(100);ev('touchend',B);return g.map((x,i)=>{let p=nvRo([map.project(x,map.getZoom()).x-map.project(NVC,map.getZoom()).x,map.project(x,map.getZoom()).y-map.project(NVC,map.getZoom()).y],-NAVA),a=NVTL*RD,k=760/(760-p[1]*Math.sin(a));return Math.hypot(cx+p[0]*k-B[i][0],c.top+NAVCY+p[1]*Math.cos(a)*k-B[i][1])})},z=[],vivo=()=>!!NAVON&&!!q1('#navb')&&!!q1('#mebar.nav');"
      "z.push(vivo(),Math.abs(nvDf(NAVA,0))<1,getComputedStyle(q1('#map')).transitionDuration=='0s');"
      # um dedo
      "let e=await drag([[cx,300]],[[cx+60,380]]);z.push(e[0]<20?1:'<'+e[0]+'>',vivo(),!!NVU,!!q1('#mrc')&&getComputedStyle(q1('#navme')).display=='none');let C=NVC.slice();await w(700);z.push(dm(C,NVC)<1);e=await drag([[cx,300]],[[cx-50,260]]);z.push(e[0]<1?1:'<'+e[0]+'>');"
      # a van desenhada no mapa fica no lugar certo da tela
      "let mk0=MEMK.getElement().getBoundingClientRect(),vp=ll([mk0.left+mk0.width/2,mk0.top+mk0.height/2]);z.push(dm(vp,NVS.p)<6?1:JSON.stringify([dm(vp,NVS.p),mk0.left,mk0.top,mk0.width,mk0.height,NVTL,NAVA,cx,NAVCY]));"
      # girar + aproximar
      "let A0=NAVA,z0=map.getZoom();e=await drag([[cx-60,330],[cx+60,330]],[[cx-20,250],[cx+30,420]]);z.push(Math.abs(nvDf(NAVA,A0))>40,Math.abs(map.getZoom()-z0)>.1,Math.max(...e)<8?1:'<'+e+'>');"
      "q1('#mrc').click();await w(900);z.push(!NVU,!q1('#mrc'),dm(NVC,NVS.p)<.5,Math.abs(nvDf(NAVA,-NVS.h))<1,Math.abs(map.getZoom()-16)<.02);"
      # so pinca: segue
      "await drag([[cx-30,300],[cx+30,300]],[[cx-60,300],[cx+60,300]]);await w(200);z.push(!NVU,Math.abs(map.getZoom()-17)<.1,dm(NVC,NVS.p)<.5);"
      # visao geral
      "q1('#ovb').click();await w(1000);let R=map.getZoom(),sc=p=>{let g=nvRo(map.project(p,R).subtract(map.project(NVC,R)).toBounds?[0,0]:[map.project(p,R).x-map.project(NVC,R).x,map.project(p,R).y-map.project(NVC,R).y],-NAVA);return[cx+g[0],c.top+NAVCY+g[1]]},nb=q1('#navb').getBoundingClientRect().bottom,mt=q1('#mebar').getBoundingClientRect().top;z.push(NVTL==0,vivo(),ovPts().every(p=>{let s=sc(p);return s[0]>10&&s[0]<c.width-10&&s[1]>nb&&s[1]<mt}));q1('#mrc').click();await w(900);z.push(!NVU,NVTL==NTA);"
      # volta sozinha andando
      "await drag([[cx,300]],[[cx+60,300]]);NAVPT=Date.now()-16e3;meSet({coords:{latitude:P(0,60)[0],longitude:P(0,60)[1],heading:0,speed:8,accuracy:5}});await w(900);z.push(!NVU);return z.map(x=>typeof x=='string'?x:+x).join('')})()", r'^1{27}$', vw=320, vh=693)

teste('ROTACOR', '8.31', 'Navegação: em Rota (e mexendo no mapa) as linhas da rota inteira ficam com a cor cheia, sem balão de rua; Centralizar volta a apagar; botão não encosta na velocidade', 'index.html?m=1&leaflet=real',
      "(async()=>{"+MK+"document.head.insertAdjacentHTML('beforeend','<style>#lg{display:none!important}</style>');let q1=x=>document.querySelector(x),w=ms=>new Promise(r=>setTimeout(r,ms)),K=Math.cos(o[0]*RD),P=(x,y)=>[o[0]+y/110574,o[1]+x/(111320*K)],z=[],op=()=>getComputedStyle(q1('#map .leaflet-overlay-pane')).opacity;window.meRoute=()=>{};S.items=[mk('A',1,{c:P(300,400)}),mk('B',2,{c:P(900,-300)}),mk('C',3,{c:P(-700,900)})];S.trip=[1,1];S.out=[Date.now(),false];save();setTab('map');MYP={la:P(1,50)[0],lo:P(1,50)[1],ac:5,sp:0,hd:30,ts:Date.now()};"
      "MEL={id:meNext().id,pts:[P(0,0),P(0,400),P(300,400)],km:.7,min:2,ins:[{o:400,m:'TURN_RIGHT',t:'Vire',st:'Rua B'}],from:o,ts:Date.now(),st0:''};MYP={la:P(1,50)[0],lo:P(1,50)[1],ac:5,sp:0,hd:30,ts:Date.now()};MEF=1;fsSet(1);navOn();"+W(700)+
      "z.push(op()=='0.35');q1('#ovb').click();"+W(1300)+"z.push(op()=='1',document.querySelectorAll('#map .leaflet-overlay-pane path').length>0,getComputedStyle(q1('#nvlabs')).display=='none');let a=q1('#nvsp').getBoundingClientRect(),b=q1('#mrc').getBoundingClientRect(),c=q1('#ovb').getBoundingClientRect();z.push(b.left-a.right>=6,c.left-b.right>=4);q1('#mrc').click();"+W(1300)+"z.push(op()=='0.35',getComputedStyle(q1('#nvlabs')).display!='none');return z.map(x=>+x).join('')})()", r'^1{8}$', vw=320, vh=693)
teste('NOMEEN', '8.30', 'Idioma inglês: nome Speed Delivery no topo e tudo em inglês (também o aviso da curva); português continua Entrega Certeira', 'index.html?m=1&leaflet=real',
      "(()=>{"+MK+"let q1=x=>document.querySelector(x),z=[],pt=()=>[q1('#wmk').getAttribute('src'),q1('#h1a').textContent].join();if(LANG!='en'){let a=pt();window.__a=a}z.push(LANG,pt(),APPN,q1('meta[name=apple-mobile-web-app-title]').content);return z.join('|')})()", r'^pt\|wordmark\.png,Motorista 1.*\|Entrega Certeira\|Motorista 1$', vw=320, vh=693)
teste('NOMEEN2', '8.30', 'Inglês: logotipo, frases com nomes, pergunta do celular e bairro Centro sem traduzir', 'index.html',
      "(async()=>{try{localStorage.eLang='en'}catch(e){}let f=document.createElement('iframe');f.style.cssText='width:320px;height:693px';f.src=location.pathname+'?en=1';document.body.appendChild(f);await new Promise(r=>f.onload=r);await new Promise(r=>setTimeout(r,900));let w=f.contentWindow,e=w.eval.bind(w),d=f.contentDocument;localStorage.removeItem('eLang');return [d.querySelector('#wmk').getAttribute('src'),d.querySelector('#h1a').textContent,d.title,/en-s/.test((d.querySelector('link[rel=apple-touch-startup-image]')||{}).href),e(`i18t('Cobrar em dinheiro')`),e(`i18t('Apagar rota')`),e(`i18t('até 17:00')`),e(`i18t('Centro')`),e(`i18t('⇄ Sim, passar para o Motorista 2')`),e('NVL')].join('|')})()",
      r'^wordmark-en\.png\|Speed Delivery\|Speed Delivery\|true\|Collect cash\|Delete route\|by 17:00\|\|⇄ Yes, move to Driver 2\|en$', vw=320, vh=693)

CARTAO = ("(async()=>{"+MK+H823+"S.items=[mk('A',1,{pri:true,priM:1,po:1,pg:'din',vl:83.7,tr:100,lim:1020,bai:'Bairro Teste',lugT:'Loja de Calçados Roupas e Acessórios',ne:{r:'Ausente',ts:Date.now(),t:0}}),mk('B',2,{pri:true,priM:1,po:2,pg:'ass'}),mk('C',3),mk('N',4,{rd:2,hold:2,manual:1})];S.out=[Date.now(),false];save();setTab('rotas');R();"+W(300)+
  "let q1=x=>document.querySelector(x),id=()=>q1('#nextc [data-a=done]').dataset.id,fit=()=>{q1('#nextc').getAnimations().forEach(a=>a.finish());let b=q1('#dcb');return b.scrollHeight<=b.clientHeight+1&&q1('#nextc').getBoundingClientRect().bottom<=innerHeight&&q1('#nextc').scrollWidth<=q1('#nextc').clientWidth+1},sw=dy=>{let t=y=>new Touch({identifier:1,target:q1('#nextc'),clientX:150,clientY:y});q1('#nextc').dispatchEvent(new TouchEvent('touchstart',{bubbles:true,touches:[t(300)],changedTouches:[t(300)]}));q1('#nextc').dispatchEvent(new TouchEvent('touchend',{bubbles:true,touches:[],changedTouches:[t(300+dy)]}))},z=[],ids='',f=true;"
  "q1('.it[data-id=A]').click();"+W(150)+"for(let k=0;k<5;k++){ids+=id();f=f&&fit();sw(-150);"+W(50)+"}sw(150);sw(150);sw(-150);z.push(ids,f,id(),q1('#dct span').textContent);dcClose();q1('.it[data-id=B]').click();z.push(id(),new URL(q1('#nextc .gmd').href).searchParams.get('waypoints').startsWith((+I('B').c[0]).toFixed(6)+','),q1('#nextc .gmd').getBoundingClientRect().bottom<=q1('#nextc .b-ok').getBoundingClientRect().top);I('B').done=1;I('B').doneTs=Date.now();save();R();z.push(id());tap('tonx','C');z.push(['A','N','C'].includes(id()),document.body.classList.contains('dco'));q1('#dcp [data-a=dcx]').click();z.push(document.body.classList.contains('dco'),!!q1(DMd!=null?'.lxg [data-a=fromme]':'.gmw .gm'));return z.join()})()")
for _c, _u in (('CARTAOM', 'index.html?m=1'), ('CARTAOL', 'index.html')):
    teste(_c, '8.24', 'Tocar em qualquer entrega abre o cartão dela em tela cheia, sem rolar (320 px, tela útil de 600); arrastar troca de cartão até o último; Google Maps abre a rota a partir desta entrega, acima do Entregue; feita uma, aparece a seguinte', _u, CARTAO, r'^ABCNN,true,C,3 de 4,B,true,true,C,true,true,false,true$', vw=320, vh=600)

teste('SEMAFORO', '8.32', 'Semáforos de Araçatuba no mapa de perto (um ícone por cruzamento) e escondidos de longe', 'index.html?leaflet=real',
      "(async()=>{let w=ms=>new Promise(r=>setTimeout(r,ms)),n=()=>document.querySelectorAll('#map .sem').length;setTab('map');await w(900);map.setView([-21.2076,-50.4392],16,{animate:false});await w(2500);let a=n();map.setView([-21.2076,-50.4392],13,{animate:false});await w(2000);return a+','+n()})()", r'^70,0$', vw=320, vh=693)

teste('SYNCEN', '8.32', 'Inglês: o aviso de sincronização no topo também aparece em inglês', 'index.html',
      "(async()=>{try{localStorage.eLang='en'}catch(e){}let w=ms=>new Promise(r=>setTimeout(r,ms)),f=document.createElement('iframe');document.body.appendChild(f);f.src=location.pathname+'?en=1';await new Promise(r=>f.onload=r);await w(900);let z=[];for(let s of['🟢 Sincronizado em tempo real','⏳ Conectando…']){f.contentWindow.eval('sy('+JSON.stringify(s)+')');await w(300);z.push(f.contentDocument.querySelector('#sync').textContent)}localStorage.removeItem('eLang');return z.join('|')})()", r'^Synced in real time\|Connecting…$')

ASKSETUP = "TOK='t';localStorage.removeItem('eASK');ASKH=[];"+MK+"let q=s=>document.querySelector(s),ask=async t=>{q('#askq').value=t;q('#askgo').click();"+W(600)+"},LONGA=Array.from({length:40},(_,k)=>(k+1)+'. Cliente '+k+' | Rua Teste '+k+', '+(100+k)+' | Centro').join('\\n');"
teste('ASKMEM', '8.33', 'Ask AI (servidor antigo): a lista inteira da resposta anterior vai na pergunta seguinte; a conversa continua depois de fechar; Nova conversa limpa', 'index.html',
      "(async()=>{"+ASKSETUP+"AISV=1;let T=[];window.aiCall=async(t,m)=>{T.push(m+t);return{resposta:T.length==1?LONGA:'**ok**'}};askOpen();"+W(100)+"await ask('list the addresses');await ask('clean it: only street and number');let z=[/^pergunta/.test(T[1]),T[1].includes('Rua Teste 39, 139'),/PERGUNTA ATUAL: clean it/.test(T[1]),!q('#askmsgs').textContent.includes('**')];rpClose();askOpen();"+W(100)+"z.push(document.querySelectorAll('#askmsgs .bub.me').length==2,JSON.parse(localStorage.eASK).length==2);let r=q('#asknew').getBoundingClientRect(),x=q('#rpp .rph [data-a=rpx]').getBoundingClientRect();z.push(r.right<=x.left&&x.right<=innerWidth&&r.height>=44);q('#asknew').click();z.push(document.querySelectorAll('#askmsgs .bub.me').length==0,localStorage.eASK=='[]');return z.map(Number).join('')})()", r'^1{9}$', vw=320, vh=693)
teste('ASKCHAT', '8.33', 'Ask AI (servidor novo): manda a conversa em mensagens; a IA pede DADOS e o app devolve e pergunta de novo', 'index.html',
      "(async()=>{"+ASKSETUP+"AISV=2;S.items=[];S.log=[1,2,3].map(k=>({...mk('H'+k,k,{done:1,doneTs:Date.now()-k*6e5,bai:k<3?'Centro':'Vila Nova',vl:10}),day:S.day,ak:'a1'}));let B=[];window.aiCall=async(t,m,c,x)=>{B.push(JSON.parse(JSON.stringify({m,c,s:x.msgs})));return{resposta:B.length==1?LONGA:B.length==2?'DADOS: {\"de\":\"'+S.day+'\",\"ate\":\"'+S.day+'\",\"agrupar\":\"bairro\",\"lista\":true}':'pronto'}};askOpen();"+W(100)+"await ask('list');await ask('by neighbourhood?');let u=B[2].s[B[2].s.length-1].t;return [B.length==3,B[1].m=='chat',B[1].s.map(x=>x.r).join('')=='uau',B[1].s[1].t==LONGA,/COMO O APP FUNCIONA/.test(B[1].c),/3 entregas feitas, R\\$ 30/.test(u),/Centro: 2 entregas, R\\$ 20/.test(u),/Rua H3 13, Vila Nova/.test(u),q('#askmsgs').lastElementChild.textContent.startsWith('pronto')].map(Number).join('')})()", r'^1{9}$')
teste('ASKBUSCA', '8.33', 'Ask AI: a IA pede o endereço de uma empresa e o app procura na agenda, nas entregas feitas e no mapa; pedido repetido sem fim vira um aviso', 'index.html',
      "(async()=>{"+ASKSETUP+"AISV=1;Object.assign(CL,{a:{n:'Loja Exemplo',rua:'Rua Modelo',num:'50',bai:'Centro'}});window.lfSearch=async()=>[{nm:'Loja Exemplo Centro',ad:'Rua Mapa 9, Araçatuba',c:ORG()}];let last='',n=0;window.aiCall=async t=>{n++;last=t;return{resposta:'BUSCAR: {\"nome\":\"Loja Exemplo\"}'}};let d=await aiSmart('onde fica?','c');return [/Loja Exemplo: Rua Modelo 50, Centro/.test(last),/Rua Mapa 9/.test(last),n==4,d.resposta==AIFAIL].map(Number).join('')})()", r'^1111$')

PAINEL = MK+"document.querySelector('#lg').style.display='none';sy('🟢 Sincronizado em tempo real');S.cfg.nd=2;S.day=today();S.out=[Date.now()-72*6e4,Date.now()-48*6e4];S.trip=[1,1];S.items=[1,2,3,4,5].map(k=>mk('A'+k,k,{done:1,doneTs:Date.now()-k*6e5})).concat([mk('Exemplo do Nome Comprido',6,{pg:'car',vl:180}),mk('B',7,{pg:'din',vl:150,lim:1})],[1,2].map(k=>mk('C'+k,k,{drv:1,done:1,doneTs:Date.now()-k*6e5})),[mk('Modelo',3,{drv:1,pg:'pix',vl:82.5}),mk('E',4,{drv:1,pg:'ass'})]);S.hist=[];S.log=[];[9,12,8,6,0,16].forEach((n,j)=>{let t=new Date(Date.now()-(6-j)*864e5),d=t.getFullYear()+'-'+String(t.getMonth()+1).padStart(2,'0')+'-'+String(t.getDate()).padStart(2,'0'),ak=d+'_0_1';if(n)S.hist.push({day:d,drv:0,trip:1,ak,km:n*2.3,ts:1});for(let k=0;k<n;k++)S.log.push({...mk('L'+j+k,1),day:d,done:1,ak})});R();"
teste('PAINEL834', '8.34', 'Painel novo: total do dia, van, hora da próxima parada, a receber, gráfico de 7 dias (entregas e km) e pergunta pronta do Ask AI; cabe em 320 px', 'index.html',
      "(async()=>{"+PAINEL+"let q=x=>document.querySelector(x),z=[],h=q('#home');z.push(q('.dhn').textContent=='7de 11 entregues',h.querySelectorAll('.dhr img').length==3,/^\\d\\d:\\d\\d$/.test(q('.dhx strong').textContent),q('.dhb').textContent=='R$ 412,50',q('.dhw b').textContent=='58');q('[data-dhk=\"1\"]').click();z.push(+q('.dhw b').textContent>=117,document.documentElement.scrollWidth<=innerWidth,[...h.querySelectorAll('button,.dhk b,.dhk small')].every(b=>b.scrollWidth<=b.clientWidth+1));let g=0;TOK='t';AISV=1;window.aiCall=async()=>{g++;return{resposta:'ok'}};q('[data-ask]').click();for(let k=0;k<60&&!g;k++)"+W(200)+"z.push(g==1,document.querySelectorAll('#askmsgs .bub.me').length==1);rpClose();S.items=[];S.log=[];S.hist=[];R();z.push(!q('.dhh'),/Comece o dia/.test(h.textContent),!/NaN|undefined/.test(h.innerHTML));return z.map(Number).join('')})()", r'^1{13}$', vw=320, vh=693)
teste('PAINEL835', '8.35', 'Painel completo do dia: anel, quadros (zerados apagados), motoristas e viagens na cor de cada um, sem moldura nem gráfico repetido, viagem aberta continua aberta, dia vazio e 320 px', 'index.html',
      "(async()=>{"+PAINEL+"let q=x=>document.querySelector(x),p=q('#pai'),z=[];S.items.forEach(i=>{i.rcv=1;if(i.done)i.arr=i.doneTs-2e5});S.items[0].pg='car';S.items[0].vl=120;p.closest('details').open=true;R();z.push(q('.pdr b').textContent=='7/11',/3:20 min/.test(p.textContent),p.querySelectorAll('.pdt .z').length>=1,q('#pai .dhb').textContent=='R$ 120,00',getComputedStyle(p.closest('details')).borderTopWidth=='0px',new Set([...p.querySelectorAll('.pdv details')].map(d=>getComputedStyle(d).borderLeftColor)).size==2,!/Entregas por dia/.test(p.textContent));p.querySelector('.pdv details').open=false;R();z.push(!p.querySelector('.pdv details').open,document.documentElement.scrollWidth<=innerWidth,[...p.querySelectorAll('.pdh b,.pdh small,.pdt b,.pdt small,.pdd small')].every(b=>b.scrollWidth<=b.clientWidth+1));S.items=[];S.log=[];S.hist=[];R();z.push(/ainda não começou/.test(p.textContent),!q('.pdt'),!/NaN|undefined/.test(p.innerHTML));return z.map(Number).join('')})()", r'^1{13}$', vw=320, vh=693)

teste('PAINELEN', '8.34', 'Painel em inglês: alertas e situação do motorista sem português', 'index.html',
      "(async()=>{try{localStorage.eLang='en'}catch(e){}let f=document.createElement('iframe');document.body.appendChild(f);f.src=location.pathname+'?en=1';await new Promise(r=>f.onload=r);"+W(900)+"let e=f.contentWindow.eval.bind(f.contentWindow);localStorage.removeItem('eLang');let L=['1 pode atrasar','2 podem atrasar','3 sem localização','1 não entregue','2 sugestões de transbordo','1 agendada','na rua','na rua 1h12','voltando','Horário limite em risco','Pronto para a Viagem 2','de 11 entregues','previsão','Sem entregas pendentes','Ainda a receber','2 para entregar · 30 min','5 entregues','fechada às 06:42','Viagem 2','restantes','por parada','Recebido hoje','O dia ainda não começou','Os números aparecem com a primeira entrega.','Média por dia','últimos 5 dias com entrega','último dia'];return L.filter(x=>{let r=e('i18t('+JSON.stringify(x)+')');return!r||/[ãçõáéí]|rua|viagem|para/i.test(r)}).join()||'ok'})()", r'^ok$')

teste('ASKJEITO', '8.34', 'Ask AI: a contagem por dia é a das entregas registradas (não a soma das viagens), explica o botão Próxima viagem e responde só o que foi pedido', 'index.html',
      "(async()=>{"+ASKSETUP+"AISV=2;S.items=[];S.hist=[{day:S.day,drv:0,trip:1,ak:'a1',n:9,km:5,ts:1}];S.log=[1,2,3].map(k=>({...mk('H'+k,k,{done:1,doneTs:Date.now()-k*6e5}),day:S.day,ak:'a1'}));let c='';window.aiCall=async(t,m,x)=>{c=x;return{resposta:'ok'}};await askTalk('list',[]);return [/1 viagens, 3 entregas feitas/.test(c),!/9 entregas/.test(c),/→ Próxima viagem/.test(c),/só a lista/.test(c)].map(Number).join('')})()", r'^1{4}$')

teste('CORREIOS', '8.36', 'Ruas dos Correios fora do censo: não vira rua parecida; mapa só vale com a MESMA rua; senão fica no bairro (não confirmada) ou pede o pino; grafia diferente acha a rua do IBGE', 'index.html',
      "(async()=>{await ibLoad();await corLoad();let z=[],J0=J,R=n=>COR.L.find(x=>x.n==n),A=COR.L.find(x=>!x.c&&x.b.length==1&&x.bc[0]),B=COR.L.find(x=>!x.c&&!x.bc.some(Boolean)),mm=st=>{J=async u=>{if(!/tomtom/.test(u))throw 0;return{results:[{type:'Point Address',position:{lat:-21.2,lon:-50.45},address:{streetName:st,municipality:'Araçatuba',streetNumber:'10'}}]}}};z.push(COR.L.length>200,!ibStreet(A.n),!!ibStreet('Rua Aviação'));mm('Rua Outra Qualquer');let g=await geo(A.n,'10','','');z.push(g.cor==1&&g.appr==1&&km(g.c,A.bc[0])<.01&&g.bai==A.b[0]);mm(A.n);g=await geo(A.n,'10','','');z.push(!g.cor&&!g.appr&&g.src=='TomTom'&&g.st==A.n);mm('Rua Outra Qualquer');S.items=[];S.cfg.nd=2;$('#inp').value=B.n+', 10\\n'+A.n+', 20';AILAST=$('#inp').value;$('#gob').click();if(!S.items.length)$('#gob').click();for(let k=0;k<40&&(busy||!S.items.length);k++)"+W(150)+"let b=S.items.find(i=>i.rua==B.n),a=S.items.find(i=>i.rua==A.n);z.push(!!b&&!b.c&&/nenhum mapa/.test(b.err),!!a&&!!a.c&&a.appr==1&&/não foi confirmada/.test(a.chk)&&!GC[GCK(a.rua,a.num,a.bai)]);J=J0;return z.map(Number).join('')})()", r'^1{7}$')
teste('PINOFIXO', '8.36', 'Pino posto à mão nunca muda: vale sem o bairro, com o bairro, ao corrigir a entrega e em rua dos Correios; bairro diferente não usa o pino do outro', 'index.html',
      "(async()=>{await ibLoad();await corLoad();let z=[],c=[-21.2101,-50.4401],st=COR.L.find(x=>x.b.length==1).n;for(const [r,n,b] of [['Rua Cussy de Almeida Junior','371','Bairro Teste'],[st,'55','Bairro Teste']]){gcPut(GCK(r,n,b),c,0,1);for(const bb of [b,'','Teste']){let g=gcGet(r,n,bb);z.push(!!g&&g.src=='pino manual'&&g.c[0]==c[0])}let o=gcGet(r,n,'Outro Lugar');z.push(!o||o.src!='pino manual');S.items=[{id:'x'+n,rua:r,num:n,bai:'',cli:'',raw:r,key:norm(r+' '+n),done:0,c:null,drv:0,rd:1,nocache:1}];q.push('x'+n);pump();for(let k=0;k<40&&busy;k++)"+W(150)+"let i=S.items[0];z.push(!!i.c&&i.c[0]==c[0]&&i.c[1]==c[1]&&!i.appr&&i.src=='pino manual');gcPut(GCK(r,n,b),[-21.3,-50.5],0);fixIBX();z.push(GC[GCK(r,n,b)][0]==c[0]&&S.items[0].c[0]==c[0])}return z.map(Number).join('')})()", r'^1{12}$')
teste('CEPRUA', '8.36', 'CEP no lugar da rua vira rua e bairro (campo Rua e caixa Várias entregas); CEP desconhecido e número comum ficam como estão', 'index.html',
      "(async()=>{await ibLoad();await corLoad();openF();let e=$('#rua');e.value='16015-240';e.dispatchEvent(new Event('input'));let z=[e.value=='Rua Silva Jardim',$('#bai').value=='Jardim Sumaré',cepTxt('16015-240, 466, cliente Teste')=='Rua Silva Jardim, 466, Jardim Sumaré, cliente Teste',cepTxt('CEP 16015240 nº 466 #pix 30')=='Rua Silva Jardim, 466, Jardim Sumaré, #pix 30',cepTxt('99999-999, 10')=='99999-999, 10',cepTxt('Rua Silva Jardim, 466')=='Rua Silva Jardim, 466'];return z.map(Number).join('')})()", r'^1{6}$')

teste('CORLISTA', '8.37', 'Lista dos Correios: completa, sem número de casa no nome, nome genérico repetido fica de fora, e toda rua do IBGE continua achada', 'index.html',
      "(async()=>{await ibLoad();await corLoad();let bad=IB.filter(x=>x.k&&!(ibStreet(x.n)||[]).some(y=>y.k==x.k)).length;return [COR.L.length>=420,Object.keys(COR.Z).length>=2600,!Object.values(COR.Z).some(z=>/[a-zà-ú]{3,} (Km )?\\d+$/i.test(z.n)&&!/^(Rua|Travessa|Estrada|Avenida) \\d+$/.test(z.n)),!corFind('Rua D',1),!!corFind('Rua Adolfo Lutz',1),bad==0].map(Number).join('')})()", r'^1{6}$')

teste('VOZVOLTA', '8.38', 'Voz da navegação volta sozinha: som interrompido (ligação/Waze) é religado; som travado é refeito; sem Web Audio toca pelo <audio>; se nada tocar avisa e o 🔊 religa sem desligar a voz', 'index.html?m=1',
      "(async()=>{let z=[],log=[],els=[],mode='ok',made=0,elOk=1;class F{constructor(){made++;this.state='suspended';this.t0=Date.now();this.sampleRate=8000;this.bad=mode=='dead'}get currentTime(){return this.state=='running'&&!this.stuck?(Date.now()-this.t0)/1000:0}resume(){if(!this.bad)this.state='running';return Promise.resolve()}suspend(){this.state='suspended';return Promise.resolve()}close(){this.state='closed';return Promise.resolve()}createBuffer(){return{sil:1}}decodeAudioData(b){return Promise.resolve({duration:.15,n:b.byteLength})}createBufferSource(){let q={connect(){},stop(){},start(){if(q.loop)log.push('keep');else{log.push('fala');setTimeout(()=>q.onended&&q.onended(),160)}}};return q}createOscillator(){return{connect(){},frequency:{},start(){},stop(){}}}createGain(){return{connect(){},gain:{}}}}"
      "window.AudioContext=F;AC=null;NVWA=true;NVOZ=true;NVL='pt';NAVON=1;let sp=0;nvSpeak=()=>{sp++};let wb=new Uint8Array(844),wv=new DataView(wb.buffer),wt=(o,x)=>[...x].forEach((c,i)=>wb[o+i]=c.charCodeAt(0));wt(0,'RIFF');wv.setUint32(4,836,true);wt(8,'WAVEfmt ');wv.setUint32(16,16,true);wv.setUint16(20,1,true);wv.setUint16(22,1,true);wv.setUint32(24,8000,true);wv.setUint32(28,8000,true);wv.setUint16(32,1,true);wv.setUint16(34,8,true);wt(36,'data');wv.setUint32(40,800,true);wb.fill(128,44);let U=URL.createObjectURL(new Blob([wb],{type:'audio/wav'}));nvClip=async()=>U;nvPre=async()=>{};HTMLMediaElement.prototype.play=function(){let a=this;if(/^data:/.test(a.src))return Promise.resolve();els.push(1);if(!elOk)return Promise.reject(new Error('no'));setTimeout(()=>a.onended&&a.onended(),5);return Promise.resolve()};"
      "let say=async()=>{log=[];els=[];navSay('Teste',['a','b']);"+W(1100)+"return log.filter(x=>x=='fala').length};let w=async f=>{for(let k=0;k<60&&!f();k++)"+W(60)+"};navAudio(1);"+W(300)+"z.push(log.includes('keep'),await say()==2);"
      "AC.state='interrupted';document.dispatchEvent(new Event('visibilitychange'));"+W(300)+"z.push(AC.state=='running',made==1);AC.state='interrupted';z.push(await say()==2);"
      "AC.stuck=1;log=[];navSay('T',['a']);await w(()=>log.includes('fala'));z.push(made==2,log.includes('fala'),!NVBAD);"
      "mode='dead';AC.bad=1;AC.state='interrupted';log=[];els=[];navSay('T',['a']);await w(()=>els.length);z.push(els.length==1,sp==0,!NVBAD);elOk=0;els=[];navSay('T',['a']);await w(()=>sp);z.push(sp==1,!!NVBAD,nvIco()=='⚠️');"
      "mode='ok';elOk=1;AC.bad=0;let b=document.createElement('button');b.dataset.a='navvoz';document.body.appendChild(b);b.dispatchEvent(new Event('touchend',{bubbles:true}));"+W(250)+"b.click();"+W(700)+"z.push(NVOZ===true,!NVBAD,nvIco()=='🔊');navAudio(0);z.push(!NVKP,AC.state=='suspended');return z.map(Number).join('')})()", r'^1{19}$')

teste('VAN3D', '8.39', 'Speed Van em 3D na navegação: de costas na reta; na curva a van vira primeiro (aparece de lado) e o mapa gira depois; olhando o mapa livre fica no lugar dela na rua; sem seta; some ao sair', 'index.html?m=1&leaflet=real',
      "(async()=>{"+MK+"document.head.insertAdjacentHTML('beforeend','<style>#lg{display:none!important}</style>');let q1=x=>document.querySelector(x),w=ms=>new Promise(r=>setTimeout(r,ms)),K=Math.cos(o[0]*RD),P=(x,y)=>[o[0]+y/110574,o[1]+x/(111320*K)],z=[],go=(x,y,h)=>{let p=P(x,y);meSet({coords:{latitude:p[0],longitude:p[1],heading:h,speed:12,accuracy:5}})};window.meRoute=()=>{};S.items=[mk('A',1,{c:P(300,400)})];S.trip=[1,1];S.out=[Date.now(),false];save();setTab('map');NTILT=true;"
      "MEL={id:'A',pts:[P(0,0),P(0,400),P(300,400)],km:.7,min:2,ins:[{o:400,m:'TURN_RIGHT',t:'Vire',st:'Rua B'}],from:o,ts:Date.now(),st0:'',said:{}};MYP={la:P(0,300)[0],lo:P(0,300)[1],ac:5,sp:12,hd:0,ts:Date.now()};MEF=1;fsSet(1);navOn();await w(400);"
      "let v=q1('#van3'),px=()=>{let d=v.getContext('2d').getImageData(0,0,v.width,v.height).data,n=0;for(let i=3;i<d.length;i+=4)if(d[i]>200)n++;return n/(v.width*v.height)};z.push(!!v,Math.abs(v.__y)<3,px()>.08&&px()<.5,getComputedStyle(q1('#navme .meDot')).visibility=='hidden');"
      "let r=v.getBoundingClientRect(),c=q1('#mapclip').getBoundingClientRect();z.push(Math.abs(r.left+38-c.left-c.width/2)<2,Math.abs(r.top+45.6-c.top-NAVCY)<2);"
      "go(0,390,0);let top=0,sg=1;for(let i=0;i<40;i++){await w(40);if(i==15)go(6,400,90);if(i==30)go(24,400,90);if(Math.abs(v.__y)>Math.abs(top))top=v.__y}z.push(top>25&&top<100?1:'<'+top+'>');go(40,400,90);await w(1300);go(55,400,90);await w(1300);z.push(Math.abs(v.__y)<8?1:'<'+v.__y+'>',Math.abs(nvDf(NAVA,-90))<8);"
      "nvFree();nvGo(P(60,440),16,-20,NTA);await w(150);let m=MEMK.getElement().getBoundingClientRect(),b=v.getBoundingClientRect(),dx=m.left+m.width/2-b.left-b.width/2,dy=m.top+m.height/2-b.top-b.height*.6;z.push(Math.hypot(dx,dy)<8?1:'<'+dx+','+dy+'>',Math.abs(nvDf(v.__y,70))<3);"
      "navOff();z.push(!q1('#van3'));return z.map(x=>typeof x=='string'?x:+x).join('')})()", r'^1{12}$', vw=320, vh=693)

teste('VANLOJA', '8.40', 'Mapa da loja: cada motorista aparece como a Speed Van em 3D (sem 🚚), com anel na cor dele, apontando para onde andou; posição velha fica apagada', 'index.html?leaflet=real',
      "(async()=>{"+MK+"document.head.insertAdjacentHTML('beforeend','<style>#lg{display:none!important}</style>');let w=ms=>new Promise(r=>setTimeout(r,ms)),K=Math.cos(o[0]*RD),P=(x,y)=>({la:o[0]+y/110574,lo:o[1]+x/(111320*K),ts:Date.now()}),z=[];setTab('map');await w(600);POS={0:P(0,0),1:{...P(200,200),ts:Date.now()-18e4}};drawPos();let V=()=>[...document.querySelectorAll('#map .vmk')];z.push(V().length==2,V()[0].dataset.h=='90',V()[1].querySelector('canvas').style.opacity=='0.5',!/🚚/.test(document.querySelector('#map .leaflet-marker-pane').textContent));"
      "POS[0]=P(0,60);drawPos();z.push(V()[0].dataset.h%360==0);POS[0]=P(0,65);drawPos();z.push(V()[0].dataset.h%360==0);POS[0]=P(-60,65);drawPos();z.push(Math.abs(V()[0].dataset.h-270)<6);let c=V()[0].querySelector('canvas'),d=c.getContext('2d').getImageData(0,0,c.width,c.height).data,n=0;for(let i=3;i<d.length;i+=4)if(d[i]>200)n++;z.push(n/(c.width*c.height)>.08,V()[0].style.getPropertyValue('--vc')==COL[0]);return z.map(Number).join('')})()", r'^1{9}$')

teste('VANMAPA', '8.40', 'Mapa normal do motorista: a posição dele é a Speed Van em 3D no sentido em que anda; parado mantém o sentido; na navegação vale a van grande e, ao sair, volta esta', 'index.html?m=1&leaflet=real',
      "(async()=>{"+MK+"document.head.insertAdjacentHTML('beforeend','<style>#lg{display:none!important}</style>');let w=ms=>new Promise(r=>setTimeout(r,ms)),K=Math.cos(o[0]*RD),z=[],go=(x,y,h,s)=>meSet({coords:{latitude:o[0]+y/110574,longitude:o[1]+x/(111320*K),heading:h,speed:s,accuracy:5}}),v=()=>document.querySelector('#map .vmk');window.meRoute=()=>{};S.items=[mk('A',1,{c:[o[0]+.004,o[1]+.003]})];S.trip=[1,1];S.out=[Date.now(),false];save();setTab('map');await w(500);go(0,50,180,8);await w(150);z.push(!!v()&&v().dataset.h=='180',!document.querySelector('#map .meDot'));go(0,49,null,0);await w(150);z.push(v().dataset.h=='180');"
      "let mb=document.querySelector('#mebar [data-a=mefol]');mb.click();await w(700);z.push(!!document.querySelector('#van3'),!v());document.querySelector('#mebar [data-a=mefol]').click();await w(700);z.push(!document.querySelector('#van3'),!!v());return z.map(Number).join('')})()", r'^1{7}$', vw=320, vh=693)

teste('CONTA1', '8.41', 'Cada entrega conta uma vez: viagem fechando (lista velha + histórico novo) continua 5, não 10, sem apagar nada no banco; viagem fechada por dois aparelhos conta uma vez; entregue de novo em outra hora continua contando', 'index.html',
      "(async()=>{"+MK+"let D=today(),n=Date.now(),ak=D+'_0_1_zz',ak2=D+'_0_1_yy',I=[1,2,3,4,5].map(k=>mk('A'+k,1,{done:true,doneTs:n-k*6e4})),z=[],del=[],rem={},arch={[ak]:{h:[{day:D,drv:0,trip:1,n:5,km:1,ts:n}],l:I.map(i=>({...i,day:D,trip:1}))}};S.day=D;S.items=I;S.log=[];S.hist=[];S.trip=[1,1,1,1];snap={};I.forEach(i=>{snap[i.id]=JSON.stringify(i);rem[i.id]=JSON.parse(snap[i.id])});first=0;"
      "let f0=window.fetch;window.fetch=async(u,o)=>{u=String(u);let m=u.match(/\\/estado\\/[^.?]*/);if(!m)return f0(u,o);let p=m[0];if(o&&o.method&&o.method!='GET'){if(o.method=='DELETE')del.push(p);return new Response('null')}let v=p=='/estado/items'?rem:p=='/estado/m'?{day:D,trip0:2}:p=='/estado/arch'?Object.fromEntries(Object.keys(arch).map(k=>[k,true])):p.startsWith('/estado/arch/')?arch[p.slice(13)]:null;return new Response(JSON.stringify(v===undefined?null:v))};TOK='t';EXP=Date.now()+9e6;on=1;"
      "let cnt=()=>{setTab('hoje');R();return (document.querySelector('main').innerText.match(/(\\d+)\\s*\\n?\\s*de (\\d+) entregues/i)||[]).slice(1).join('/')};z.push(cnt());await pull();z.push(cnt());await w9(500);z.push(del.length);rem={};await pull();z.push(cnt());"
      "arch[ak2]={h:[{day:D,drv:0,trip:1,n:5,km:1,ts:n+9e4}],l:I.map(i=>({...i,day:D,trip:1}))};await pull();z.push(cnt(),S.hist.length,S.hist[0].ak==ak);await pull();z.push(S.hist.length);"
      "arch[D+'_0_2_xx']={h:[{day:D,drv:0,trip:2,n:1,km:1,ts:n+2e5}],l:[{...I[0],doneTs:n+1e5,day:D,trip:2}]};await pull();z.push(cnt(),S.hist.length,del.length);await delArch(ak);z.push(del.filter(p=>p.includes('/arch/')).length);return z.join(' ')})()".replace("await w9(500);",W(500)), r'^5/5 5/5 0 5/5 5/5 1 true 1 6/6 2 0 2$')

teste('CONTA2', '8.42', 'Duas atualizações ao mesmo tempo não guardam a viagem fechada em dobro; aparelho que já ficou com 10 volta para 5 sozinho, sem apagar nada no banco', 'index.html',
      "(async()=>{"+MK+"let D=today(),n=Date.now(),ak=D+'_0_1_zz',L=[1,2,3,4,5].map(k=>({...mk('A'+k,1,{done:true,doneTs:n-k*6e4}),day:D,trip:1})),H={day:D,drv:0,trip:1,n:5,km:1,ts:n},z=[],wr=[],rem={},P3=['B1','B2','B3'].map(i=>mk(i,2,{}));P3.forEach(i=>rem[i.id]=i);S.day=D;S.items=[];S.log=[];S.hist=[];S.trip=[2,1,1,1];snap={};first=0;"
      "let f0=window.fetch;window.fetch=async(u,o)=>{u=String(u);let m=u.match(/\\/estado\\/[^.?]*/);if(!m)return f0(u,o);let p=m[0];if(o&&o.method&&o.method!='GET'){if(/arch|items/.test(p))wr.push(o.method+p);return new Response('null')}await new Promise(r=>setTimeout(r,30));let v=p=='/estado/items'?rem:p=='/estado/m'?{day:D,trip0:2}:p=='/estado/arch'?{[ak]:true}:p.startsWith('/estado/arch/')?{h:[H],l:L}:null;return new Response(JSON.stringify(v))};TOK='t';EXP=Date.now()+9e6;on=1;"
      "let cnt=()=>{setTab('hoje');R();return (document.querySelector('main').innerText.match(/(\\d+)\\s*\\n?\\s*de (\\d+) entregues/i)||[]).slice(1).join('/')};await Promise.all([pull(),pull(),pull()]);z.push(cnt(),S.log.length,S.hist.length);"
      "S.log=S.log.slice(0,5).concat(L.map(l=>({...l,ak})));S.hist=[{...H,ak},{...H,ak}];await pull();z.push(cnt(),S.log.length,S.hist.length);"+W(500)+"z.push(wr.filter(x=>/DELETE|arch/.test(x)).length);return z.join(' ')})()", r'^5/8 5 1 5/8 5 1 0$')

teste('POSAUTO', '8.42', 'Posição do motorista: enviada sozinha com viagem na rua, sem tocar em nada; botão aparece na viagem e desligar vale só para ela; ao voltar para o app religa e envia; fechou a viagem, para', 'index.html?m=1',
      "(async()=>{"+MK+"let z=[],put=[],del=0,cb=null,ws=0,cl=0,W=ms=>new Promise(r=>setTimeout(r,ms));Object.defineProperty(navigator,'geolocation',{configurable:true,value:{watchPosition:f=>{cb=f;return ++ws},clearWatch:()=>{cl++;cb=null},getCurrentPosition(){}}});let f0=window.fetch;window.fetch=async(u,o)=>{if(/estado\\/pos\\/0/.test(u)){if(o.method=='PUT')put.push(JSON.parse(o.body));else if(o.method=='DELETE')del++;return new Response('null')}if(/\\/estado\\//.test(u))return new Response('null');return f0(u,o)};TOK='t';EXP=Date.now()+9e6;on=1;push=()=>{};pull=async()=>{};"
      "localStorage.ePos='';localStorage.ePosX='';POSDEN=0;let fix=()=>cb&&cb({coords:{latitude:-21.2,longitude:-50.4,accuracy:9,heading:null,speed:0}}),btn=()=>document.querySelector('#nxtop [data-a=pos]'),on_=()=>!!btn()&&btn().getAttribute('aria-pressed')=='true';S.day=today();S.items=[mk('A',1,{}),mk('B',2,{})];S.trip=[1,1,1,1];S.out=[false,false,false,false];R();if(POSW!=null)posStop();z.push(POSW==null);"
      "S.out[0]=true;S.ots=[Date.now(),0,0,0];R();z.push(POSW!=null,on_());fix();await W(80);z.push(put.length==1&&put[0].la==-21.2);"
      "let c0=cl;document.dispatchEvent(new Event('visibilitychange'));fix();await W(80);z.push(cl==c0+1,put.length==2);"
      "btn().click();await W(60);z.push(POSW==null,!on_(),del>=1);R();z.push(POSW==null);btn().click();z.push(POSW!=null,on_());btn().click();S.trip[0]=2;S.items.forEach(i=>i.rd=2);R();z.push(POSW!=null);S.out[0]=false;R();z.push(POSW==null);return z.map(Number).join('')})()", r'^1{14}$', vw=320, vh=693)

teste('POSLOJA', '8.42', 'Mapa da loja: na rua, o último lugar do motorista fica apagado com "há 25 min"; posição de antes da viagem ou sem viagem na rua não aparece', 'index.html?leaflet=real',
      "(async()=>{"+MK+"let w=ms=>new Promise(r=>setTimeout(r,ms)),V=()=>[...document.querySelectorAll('#map .vmk')],n=Date.now(),z=[];setTab('map');await w(500);let p=m=>({la:o[0],lo:o[1],ts:n-m*6e4});S.out=[true,false];S.ots=[n-40*6e4,0];POS={0:p(25)};drawPos();z.push(V().length==1,V()[0].dataset.ago=='há 25 min',V()[0].querySelector('canvas').style.opacity=='0.5');POS={0:p(0)};drawPos();z.push(!V()[0].dataset.ago);POS={0:p(700)};drawPos();z.push(V().length==0);S.out=[false,false];POS={0:p(25)};drawPos();z.push(V().length==0,posAgo(65*6e4)=='há 1h05');return z.map(Number).join('')})()", r'^1{7}$')

teste('VANBAIXO', '8.43', 'Navegação: a van fica mais embaixo na tela (mais rua à frente), sem encostar no nome da rua, na velocidade nem nos botões, em 2D e 3D (320 px)', 'index.html?m=1&leaflet=real',
      "(async()=>{"+MK+"document.head.insertAdjacentHTML('beforeend','<style>#lg{display:none!important}</style>');let q1=x=>document.querySelector(x),w=ms=>new Promise(r=>setTimeout(r,ms)),K=Math.cos(o[0]*RD),P=(x,y)=>[o[0]+y/110574,o[1]+x/(111320*K)],z=[];window.meRoute=()=>{};S.items=[mk('A',1,{rua:'Rua Exemplo Comprida',num:'2299',cli:'Cliente Com Nome Comprido de Teste Ltda',c:P(300,400)})];S.trip=[1,1];S.out=[Date.now(),false];save();setTab('map');"
      "MEL={id:'A',pts:[P(0,0),P(0,400),P(300,400)],km:.7,min:2,said:{},ins:[{o:400,m:'TURN_RIGHT',t:'Vire à direita para a Rua Exemplo',st:'Rua Exemplo'}],from:o,ts:Date.now(),st0:'Rua Orestes Exemplo Comprida'};for(let tilt of[false,true]){NTILT=tilt;MYP={la:P(0,50)[0],lo:P(0,50)[1],ac:5,sp:0,hd:0,ts:Date.now()};MEF=1;fsSet(1);navOn();await w(700);"
      "let v=q1('#van3'),c=v.getContext('2d'),d=c.getImageData(0,0,v.width,v.height).data,r=v.getBoundingClientRect(),y0=1e9,y1=0,x0=1e9,x1=0;for(let i=3;i<d.length;i+=4)if(d[i]>200){let k=(i-3)/4,x=k%v.width,y=k/v.width|0;y0=Math.min(y0,y);y1=Math.max(y1,y);x0=Math.min(x0,x);x1=Math.max(x1,x)}let s=r.width/v.width,B={l:r.left+x0*s,r:r.left+x1*s,t:r.top+y0*s,b:r.top+y1*s},hit=e=>{let a=e.getBoundingClientRect();return a.width&&a.left<B.r+2&&a.right>B.l-2&&a.top<B.b+2&&a.bottom>B.t-2};"
      "let bar=q1('#mebar').getBoundingClientRect().top,els=[...document.querySelectorAll('#mapclip>*, #mebar, body>button')].filter(e=>!e.contains(v)&&!['map','navme','van3','nvlabs'].includes(e.id)&&getComputedStyle(e).pointerEvents!='x'&&e.getBoundingClientRect().height<200&&getComputedStyle(e).display!='none');let h=els.filter(hit).map(e=>e.id||e.className);z.push(Math.abs(bar-92-NAVCY-q1('#mapclip').getBoundingClientRect().top)<=2?1:'<'+[bar,NAVCY]+'>',h.length?'<'+h+'>':1,B.b<bar-54?1:'<b'+[B.b,bar]+'>',B.t>q1('#navb').getBoundingClientRect().bottom+150);navOff();await w(200)}return z.map(x=>typeof x=='string'?x:+x).join('')})()", r'^1{8}$', vw=320, vh=693)

teste('ROTATUDO', '8.44', 'Rota mostra a viagem inteira: paradas feitas e que faltam, loja, van e toda a linha (que vai além dos pinos) cabem entre a faixa, o cartão e os botões, na navegação', 'index.html?m=1&leaflet=real',
      "(async()=>{"+MK+"document.head.insertAdjacentHTML('beforeend','<style>#lg{display:none!important}</style>');let q1=x=>document.querySelector(x),w=ms=>new Promise(r=>setTimeout(r,ms)),K=Math.cos(o[0]*RD),P=(x,y)=>[o[0]+y/110574,o[1]+x/(111320*K)],z=[];window.meRoute=()=>{};S.items=[mk('A',1,{c:P(400,2500),done:true,doneTs:Date.now()-9e5}),mk('B',2,{c:P(-2600,2700),done:true,doneTs:Date.now()-6e5}),mk('C',3,{c:P(-1800,-900)})];S.trip=[1,1];S.out=[Date.now(),false];save();setTab('map');"
      "MEL={id:'C',pts:[P(-2500,-200),P(-3600,-300),P(-1800,-900)],km:2,min:4,said:{},ins:[{o:900,m:'TURN_LEFT',t:'Vire',st:'Rua B'}],from:o,ts:Date.now(),st0:''};MYP={la:P(-2500,-200)[0],lo:P(-2500,-200)[1],ac:5,sp:0,hd:0,ts:Date.now()};MEF=1;fsSet(1);navOn();await w(500);let far=P(-4200,1200);L.polyline([P(-2600,2700),far,P(-1800,-900)],{color:'#3B82F6'}).addTo(g);"
      "q1('#ovb').click();await w(1100);let R=map.getZoom(),c=q1('#mapclip').getBoundingClientRect(),sc=p=>{let a=map.project(p,R),b=map.project(NVC,R);return[c.width/2+a.x-b.x,NAVCY+a.y-b.y]},nb=q1('#navb').getBoundingClientRect().bottom-c.top,mt=q1('#mebar').getBoundingClientRect().top-c.top,V=ovPts(),ok=p=>{let s=sc(p);return s[0]>20&&s[0]<c.width-58&&s[1]>nb+10&&s[1]<mt-50};z.push(V.length>=9,V.every(ok),ok(far),ok(P(400,2500)),ok(P(-2600,2700)),ok(P(-3600,-300)),ok(o));let sp=V.map(sc),ex=Math.max(...sp.map(a=>a[0]))-Math.min(...sp.map(a=>a[0])),ey=Math.max(...sp.map(a=>a[1]))-Math.min(...sp.map(a=>a[1]));z.push(ex>c.width*.5||ey>(mt-nb)*.5);return z.map(Number).join('')})()", r'^1{8}$', vw=320, vh=693)

teste('VOLTALOJA', '8.44', 'Última entrega feita: a navegação segue sozinha para a loja, mesmo com entrega nova esperando; o km calculado da volta é trocado pelo rodado (não soma em dobro); chegou, sai da navegação e vai para a próxima', 'index.html?m=1&leaflet=real',
      "(async()=>{"+MK+"document.head.insertAdjacentHTML('beforeend','<style>#lg{display:none!important}</style>');let w=ms=>new Promise(r=>setTimeout(r,ms)),K=Math.cos(o[0]*RD),P=(x,y)=>[o[0]+y/110574,o[1]+x/(111320*K)],z=[],go=async(x,y,s=8)=>{let p=P(x,y);if(RB)RB.ts-=6e4*0+4e3;meSet({coords:{latitude:p[0],longitude:p[1],accuracy:6,heading:180,speed:s}});await w(15)};window.meRoute=()=>{};S.day=today();S.hist=[];S.log=[];S.items=[mk('A',1,{c:P(0,2000)})];S.trip=[1,1];S.out=[true,false];S.ots=[Date.now()-9e5,0];S.ret=[0,0];save();setTab('map');await go(0,2000,0);z.push(meNext().id=='A');"
      "let it=S.items[0];it.done=true;it.doneTs=Date.now();save();lastChk(0);await w(700);let h=S.hist[0],k0=h.km,kr=h.kr;z.push(S.hist.length==1,!!meNext().volta,!!NAVON,!!document.querySelector('#navb'),kr>1,(POSDEN=0,posOn()));S.items.push(mk('N',1,{rd:2,c:P(500,500)}));z.push(!!meNext().volta);"
      "for(let x=0;x<=600;x+=100)await go(x,2000);for(let y=1900;y>=0;y-=100)await go(600,y);z.push(Math.abs(RB.km-2600)<60?1:'<'+RB.km+'>',h.km==k0);for(let x=500;x>=0;x-=100)await go(x,0);z.push(!S.ret[0],Math.abs(h.kv-3.2)<.15?1:'<'+h.kv+'>',Math.abs(h.km-(k0-kr+3.2))<.2?1:'<'+[h.km,k0,kr]+'>',Math.abs(kmDia(0)-h.km)<.01);let k1=h.km;await go(0,0,0);z.push(h.km==k1,meNext().id=='N');await w(3700);z.push(!NAVON,(POSDEN=0,!posOn()));return z.map(x=>typeof x=='string'?x:+x).join('')})()", r'^1{18}$', vw=320, vh=693)

teste('VOLTAKM', '8.44', 'Km da volta: app fechado na volta mantém o km calculado; a loja recebe o km medido do motorista uma vez só; viagem apagada não é recriada no banco', 'index.html?m=1',
      "(async()=>{"+MK+"let z=[],wr=[],D=today(),K=Math.cos(o[0]*RD),P=(x,y)=>[o[0]+y/110574,o[1]+x/(111320*K)];S.day=D;S.hist=[{day:D,drv:0,trip:1,n:1,km:6,kr:3,ak:'k1',ts:1},{day:D,drv:0,trip:2,n:1,km:7,kr:3,ak:'k2',ts:2}];S.log=[];let h=S.hist[0];save=()=>{};retEnd({t:1,d:0,ak:'k1',km:2600,gap:2600,p:P(0,100),p0:P(0,2000),ts:5},P(0,50));z.push(h.km==6,h.kv==null);"
      "retGet({kv0:'k2=8.5=4.5'});z.push(S.hist[1].km==8.5);retGet({kv0:'k2=9.9=5'});z.push(S.hist[1].km==8.5);let f0=window.fetch;window.fetch=async(u,q)=>{if(/estado/.test(u)){if(q&&q.method!='GET')wr.push(q.method+String(u).match(/estado\\/([^.]*)/)[1]);return new Response('null')}return f0(u,q)};TOK='t';EXP=Date.now()+9e6;on=1;await retSend(S.hist[1]);z.push(wr.length==0);return z.map(Number).join('')})()", r'^1{5}$')

async def main():
    so = [a for a in sys.argv[1:] if not a.startswith('--parte=')]
    # --parte=1/4 roda só um quarto dos testes: assim dá para rodar as partes ao mesmo tempo
    for a in sys.argv[1:]:
        if a.startswith('--parte='):
            k, n = map(int, a[8:].split('/'))
            T[:] = T[k-1::n]
    falhou = 0
    for t in T:
        if so and t['cod'] not in so: continue
        try:
            os.environ['VH'] = str(t['vh'] or '')
            out, errs = await harness.run(t['url'], [('r', t['js'], 200)], t['vw'])
            r = out[0].split(': ', 1)[1] if out else '(nada)'
        except Exception as e:
            r, errs = 'EXC ' + str(e)[:200], []
        ok = re.search(t['espera'], r) is not None and (not t['ne'] or not errs)
        falhou += 0 if ok else 1
        print(('ok     ' if ok else 'FALHOU ') + f"{t['cod']:7} v{t['v']:9} {t['oque']}" + ('' if ok else f"\n        recebido: {r}\n        erros: {errs[:3]}"))
    print(f"\n{len([t for t in T if not so or t['cod'] in so])-falhou} ok, {falhou} falharam")
    sys.exit(1 if falhou else 0)

if hasattr(sys.stdout,'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
asyncio.run(main())
