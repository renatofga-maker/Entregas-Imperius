"""Simulador do app para testes: abre o index.html no Chrome sem internet, com TomTom, Firebase e a IA imitados."""
import re
import json,asyncio,sys,math
from playwright.async_api import async_playwright
import os
HERE=os.path.dirname(os.path.abspath(__file__))
APP=os.path.join(HERE,'..')+'/'
stub=open(os.path.join(HERE,'leaflet-stub.js'),encoding='utf-8').read()
# o Leaflet de verdade (BSD-2), para os testes de movimento do mapa: abra com &leaflet=real
real=open(os.path.join(HERE,'leaflet-1.9.4.js'),encoding='utf-8').read()
import tempfile,shutil
SHOTS=os.environ.get('SHOTS',tempfile.gettempdir())
# Chrome: variável CHROME, senão procura no Linux, Windows e Mac (antes era só /usr/bin/google-chrome)
def _chrome():
  for c in [os.environ.get('CHROME'),'/usr/bin/google-chrome',shutil.which('google-chrome'),shutil.which('chrome'),
            r'C:\Program Files\Google\Chrome\Application\chrome.exe',r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe',
            os.path.expandvars(r'%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe'),
            '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome']:
    if c and os.path.isfile(c): return c
  return None
CHROME=_chrome()
ORG=None
AIQ=[]
async def run(url,steps,vw=390,tag=''):
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME,args=['--no-sandbox','--disable-audio-output'])
    ctx=await b.new_context(viewport={'width':vw,'height':int(__import__('os').environ.get('VH') or 0) or (800 if vw>1000 else 844)},accept_downloads=True)
    pg=await ctx.new_page()
    errs=[]
    pg.on('pageerror',lambda e:errs.append('PAGEERROR '+str(e)))
    pg.on('console',lambda m:errs.append('CONSOLE '+m.text) if m.type=='error' and 'Failed to load resource' not in m.text and 'net::' not in m.text else None)
    pg.on('dialog',lambda d:asyncio.ensure_future(d.accept()))
    async def h(route):
      u=route.request.url
      if u.startswith('http://app.test/'):
        f=u.split('http://app.test/')[1].split('?')[0] or 'index.html'
        try:
          data=open(APP+f,'rb').read()
        except: return await route.fulfill(status=404,body='nf')
        ct='text/html' if f.endswith('.html') else 'text/javascript' if f.endswith('.js') else 'application/manifest+json' if 'manifest' in f else 'application/json' if f.endswith('.json') else 'image/png'
        return await route.fulfill(body=data,content_type=ct)
      if 'imperius-ia' in u:
        bd=json.loads(route.request.post_data or '{}');AIQ.append(bd)
        if bd.get('mode')=='corrigir':
          t=bd.get('text','')
          if 'segunda' in t: d={'acoes':[{'tipo':'alterar','linha':2,'entrega':{'rua':'Rua Humaitá','num':'754','bai':'Centro','cli':'Cliente X','pg':'din','vl':30,'troco':50,'ate':'','obs':''}}],'resumo':'Linha 2: número 835 → 754'}
          elif 'última' in t: d={'acoes':[{'tipo':'remover','linha':3}],'resumo':'Linha 3 removida'}
          elif 'também' in t: d={'acoes':[{'tipo':'adicionar','entrega':{'rua':'Rua Tiradentes','num':'455','cli':'Marcos','pg':'pago'}}],'resumo':'1 entrega nova'}
          else: d={'acoes':[],'resumo':'Não sei qual linha'}
          return await route.fulfill(body=json.dumps({'ok':True,'data':d,'used':'mock'}),content_type='application/json')
        if bd.get('img'):
          if AIQ and AIQ[0].get('text')=='FAILIMG': return await route.fulfill(status=502,body='{}')
          d={'entregas':[{'rua':'Rua Humaitá','num':'835','bai':'Vila Mendonça','cli':'Oral Unic','pg':'','vl':55.8,'troco':None,'ate':'','obs':''}],'buscas':[],'pergunta':''}
          return await route.fulfill(body=json.dumps({'ok':True,'data':d,'used':'mock-img'}),content_type='application/json')
        if bd.get('mode')=='pergunta': d={'resposta':'Faltam 2 entregas. CTXLEN=%d'%len(bd.get('ctx',''))}
        elif 'quantas' in bd.get('text',''): d={'entregas':[],'buscas':[],'pergunta':'quantas entregas faltam?'}
        elif 'FAIL' in bd.get('text',''): return await route.fulfill(status=502,body='{}')
        else: d={'entregas':[{'rua':'Belarmino Pires','num':'574','bai':'','cli':'Cliente W','pg':'car','vl':45,'troco':None,'ate':'15:00','obs':''},{'rua':'Rua Humaitá','num':'835','bai':'Centro','cli':'Cliente X, Souza','pg':'din','vl':30,'troco':50,'ate':'','obs':''}],'buscas':[{'q':'oral unic','perto':''}],'pergunta':''}
        return await route.fulfill(body=json.dumps({'ok':True,'data':d,'used':'mock'}),content_type='application/json')
      if 'leaflet=real' in url and 'leaflet' in u and u.endswith('.css'):return await route.fulfill(body=open(os.path.join(HERE,'leaflet-1.9.4.css'),encoding='utf-8').read(),content_type='text/css')
      if 'leaflet' in u and u.endswith('.js'):return await route.fulfill(body=(real if 'leaflet=real' in url else stub),content_type='text/javascript')
      if 'overpass' in u:
        names=['Rua Cornélio Pires','Avenida Prestes Maia','Avenida Treze de Maio','Rua General Glicério','Rua Bandeirantes','Rua Floriano Peixoto','Rua Tiradentes','Rua Marechal Deodoro','Rua Quinze de Novembro','Rua Sete de Setembro','Avenida Brasília','Rua Antônio Pires do Rio','Rua Duque de Caxias','Rua Luís Pereira Barreto','Avenida Joaquim Pompeu de Toledo','Rua Cussy de Almeida Júnior','Rua Gastão Vidigal']+['Rua Teste %d'%k for k in range(220)]
        return await route.fulfill(body='\n'.join(names),content_type='text/csv')
      if '/poiSearch/' in u:
        j={'results':[{'type':'POI','poi':{'name':'Itaú'},'address':{'streetName':'Rua Luís Pereira Barreto','streetNumber':'76','neighbourhood':'Centro','municipality':'Araçatuba'},'position':{'lat':-21.20735,'lon':-50.43899}},{'type':'POI','poi':{'name':'Itaú'},'address':{'streetName':'Rua Marcílio Dias','streetNumber':'1166','neighbourhood':'Paraíso','municipality':'Araçatuba'},'position':{'lat':-21.1983,'lon':-50.4516}},{'type':'POI','poi':{'name':'Itaú'},'address':{'streetName':'Rua Barão do Rio Branco','streetNumber':'655','municipality':'Birigui'},'position':{'lat':-21.2916,'lon':-50.3414}}]}
        return await route.fulfill(body=json.dumps(j),content_type='application/json')
      if 'api.tomtom.com/search' in u:
        h_=abs(hash(u))%1000/1000*6.28
        import urllib.parse as up
        qq=up.unquote(u.split('/geocode/')[1].split('.json')[0]) if '/geocode/' in u else ''
        stq=re.sub(r'\s*\d+\w?$','',qq.split(',')[0]).strip() or 'Rua X'
        mk=lambda st,la,lo,ba:{'type':'Point Address','position':{'lat':la,'lon':lo},'address':{'streetName':st,'municipality':'Araçatuba','countrySubdivision':'SP','neighbourhood':ba,'streetNumber':'1'}}
        lq=qq.lower()
        if 'birigui' in lq: R=[{'type':'Point Address','position':{'lat':-21.2893,'lon':-50.3391},'address':{'streetName':stq,'municipality':'Birigui','countrySubdivision':'SP','neighbourhood':'Centro','streetNumber':'1'}},mk(stq,-21.2089,-50.4328,'Centro')]
        elif 'belarmino' in lq: R=[mk('Rua Cornélio Pires',-21.1841609,-50.442796,'Ipanema'),mk('Rua Antônio Pires do Rio',-21.1894417,-50.448862,'')]
        elif 'treze maia' in lq: R=[mk('Avenida Treze de Maio',-21.1471235,-50.4649639,'Jardim Atlântico'),mk('Avenida Prestes Maia',-21.1868522,-50.4537371,'')]
        else: R=[mk(stq,-21.2089+0.01*math.cos(h_),-50.4328+0.01*math.sin(h_),'Centro')]
        j={'results':R}
        return await route.fulfill(body=json.dumps(j),content_type='application/json')
      if '/routing/matrix/' in u:
        body=json.loads(route.request.post_data or '{}');O=[(p['point']['latitude'],p['point']['longitude']) for p in body.get('origins',[])];D=[(p['point']['latitude'],p['point']['longitude']) for p in body.get('destinations',[])]
        hv=lambda a,b:math.hypot((b[1]-a[1])*math.cos(math.radians(a[0])),(b[0]-a[0]))*111.2*1.35
        data=[{'originIndex':i,'destinationIndex':j,'routeSummary':{'lengthInMeters':int(hv(a,b)*1000),'travelTimeInSeconds':int(hv(a,b)/22*3600)+40}} for i,a in enumerate(O) for j,b in enumerate(D)]
        return await route.fulfill(body=json.dumps({'data':data,'statistics':{'totalCount':len(data),'successes':len(data),'failures':0}}),content_type='application/json')
      if '/reverseGeocode/' in u:
        return await route.fulfill(body=json.dumps({'addresses':[{'address':{'streetName':'Rua Teste Reversa','streetNumber':'12','municipalitySubdivision':'Jardim Teste'}}]}),content_type='application/json')
      if 'api.tomtom.com/routing' in u:
        pts=u.split('/calculateRoute/')[1].split('/json')[0].split(':');pts=[list(map(float,x.split(','))) for x in pts];n=len(pts)
        legs=[{'points':[{'latitude':pts[i][0],'longitude':pts[i][1]},{'latitude':pts[i+1][0],'longitude':pts[i+1][1]}]} for i in range(n-1)]
        hv=lambda a,b:math.hypot((b[1]-a[1])*math.cos(math.radians(a[0])),(b[0]-a[0]))*111.2*1.3
        for i_,lg in enumerate(legs): d_=hv(pts[i_],pts[i_+1]);lg['summary']={'lengthInMeters':int(d_*1000),'travelTimeInSeconds':int(d_/25*3600)+(37 if (i_%3==1) else 0)}
        tl=sum(l['summary']['lengthInMeters'] for l in legs);ts=sum(l['summary']['travelTimeInSeconds'] for l in legs)
        j={'routes':[{'summary':{'lengthInMeters':tl,'travelTimeInSeconds':ts},'legs':legs}]}
        if 'instructionsType' in u and n==2:
          A,B=pts;Cn=[B[0],A[1]];hm=lambda a,b:math.hypot((b[1]-a[1])*math.cos(math.radians(a[0])),(b[0]-a[0]))*111200
          d1=hm(A,Cn);d2=hm(Cn,B);j['routes'][0]['legs'][0]['points']=[{'latitude':p_[0],'longitude':p_[1]} for p_ in (A,Cn,B)]
          rgt=(B[1]>A[1])==(B[0]>A[0])
          j['routes'][0]['guidance']={'instructions':[{'routeOffsetInMeters':0,'maneuver':'DEPART','message':'Saia'},{'routeOffsetInMeters':int(d1),'maneuver':'TURN_RIGHT' if rgt else 'TURN_LEFT','message':('Vire à direita' if rgt else 'Vire à esquerda')+' na Rua Teste','street':'Rua Teste'},{'routeOffsetInMeters':int(d1+d2),'maneuver':'ARRIVE','message':'Você chegou ao destino'}]}
        if 'computeBestOrder' in u: j['optimizedWaypoints']=[{'providedIndex':i,'optimizedIndex':i} for i in range(n-2)]
        return await route.fulfill(body=json.dumps(j),content_type='application/json')
      return await route.abort()
    await pg.route('**/*',h)
    await pg.goto('http://app.test/'+url);await pg.wait_for_timeout(1500)
    out=[]
    for name,js,wait in steps:
      try:
        if name.startswith('TYPE'):
          await pg.keyboard.type(js,delay=60);r='typed'
        else: r=await pg.evaluate(js)
        await pg.wait_for_timeout(wait)
        out.append(f'{name}: {r}')
      except Exception as e: out.append(f'{name}: EXC {str(e)[:200]}')
      if name.startswith('SHOT'):await pg.screenshot(path=f'{SHOTS}/{tag}{name[5:]}.png')
    await b.close()
    return out,errs
if __name__=='__main__':
  import importlib.util
  spec=importlib.util.spec_from_file_location('sc',sys.argv[1]);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
  out,errs=asyncio.run(run(m.URL,m.STEPS,getattr(m,'VW',390),getattr(m,'TAG','')))
  print('\n'.join(out));print(getattr(m,'TAG',''),'ERRORS:',len(errs));print('\n'.join(errs[:30]))
