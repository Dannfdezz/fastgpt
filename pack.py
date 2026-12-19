import struct as st
from pathlib import Path
ico=Path('FastGPT.ico').read_bytes()
N=st.unpack_from('<H',ico,4)[0]
group=ico[:6]
images=[]
for i in range(N):
 e=ico[6+i*16:22+i*16]
 size,off=st.unpack_from('<II',e,8)
 images.append(ico[off:off+size])
 group+=e[:12]+st.pack('<H',i+1)
images.append(group)
R=bytearray()
def alloc(n):
 i=len(R);R.extend(bytes((n+3)&~3));return i
def directory(items):
 loc=alloc(16+8*len(items))
 st.pack_into('<H',R,loc+14,len(items))
 for j,(k,v) in enumerate(items.items()):
  if type(v)==dict:ptr=directory(v)|0x80000000
  else:
   ptr=alloc(16);data=alloc(len(v));R[data:data+len(v)]=v
   st.pack_into('<II',R,ptr,data+base,len(v))
  st.pack_into('<II',R,loc+16+8*j,k,ptr)
 return loc
def build():
 R.clear()
 directory({3:{i+1:{1033:v} for i,v in enumerate(images[:-1])},14:{1:{1033:group}}})
base=0
build()
src=Path('make.py').read_text().replace("Path('boot.s').write_text(a)",'''a+='\\n.section .rsrc,"a"\\n.space %s\\n'
Path('boot.s').write_text(a)'''%len(R))
exec(src)
pos=b.index(b'.rsrc\0\0\0')
size,base,raw,start=st.unpack_from('<IIII',b,pos+8)
build()
assert size>=len(R)
b[start:start+len(R)]=R
Path('FastGPT-Aurora.exe').write_bytes(b)
