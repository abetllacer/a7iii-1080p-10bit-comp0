import sys,struct
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "..", "..", "tools"))
import disasm as D
B=D.BASE;DATA=D.DATA
recs={'c16a':0x63e0f718,'c16b':0x63e10198,'6Ka':0x63e0d798,'6Kb':0x63e12b98,'5Ka':0x63e10c18,'5Kb':0x63e0ad98}
N=0x540
R={k:struct.unpack_from('<%dH'%(N//2),DATA,v-B) for k,v in recs.items()}
g=lambda k,o:R[k][o//2]
post={'H':[],'V':[]}; pre={'H':[],'V':[]}
for o in range(0,N,2):
    for s in 'ab':
        v6=g('6K'+s,o); v5=g('5K'+s,o)
        for ax,io,oo in (('H',0x028,0x050),('V',0x02a,0x052)):
            i6,o6=g('6K'+s,io),g('6K'+s,oo); i5,o5=g('5K'+s,io),g('5K'+s,oo)
            near=lambda v,t,d=80: abs(v-t)<=d
            if near(v6,o6) and not near(v6,i6) and near(v5,o5,48):
                post[ax].append((o,s))
            for half in (2,):
                pass
pk=sorted(set((o,ax) for ax in post for o,s in post[ax]))
print(len(pk),'post-resize field offsets:')
for o,ax in pk:
    print(f"{o:#05x} {ax} c16a={g('c16a',o)} c16b={g('c16b',o)} 6Ka={g('6Ka',o)} 6Kb={g('6Kb',o)} 5Ka={g('5Ka',o)}")
