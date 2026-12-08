# Global PIC-aware scan: every (ldr rX,[pc,#imm] ... add rX,pc) pair, at any halfword alignment.
import sys, struct
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "."))
import disasm as D
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB
md=Cs(CS_ARCH_ARM, CS_MODE_THUMB)
DATA=D.DATA; BASE=D.BASE
LO,HI=int(sys.argv[1],16),int(sys.argv[2],16)
CODE_END=int(sys.argv[3],16) if len(sys.argv)>3 else 0x63f00000
hits=[]
# find 16-bit 'add rd, pc' (0x4478 | rd: encoding 0100 0100 D111 1ddd -> 0x4478+rd, rd>7 uses D bit)
for off in range(0, CODE_END-BASE, 2):
    h=struct.unpack_from('<H',DATA,off)[0]
    if (h & 0xff78)==0x4478:
        rd=(h&7)|((h>>4)&8)
        va=BASE+off
        # look back up to 12 halfwords for ldr rd,[pc,#imm]
        for back in range(2,26,2):
            o2=off-back
            h2=struct.unpack_from('<H',DATA,o2)[0]
            lit=None
            if (h2>>11)==0b01001 and ((h2>>8)&7)==rd:  # ldr rd,[pc,#imm8*4]
                tgt=((BASE+o2+4)&~3)+(h2&0xff)*4; lit=D.lit(tgt)
            elif o2>=2:
                w1=struct.unpack_from('<H',DATA,o2)[0]; w2=struct.unpack_from('<H',DATA,o2+2)[0]
                if (w1&0xff7f)==0xf85f and (w2>>12)==rd:  # ldr.w rd,[pc,#+-imm12]
                    imm=w2&0xfff; up=(w1>>7)&1
                    tgt=((BASE+o2+4)&~3)+(imm if up else -imm); lit=D.lit(tgt)
            if lit is not None:
                a=(lit+va+4)&0xffffffff
                if LO<=a<HI: hits.append((va,rd,a))
                break
for va,rd,a in hits: print(f"0x{va:08x} r{rd} = 0x{a:08x}")
print(len(hits),'hits', file=sys.stderr)
