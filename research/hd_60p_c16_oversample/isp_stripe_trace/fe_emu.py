import sys,struct
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "..", "..", "tools"))
import disasm as D
from unicorn import *
from unicorn.arm_const import *
B=D.BASE; DATA=D.DATA
mu=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
top=(B+len(DATA)+0xfffff)&~0xfffff
mu.mem_map(B&~0xfff, 0x66000000-(B&~0xfff))
mu.mem_write(B,DATA)
STK=0x65f00000; STOP=0x65e00000
mu.mem_write(STOP,b'\x00\xbf'*8)
def lookup(mode,sub,b0=0,b1=0):
    arg=STK-0x1000
    mu.mem_write(arg,struct.pack('<IIIBBxx',mode,0,sub,b0,b1))
    mu.reg_write(UC_ARM_REG_SP,STK); mu.reg_write(UC_ARM_REG_R0,arg)
    mu.reg_write(UC_ARM_REG_LR,STOP|1)
    mu.emu_start(0x637872c4|1,STOP,count=2000)
    return mu.reg_read(UC_ARM_REG_R0)
modes=[struct.unpack_from('<I',DATA,0x63e20978-B+4*i)[0] for i in range(47)]
def u16(a,o): return struct.unpack_from('<H',bytes(mu.mem_read(a+o,2)))[0]
def s16(a,o): return struct.unpack_from('<h',bytes(mu.mem_read(a+o,2)))[0]
seen=set()
for slot,m in enumerate(modes):
    if m in seen: continue
    seen.add(m)
    out=[]
    for b0 in (0,1):
      for sub in (0,1,0xa,0x19):
        r=lookup(m,sub,b0,0)
        if r: out.append(f"b500={b0} sub{sub:#x}@{r:#x} d0={u16(r,0xd0)}x{u16(r,0xd2)} 98={s16(r,0x98)} a0={s16(r,0xa0)} f0={u16(r,0xf0)} bc={u16(r,0xbc)}x{u16(r,0xbe)}")
    print(f"slot{slot:2d} mode {m:#04x}: "+(" | ".join(out) if out else "none"))
