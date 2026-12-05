import sys,re,collections
F=sys.argv[1]
deals=[]
for l in open(F,errors='replace'):
    m=re.match(r'(\d{4})\.(\d\d)\.(\d\d) (\d\d:\d\d:\d\d)\s+deal #(\d+) (buy|sell) ([\d.]+) XAUUSD at ([\d.]+) done',l)
    if m: deals.append((m.group(1),m.group(2),m.group(3),m.group(4),int(m.group(5)),m.group(6),float(m.group(7)),float(m.group(8))))
pos=[];cur=None
for y,mo,d,t,n,side,vol,px in deals:
    if cur is None:
        cur=dict(open=(y,mo,d,t),side=side,vol=vol,px=px,rem=vol,pnl=0.0,parts=0)
    else:
        sgn=1 if cur['side']=='buy' else -1
        cur['pnl']+=sgn*(px-cur['px'])*vol*100
        cur['rem']=round(cur['rem']-vol,2); cur['parts']+=1
        if cur['rem']<=0.0001:
            cur['close']=(y,mo,d,t); pos.append(cur); cur=None
print('deals',len(deals),'positions',len(pos),'open left',cur is not None)
tot=sum(p['pnl'] for p in pos); print('sum price pnl',round(tot,2),'closing deals',sum(p['parts'] for p in pos))
by=collections.OrderedDict()
for p in pos:
    y=p['open'][0]; b=by.setdefault(y,[0,0,0.0,0,0]); b[0]+=1; b[1]+= p['pnl']>0; b[2]+=p['pnl']; b[3]+= p['side']=='buy'
for y,b in by.items(): print(y,'positions',b[0],'winners',b[1],'longs',b[3],'pnl',round(b[2],2))
w=[p['pnl'] for p in pos if p['pnl']>0]; l=[p['pnl'] for p in pos if p['pnl']<=0]
print('pos winners',len(w),'losers',len(l),'avg win',round(sum(w)/len(w),2),'avg loss',round(sum(l)/len(l),2),'PF',round(sum(w)/-sum(l),3))
print('first',pos[0]['open'],'last',pos[-1]['open'])
# equity path by position, peak and trough
eq=100000;peak=eq;mdd=0;path=[]
for p in pos:
    eq+=p['pnl']; peak=max(peak,eq); mdd=max(mdd,peak-eq); path.append((p['close'][0]+'-'+p['close'][1],round(eq)))
print('max closed-position drawdown (price pnl only)',round(mdd,2),'peak',round(peak,2))
print(path[::5])
