"""Usage: fe_mode_diff.py <r1f json>. Lists FE record fields where 6K == 5K != c16 and what the kit sets there."""
import sys, json, struct
import os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
from disasm import DATA, BASE
REC=0x540
def u16s(a): o=a-BASE; return list(struct.unpack_from("<%dH"%(REC//2), DATA, o))
R={"L":{"c16":0x63e0f718,"6K":0x63e0d798,"5K":0x63e10c18,"HD60":0x63e0c298,"S60":0x63e0cd18},
   "R":{"c16":0x63e10198,"6K":0x63e12b98,"5K":0x63e0ad98,"HD60":0x63e0a858,"S60":0x63e0e758}}
kit=json.load(open(sys.argv[1]))
for side in "LR":
    v={k:u16s(a) for k,a in R[side].items()}
    knew={int(f["off"],16):(f["new"],f["why"]) for f in kit["records"][side]["fields"]}
    print(f"== {side}: offsets where 6K==5K != c16 (resized-mode candidates)")
    print("off    c16    6K    5K  HD60   S60   kit   why")
    for i in range(REC//2):
        o=2*i
        a,b,c=v["c16"][i],v["6K"][i],v["5K"][i]
        if b==c and b!=a:
            kn,why=knew.get(o,(a,"(not touched)"))
            flag = "  <-- kit leaves c16" if kn==a else ""
            unres_same = v["HD60"][i]==a and v["S60"][i]==a
            print(f"0x{o:03x} {a:5d} {b:5d} {c:5d} {v['HD60'][i]:5d} {v['S60'][i]:5d} {kn:5d}  {why}{flag}{'  [unresized all = c16]' if unres_same else ''}")
    # ratio fields
    print("ratio +0x20c/+0x20e:", {k:(x[0x20c//2],x[0x20e//2]) for k,x in v.items()})
