import struct
b=bytearray(open('result/t.exe','rb').read()); pe=struct.unpack_from('<I',b,0x3c)[0]; o=pe+24; s=o+240
def out(n,f):
    c=bytearray(b); f(c); open(f'result/v_{n}.exe','wb').write(c)
def w16(c,a,v): struct.pack_into('<H',c,a,v)
def w32(c,a,v): struct.pack_into('<I',c,a,v)
out('same',lambda c:None)
def sub(c): w16(c,o+48,6); w16(c,o+50,0)
out('subsystem6',sub)
def osv(c): w16(c,o+40,10)
out('osversion10',osv)
out('no_entropy',lambda c:w16(c,o+70,0x140))
def nobase(c): w16(c,o+70,0x100); w32(c,o+112+40,0); w32(c,o+116+40,0); w16(c,pe+22,struct.unpack_from('<H',c,pe+22)[0]|1)
out('fixed_base',nobase)
def sec(n,v):
    def f(c):
        for i in range(7):
            if c[s+40*i:s+40*i+8].rstrip(b'\0')==n: w32(c,s+40*i+36,v)
    return f
out('idata_writable',sec(b'.idata',0xC0000040))
def noiat(c): w32(c,o+112+96,0); w32(c,o+116+96,0)
out('no_iat_dir',noiat)
def both(c): noiat(c); sec(b'.idata',0xC0000040)(c)
out('writable_no_iat_dir',both)
out('small_stack',lambda c:struct.pack_into('<Q',c,o+80,4096))
def nores(c): w32(c,o+112+16,0); w32(c,o+116+16,0)
out('no_resources',nores)
out('no_checksum',lambda c:w32(c,o+64,0))
