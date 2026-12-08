import json, glob, sys, math
HL1=[]; HL2=[]
WIN=240
bars={}
for f in glob.glob(sys.argv[1]+'/*.txt'):
    for r in json.load(open(f))['data']['results']:
        bars[r['symbol']]=[b for b in r['bars'] if not b.get('interpolated')]
META={}
for f in glob.glob('/home/user/scan4/*.txt'):
    for r in json.load(open(f))['data']['result']['results']:
        c=r['columns']; META[r['ticker']]={'name':c.get('Name',''),'mcap':float(c['Market cap']),'last':float(c['Last']),'vol':float(c.get('Volume') or 0)}
added=0
for f in glob.glob('/home/user/today4/*.txt'):
    for r in json.load(open(f))['data']['results']:
        b=[x for x in r['bars'] if not x.get('interpolated')]
        if not b or r['symbol'] not in bars: continue
        m=META.get(r['symbol'],{})
        cl=m.get('last') or float(b[-1]['close_price'])
        bars[r['symbol']].append({'begins_at':'2026-12-07T00:00:00Z','open_price':b[0]['open_price'],'high_price':str(max(max(float(x['high_price']) for x in b),cl)),'low_price':str(min(min(float(x['low_price']) for x in b),cl)),'close_price':str(cl),'volume':int(m.get('vol') or sum(x['volume'] for x in b))})
        added+=1
print('today bars added',added,file=sys.stderr)
SECT={'101':'Basic Materials','102':'Consumer Cyclical','103':'Financial Services','104':'Real Estate','205':'Consumer Defensive','206':'Healthcare','207':'Utilities','308':'Communication Services','309':'Energy','310':'Industrials','311':'Technology'}
FUND={}
for f in glob.glob('/home/user/meta5/*.txt'):
    for r in json.load(open(f))['data']['result']['results']:
        c=r['columns']
        def num(k):
            try: return float(c.get(k))
            except: return None
        FUND[r['ticker']]={'sector':SECT.get(c.get('Sector'),'Other'),'pe':num('P/E'),'fpe':num('Forward P/E')}
for s,sec,pe in [('GFL','Industrials',-64.16),('BUD','Consumer Defensive',16.78),('MEOH','Basic Materials',13.29),('TEL','Technology',19.14),('LYFT','Technology',2.36),('AME','Industrials',33.25),('WHD','Energy',46.35),('CLF','Basic Materials',-13.73),('HRI','Industrials',39.70),('SEI','Energy',70.23)]:
    FUND.setdefault(s,{'sector':sec,'pe':pe,'fpe':None})
def sma(a,n):
    o=[None]*len(a); s=0
    for i,x in enumerate(a):
        s+=x
        if i>=n: s-=a[i-n]
        if i>=n-1: o[i]=s/n
    return o
def ema(a,n):
    o=[None]*len(a); k=2/(n+1); e=None
    for i,x in enumerate(a):
        if x is None: continue
        e=x if e is None else x*k+e*(1-k); o[i]=e
    return o
def rma(a,n):
    o=[None]*len(a); r=None; buf=[]
    for i,x in enumerate(a):
        if x is None: continue
        if r is None:
            buf.append(x)
            if len(buf)==n: r=sum(buf)/n; o[i]=r
        else: r=(r*(n-1)+x)/n; o[i]=r
    return o
