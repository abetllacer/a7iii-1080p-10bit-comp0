import sys, struct, re
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "."))
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB
import disasm as D
md=Cs(CS_ARCH_ARM, CS_MODE_THUMB)
def run(va,n,quiet=False):
    regs={}; out=[]
    for i in md.disasm(D.DATA[va-D.BASE:va-D.BASE+n], va):
        s=f"0x{i.address:08x}: {i.mnemonic:8s} {i.op_str}"; m=i.mnemonic; ops=[o.strip() for o in i.op_str.split(',')]
        note=''
        if m.startswith('ldr') and '[pc' in i.op_str and m in('ldr','ldr.w'):
            imm=int(i.op_str.split('#')[-1].rstrip(']'),16); t=((i.address+4)&~3)+imm; regs[ops[0]]=D.lit(t); note=f' ; lit 0x{regs[ops[0]]:08x}'
        elif m in('add','add.w') and len(ops)==2 and ops[1]=='pc' and ops[0] in regs and regs[ops[0]] is not None:
            regs[ops[0]]=(regs[ops[0]]+i.address+4)&0xffffffff; note=f' ; = 0x{regs[ops[0]]:08x}'
            v=D.lit(regs[ops[0]]) if D.BASE<=regs[ops[0]]<D.BASE+len(D.DATA) else None
        elif m.startswith('ldr') and re.match(r'\[(\w+)(, #(0x[0-9a-f]+|\d+))?\]',ops[1] if len(ops)>1 else '') :
            mm=re.match(r'\[(\w+)(?:, #(0x[0-9a-f]+|\d+))?\]',ops[1]); b=mm.group(1); off=int(mm.group(2),0) if mm.group(2) else 0
            if b in regs and regs[b] is not None:
                a=regs[b]+off; note=f' ; [0x{a:08x}]'
                if m in('ldr','ldr.w') and D.BASE<=a<D.BASE+len(D.DATA): regs[ops[0]]=D.lit(a); note+=f' -> 0x{regs[ops[0]]:08x}'
                else: regs.pop(ops[0],None)
            else: regs.pop(ops[0],None)
        elif m.startswith('str'):
            mm=re.match(r'\[(\w+)(?:, #(0x[0-9a-f]+|\d+))?\]',ops[1] if len(ops)>1 else '')
            if mm and mm.group(1) in regs and regs[mm.group(1)] is not None:
                note=f' ; STORE -> 0x{regs[mm.group(1)]+(int(mm.group(2),0) if mm.group(2) else 0):08x}'
        else:
            if ops and ops[0] in regs and not m.startswith(('cmp','tst','b','cb','it')): regs.pop(ops[0],None)
        if m.startswith(('bl','blx')): 
            for r in ('r0','r1','r2','r3','ip','lr'): regs.pop(r,None)
        out.append(s+note)
    return out
if __name__=='__main__':
    for l in run(int(sys.argv[1],16),int(sys.argv[2],16)): print(l)
