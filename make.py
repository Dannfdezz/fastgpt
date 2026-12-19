from pathlib import Path
import subprocess as sp,struct
names='GetModuleFileNameW CreateDirectoryW SetCurrentDirectoryW CreateFileW WriteFile CloseHandle GetSystemDirectoryW CreateProcessW WaitForSingleObject ExitProcess GetStdHandle'.split()
s='typedef unsigned short W; typedef unsigned D; typedef void* H; typedef long long L;\n'
for i,n in enumerate(names):s+=f'extern L (*{n})();\n'
s+=r'''
static W original[32768],path[32768],systempath[1024],cmd[]=L"pythonw.exe -I portable.py";
static unsigned char startup[112];static H proc[4];
static void append(W *p,W *q){while(*p)p++;while((*p++=*q++));}
static void fail(){
 D w;char *msg="FastGPT: no se pudo abrir la carpeta de la aplicacion.\r\n";
 WriteFile(GetStdHandle(-11),msg,54,&w,0LL);ExitProcess(1);
}
static void save(W *name,const char *data,D size){
 D written=0; L f=CreateFileW(name,0x40000000u,0,0LL,2,128,0LL);
 if(f==-1 || !WriteFile(f,data,size,&written,0LL)||written!=size)fail();
 CloseHandle(f);
}
void entry(void){
 D len=GetModuleFileNameW(0LL,path,32768);
 if(!len||len>32000)fail();
 append(original,path); D count=len*2;
 while(len && path[len-1]!=92)len--;
 if(!len)fail();
 path[len]=0;
 append(path,L"FastGPT-data");CreateDirectoryW(path,0LL);
 if(!SetCurrentDirectoryW(path))fail(); save(L"launcher.txt",(char*)original,count);
'''
asm='\n.section .data,"aw"\n'
for i,f in enumerate([Path(x) for x in ['portable.py','apply_update.py','whisper.zip','docs.zip','splash.py','panel.raw','FastGPT.ico','fastgpt.py','ui.html','cli.zip','git.zip']]+sorted(Path('pythonemb').iterdir())+[x for x in Path('net').iterdir() if 'Wpf' not in x.name]):
 asm+=f'.globl blob{i}\nblob{i}: .incbin "{f}"\n'
 s+=f'extern char blob{i}[]; save(L"{f.name}",blob{i},{f.stat().st_size});\n'
s+=r'''
 append(path,L"\\pythonw.exe");startup[0]=104;
 if(!CreateProcessW(path,cmd,0LL,0LL,0,0,0LL,0LL,startup,proc))fail();
 WaitForSingleObject(proc[0],0xffffffffu);ExitProcess(0);
}
'''
Path('boot.c').write_text(s)
sp.run('gcc -Os -fno-ident -mabi=ms -fshort-wchar -ffreestanding -fno-stack-protector -fno-asynchronous-unwind-tables -fno-pie -mcmodel=small -S boot.c'.split(),check=True)
a=Path('boot.s').read_text()+asm
a+='\n.section .idata,"aw"\n.space 40\nlookup:\n.space '+str(8*(len(names)+1))+'\n'
for n in names:a+=n+': .quad 0\n'
a+='.quad 0\n.asciz "KERNEL32.dll"\n'
for n in names:a+='.balign 2\n.short 0\n.asciz "'+n+'"\n'
Path('boot.s').write_text(a)
for c in ['as boot.s -o boot.o','objcopy  -R .comment -R .note.GNU-stack boot.o win.o','ld -mi386pep --subsystem windows --image-base 0x400000 --disable-reloc-section --disable-dynamicbase -e entry -s -o FastGPT.exe win.o']:
 sp.run(c.split(),check=True)
b=bytearray(Path('FastGPT.exe').read_bytes())
off=b.index(b'.idata\0\0');size,rva,raw,x=struct.unpack_from('<IIII',b,off+8)
k=b.index(b'KERNEL32.dll\0',x)
iat=k-8*(len(names)+1);lookup=iat-8*(len(names)+1)
assert lookup>=x+40,(lookup,x)
def addr(i):return i-x+rva
struct.pack_into('<IIIII',b,x,addr(lookup),0,0,addr(k),addr(iat))
for i,n in enumerate(names):
 for pos in [lookup,iat]:struct.pack_into('<Q',b,pos+i*8,addr(b.index(n.encode()+b'\0',k)-2))
Path('FastGPT.exe').write_bytes(b)