def fit(kind,piv,hi,lo,c,s,N,atr,last,win,allow_neg,mintouch=2,minspan=15,maxd=None):
    best=None; src=hi if kind=='R' else lo; sg=1 if kind=='R' else -1
    for ai,a in enumerate(piv):
        for b in piv[ai+1:]:
            if b-a<minspan: continue
            m=(src[b]-src[a])/(b-a)
            if m<0 and not allow_neg: continue
            L=lambda t:src[a]+m*(t-a); end=L(N-1)
            if kind=='S' and not end<last: continue
            if kind=='R' and not end>last: continue
            ok=True; poke=0
            for t in range(a,N):
                if sg*(c[t]-L(t))>0.3*atr: ok=False;break
                if sg*(src[t]-L(t))>0.6*atr: poke+=1
            if not ok or poke>3: continue
            tp=[p for p in piv if p>=a and abs(src[p]-L(p))<=0.6*atr]
            if len(tp)<mintouch: continue
            dist=abs(end/last-1)*100
            if len(tp)<3 and dist>12: continue
            if maxd is not None and abs(end-last)>maxd: continue
            score=len(tp)+2.0*max(0,1-dist/8)+0.4*(N-1-a)/win+0.4*(b-s)/win
            if best is None or score>best[0]: best=(score,a,b,m,tp)
    if not best: return None
    _,a,b,m,tp=best
    return {'k':kind,'a':a,'pa':src[a],'m':m,'end':src[a]+m*(N-1-a),'touch':[[p,src[p]] for p in tp]}
def pivots(h,l,s,N,K):
    ph=[i for i in range(s,N-min(3,K)) if h[i]==max(h[max(s,i-K):i+K+1])]
    pl=[i for i in range(s,N-min(3,K)) if l[i]==min(l[max(s,i-K):i+K+1])]
    return ph,pl
