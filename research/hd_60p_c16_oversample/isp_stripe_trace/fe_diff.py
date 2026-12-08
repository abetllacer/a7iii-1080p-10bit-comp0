import sys,struct
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "..", "..", "tools"))
import disasm as D
B=D.BASE;DATA=D.DATA
recs={'c16a':0x63e0f718,'c16b':0x63e10198,'6Ka':0x63e0d798,'6Kb':0x63e12b98,'5Ka':0x63e10c18,'5Kb':0x63e0ad98,'HD60a':0x63e0c298,'HD60b':0x63e0a858,'S60a':0x63e0cd18,'S60b':0x63e0e758,'HD30':0x63e0e218,'S30':0x63e0bd58}
# record size: guess from spacing
addrs=sorted(recs.values()); print('spacings',set(b-a for a,b in zip(addrs,addrs[1:])))
N=0x580
rows={k:struct.unpack_from('<%dH'%(N//2),DATA,v-B) for k,v in recs.items()}
names=list(recs)
print('off   '+' '.join(f'{n:>6}' for n in names))
for i in range(N//2):
    vals=[rows[n][i] for n in names]
    if len(set(vals))>1:
        print(f'{i*2:#05x} '+' '.join(f'{v:6d}' for v in vals))
