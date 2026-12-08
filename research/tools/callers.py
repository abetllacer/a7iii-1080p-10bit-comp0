import sys,struct
from capstone import *
FW=__import__("os").environ.get("AVCAM_BIN", "av-cam.bin")
d=open(FW,'rb').read(); B=0x635c6000
md=Cs(CS_ARCH_ARM,CS_MODE_THUMB)
def callers(T):
    r=[]
    for off in range(0,len(d)-4,2):
        h1,h2=struct.unpack_from('<HH',d,off)
        if (h1&0xf800)==0xf000 and (h2&0xd000) in (0xd000,0x9000,0xc000):
            S=(h1>>10)&1; J1=(h2>>13)&1; J2=(h2>>11)&1
            imm=(S<<24)|((1^(J1^S))<<23)|((1^(J2^S))<<22)|((h1&0x3ff)<<12)|((h2&0x7ff)<<1)
            if S: imm-=1<<25
            t=B+off+4+imm
            if (h2&0xd000)==0xc000: t&=~3
            if t==T&~1 : r.append(B+off)
    return r
def dis(a,n):
    for i in md.disasm(d[a-B:a-B+n],a): print(hex(i.address),i.mnemonic,i.op_str)
def fstart(a,lim=0x400):
    s=a
    while s>a-lim:
        h=struct.unpack_from('<H',d,s-B)[0]
        if h==0xe92d or (h&0xff00)==0xb500: return s
        s-=2
if __name__=='__main__':
    for t in sys.argv[1:]:
        print(t,[hex(x) for x in callers(int(t,16))])