out=[]
for sym,b in bars.items():
    if sym not in META or len(b)<80: continue
    o=[float(x['open_price']) for x in b]; h=[float(x['high_price']) for x in b]
    l=[float(x['low_price']) for x in b]; c=[float(x['close_price']) for x in b]
    v=[x['volume'] for x in b]; dt=[x['begins_at'][:10] for x in b]
    N=len(c); s=max(0,N-WIN); last=c[-1]
    tr=[h[0]-l[0]]+[max(h[i]-l[i],abs(h[i]-c[i-1]),abs(l[i]-c[i-1])) for i in range(1,N)]
    atrS=rma(tr,14); atr=atrS[-1]
    ph,pl=pivots(h,l,s,N,6)
    sup=fit('S',pl,h,l,c,s,N,atr,last,WIN,False); res=fit('R',ph,h,l,c,s,N,atr,last,WIN,False)
    # short-term: last 60 bars, K=3, slope either way
    ss=N-60; sph,spl=pivots(h,l,ss,N,3)
    md=max(0.05*last,3*atr); ssup=fit('S',spl,h,l,c,ss,N,atr,last,60,True,2,5,md); sres=fit('R',sph,h,l,c,ss,N,atr,last,60,True,2,5,md)
    def same(A,B): return A and B and abs(A['end']-B['end'])<0.5*atr and A['a']<=B['a']+3 and abs(A['m']-B['m'])*60<0.5*atr
    if same(sup,ssup) or (sup and ssup and set(p[0] for p in ssup['touch'])<=set(p[0] for p in sup['touch'])): ssup=None
    if same(res,sres) or (res and sres and set(p[0] for p in sres['touch'])<=set(p[0] for p in res['touch'])): sres=None
    pts=sorted([(h[i],i) for i in ph]+[(l[i],i) for i in pl]); tol=max(0.8*atr,last*0.01); cl=[]
    for p in pts:
        if cl and p[0]-cl[-1]['m']<=tol: cl[-1]['p'].append(p); cl[-1]['m']=sum(x[0] for x in cl[-1]['p'])/len(cl[-1]['p'])
        else: cl.append({'m':p[0],'p':[p]})
    hz=[g for g in cl if len(g['p'])>=3 and last*0.85<g['m']<last-0.4*atr]
    hz=max(hz,key=lambda g:(len(g['p']),g['m'])) if hz else None
    # indicators
    s20=sma(c,20); s50=sma(c,50); s200=sma(c,200)
    bbu=[None]*N; bbl=[None]*N
    for i in range(19,N):
        w=c[i-19:i+1]; mu=s20[i]; sd=math.sqrt(sum((x-mu)**2 for x in w)/20); bbu[i]=mu+2*sd; bbl[i]=mu-2*sd
    ch=[None]+[c[i]-c[i-1] for i in range(1,N)]
    up=rma([None if x is None else max(x,0) for x in ch],14); dn=rma([None if x is None else max(-x,0) for x in ch],14)
    rsi=[None if (u is None or d is None) else (100 if d==0 else 100-100/(1+u/d)) for u,d in zip(up,dn)]
    pdm=[None]+[ (h[i]-h[i-1]) if (h[i]-h[i-1])>(l[i-1]-l[i]) and (h[i]-h[i-1])>0 else 0 for i in range(1,N)]
    mdm=[None]+[ (l[i-1]-l[i]) if (l[i-1]-l[i])>(h[i]-h[i-1]) and (l[i-1]-l[i])>0 else 0 for i in range(1,N)]
    trr=rma([None]+tr[1:],14); pr=rma(pdm,14); mr=rma(mdm,14)
    pdi=[None if t is None or p is None else 100*p/t for p,t in zip(pr,trr)]
    mdi=[None if t is None or p is None else 100*p/t for p,t in zip(mr,trr)]
    dx=[None if a is None else (0 if a+b_==0 else 100*abs(a-b_)/(a+b_)) for a,b_ in zip(pdi,mdi)]
    adx=rma(dx,14)
    e12=ema(c,12); e26=ema(c,26); macd=[a-b_ for a,b_ in zip(e12,e26)]
    macd=[None if i<25 else macd[i] for i in range(N)]
    sig=ema(macd,9); hist=[None if a is None or b_ is None else a-b_ for a,b_ in zip(macd,sig)]
    bp=[0]+[c[i]-min(l[i],c[i-1]) for i in range(1,N)]; tru=[1]+[max(h[i],c[i-1])-min(l[i],c[i-1]) for i in range(1,N)]
    def av(n,i): return sum(bp[i-n+1:i+1])/max(1e-9,sum(tru[i-n+1:i+1]))
    uo=[None if i<29 else 100*(4*av(7,i)+2*av(14,i)+av(28,i))/7 for i in range(N)]
    anc=min(range(s,N),key=lambda i:l[i]); cv=0; cpv=0; vw=[None]*N
    for i in range(anc,N):
        tp=(h[i]+l[i]+c[i])/3; cpv+=tp*v[i]; cv+=v[i]; vw[i]=cpv/cv
    # monthly classic pivots for last 3 months in window
    months=sorted(set(d[:7] for d in dt[s:]))[-3:]; piv=[]
    for mo in months:
        idx=[i for i in range(N) if dt[i][:7]==mo]
        y,m_=map(int,mo.split('-')); pm=f"{y-1}-12" if m_==1 else f"{y}-{m_-1:02d}"
        pidx=[i for i in range(N) if dt[i][:7]==pm]
        if not pidx: continue
        H=max(h[i] for i in pidx); Lw=min(l[i] for i in pidx); C=c[pidx[-1]]; P=(H+Lw+C)/3
        piv.append({'a':idx[0]-s,'b':idx[-1]-s,'P':P,'R1':2*P-Lw,'S1':2*P-H,'R2':P+(H-Lw),'S2':P-(H-Lw)})
    dp=3 if last<20 else 2
    def R(a,d=dp): return [None if x is None else round(x,d) for x in a[s:]]
    def T(t):
        if not t: return None
        return {'a':t['a']-s,'pa':round(t['pa'],4),'end':round(t['end'],4),'m':round(t['m'],6),'touch':[[p-s,round(q,4)] for p,q in t['touch']]}
    for p in piv:
        for k in 'P R1 S1 R2 S2'.split(): p[k]=round(p[k],dp+1)
    e=max(0,s-60); dpp=3 if last<20 else 2
    rr_=lambda a,dd=dpp:[None if x is None else round(x,dd) for x in a]
    d={'sym':sym,'name':META[sym]['name'],'mcap':META[sym]['mcap'],'d0':dt[s],'dl':dt[-1],'dates':dt[s:],
       'o':rr_(o[e:]),'h':rr_(h[e:]),'l':rr_(l[e:]),'c':rr_(c[e:]),'v':[int(x) for x in v[e:]],'k0':s-e,'m200':rr_(s200[s:]),'va':anc-s,
       'sup':T(sup),'res':T(res),'ssup':T(ssup),'sres':T(sres),'piv':piv,
       'hz':{'p':round(hz['m'],3),'n':len(hz['p']),'a':min(x[1] for x in hz['p'])-s} if hz else None,
       'last':last,'sma50':round(s50[-1],3),'sma200':None if s200[-1] is None else round(s200[-1],3),'atrv':round(atr,3),'p50':round((last/s50[-1]-1)*100,2),
       'rsiv':round(rsi[-1],1),'adxv':None if adx[-1] is None else round(adx[-1],1)}
    F=FUND.get(sym,{'sector':'Other','pe':None,'fpe':None})
    av50=sum(v[-51:-1])/50 if N>51 else sum(v)/N
    import math as _m
    lr=[_m.log(c[i]/c[i-1]) for i in range(N-20,N)]; mu=sum(lr)/20
    vol20=_m.sqrt(sum((x-mu)**2 for x in lr)/19)*_m.sqrt(252)*100
    ap=[(h[i]+l[i]+c[i])/3 for i in range(N)]; esa=ema(ap,10); dd=ema([abs(ap[i]-esa[i]) for i in range(N)],10)
    ci=[(ap[i]-esa[i])/(0.015*dd[i]) if dd[i] else 0 for i in range(N)]; wt1=ema(ci,21); wt2=sma(wt1,4)
    wx=None
    for i in range(N-1,max(N-60,4),-1):
        if wt2[i] is None or wt2[i-1] is None: break
        a0=wt1[i-1]-wt2[i-1]; a1=wt1[i]-wt2[i]
        if a0<=0<a1: wx=('up',N-1-i,round(wt2[i],1)); break
        if a0>=0>a1: wx=('dn',N-1-i,round(wt2[i],1)); break
    d.update({'sector':F['sector'],'pe':F['pe'] if F['pe'] is None else round(F['pe'],1),'fpe':F['fpe'] if F['fpe'] is None else round(F['fpe'],1),
      'avgv':round(av50),'rvol':round(v[-1]/av50,2) if av50 else None,'sma20':round(s20[-1],3),'p20':round((last/s20[-1]-1)*100,2),
      'vol20':round(vol20,1),'atrp':round(atr/last*100,2),'wt1':round(wt1[-1],1),'wt2':round(wt2[-1],1),'wtx':wx[0] if wx else None,'wtxa':wx[1] if wx else None,'wtxl':wx[2] if wx else None})
    d['pS']=round((last/sup['end']-1)*100,2) if sup else None
    d['pR']=round((res['end']/last-1)*100,2) if res else None
    d['rr']=round((res['end']-last)/(last-sup['end']),2) if sup and res else None
    d['rra']=round((res['end']-last)/(last-sup['end']+atr),2) if sup and res else None
    out.append(d)
order={x:i for i,x in enumerate(HL1+HL2)}
out.sort(key=lambda x:(x['pS'] if x['pS'] is not None else 999))
cal=sorted(set(dd for x in out for dd in x['dates']))
for x in out:
    i0=cal.index(x['dates'][0])
    if cal[i0:i0+len(x['dates'])]==x['dates']: x['di']=i0; del x['dates']
json.dump({'cal':cal,'rows':out},open(sys.argv[2],'w'),separators=(',',':'))
print(len(out),'tickers',sum(1 for x in out if 'dates' in x),'own-dates',file=sys.stderr)
