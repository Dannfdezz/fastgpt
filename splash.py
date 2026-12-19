import ctypes as c,struct,time,os,threading,traceback,shutil
from ctypes import wintypes as w
from pathlib import Path
U=c.windll.user32; G=c.windll.gdi32; K=c.windll.kernel32; S=c.windll.shell32
P=c.c_void_p; L=c.c_ssize_t; I=c.c_int; W=c.c_wchar_p
def fn(lib,name,rest,*args):
 f=getattr(lib,name);f.restype=rest;f.argtypes=args;return f
fn(U,'SetProcessDPIAware',I)()
scale=fn(U,'GetDpiForSystem',I)()/96
def px(x):return round(scale*x)
h=fn(U,'CreateWindowExW',P,I,W,W,c.c_uint,I,I,I,I,P,P,P,P)(0x40000,'STATIC','FastGPT · Aurora',0x80000100,(U.GetSystemMetrics(0)-px(360))//2,(U.GetSystemMetrics(1)-px(430))//2,px(360),px(430),None,None,None,None)
if not h:raise c.WinError()
region=fn(G,'CreateRoundRectRgn',P,*([I]*6))(0,0,px(360)+1,px(430)+1,px(60),px(60))
fn(U,'SetWindowRgn',I,P,P,I)(h,region,1)
icon=fn(U,'LoadImageW',P,P,W,I,I,I,I)(None,'FastGPT.ico',1,32,32,16)
send=fn(U,'SendMessageW',L,P,I,L,L)
if icon:send(h,128,1,icon)
bg=Path('panel.raw').read_bytes()
info=struct.pack('<IiiHHIIiiII',40,720,-860,1,32,0,len(bg),0,0,0,0)
select=fn(G,'SelectObject',P,P,P)
delete=fn(G,'DeleteObject',I,P)
color=lambda s:int.from_bytes(bytes.fromhex(s),'little')
brush=fn(G,'CreateSolidBrush',P,I)
rect=fn(G,'RoundRect',I,P,*([I]*6))
nullpen=fn(G,'GetStockObject',P,I)(8)
font=fn(G,'CreateFontW',P,*([I]*13),W)
text=fn(U,'DrawTextW',I,P,W,I,P,I)
fg=fn(G,'SetTextColor',I,P,I)
getdc=fn(U,'GetDC',P,P)
release=fn(U,'ReleaseDC',I,P,P)
dcnew=fn(G,'CreateCompatibleDC',P,P)
bmpnew=fn(G,'CreateCompatibleBitmap',P,P,I,I)
copy=fn(G,'BitBlt',I,P,I,I,I,I,P,I,I,I)
stretch=fn(G,'StretchDIBits',I,P,*([I]*8),P,P,I,I)
dcdel=fn(G,'DeleteDC',I,P)
def box(x,y,a,b,col,r=12):
 br=brush(color(col)); prev=select(dc,br)
 rect(dc,*map(px,(x,y,a,b,r,r)));select(dc,prev);delete(br)
def label(t,y,sz=13,col='f9f4ff',x=16,a=344,bold=False):
 f=font(-px(sz),0,0,0,600 if bold else 400,0,0,0,1,0,0,5,0,'Segoe UI')
 prev=select(dc,f);fg(dc,color(col));rc=w.RECT(px(x),px(y),px(a),px(y+26))
 text(dc,t,-1,c.byref(rc),1|4|32|2048|16384);select(dc,prev);delete(f)
root=Path.cwd()
cfg=root/'ubicacion.txt'
dest=Path(cfg.read_text(encoding='utf8')) if cfg.exists() else root
phase='choose'; state=('Preparando FastGPT',None,'');last=time.time()
stop=threading.Event()
def update(t,p=None,detail=''):
 global state
 state=(t,p,detail)
def draw():
 global dc
 out=getdc(h);dc=dcnew(out);bmp=bmpnew(out,px(360),px(430));old=select(dc,bmp)
 select(dc,nullpen);fn(G,'SetStretchBltMode',I,P,I)(dc,4)
 stretch(dc,0,0,px(360),px(430),0,0,720,860,bg,info,0,0xcc0020)
 fn(G,'SetBkMode',I,P,I)(dc,1)
 label('×',10,18,'d9d3ec',316,350)
 if phase in ('choose','error'):
  label('Carpeta del motor y los modelos' if phase=='choose' else 'No se pudo iniciar FastGPT',244,14,bold=True)
  label(str(dest) if phase=='choose' else state[0],272,12,'e2d4eb')
  label('Se recomiendan 15 GB libres' if phase=='choose' else 'Consulta inicio.log en FastGPT-data',294,11,'cdbfdc')
  box(23,334,174,373,'49425e',18);box(182,334,337,373,'e0d5ff',18)
  label('Elegir carpeta',340,13,'ffffff',23,174,True);label('Continuar' if phase=='choose' else 'Reintentar',340,13,'271e3e',182,337,True)
 else:
  title,p,detail=state;label(title,257,14,bold=True)
  box(32,301,328,307,'5f546f',6)
  if p is None:
   a=32+int((time.time()*95)%236);box(a,301,a+60,307,'d8bbff',6)
  elif p>0:box(32,301,32+296*min(p,1),307,'d8bbff',6)
  label((f'{p*100:.1f} %   ·   ' if p!=None else '')+detail,318,12,'ded6ec')
 copy(out,0,0,px(360),px(430),dc,0,0,0xcc0020)
 select(dc,old);delete(bmp);dcdel(dc);release(h,out)
def choose():
 global dest
 class BI(c.Structure):
  _fields_=[('owner',P),('root',P),('name',P),('title',W),('flags',I),('callback',P),('param',L),('img',I)]
 buf=c.create_unicode_buffer(260)
 bi=BI(h,None,c.cast(buf,P),'Elige dónde guardar el motor y los modelos de FastGPT',0x51,None,0,0)
 pid=fn(S,'SHBrowseForFolderW',P,P)(c.byref(bi))
 if pid:
  if fn(S,'SHGetPathFromIDListW',I,P,P)(pid,buf):
   path=Path(buf.value)
   dest=path if path.name.lower()=='fastgpt-data' or (path/'motor/.ready').exists() else path/'FastGPT-data'
  fn(c.windll.ole32,'CoTaskMemFree',None,P)(pid)
def start(prepare):
 global phase
 phase='loading'
 def task():
  global phase
  try:
   dest.mkdir(parents=True,exist_ok=True)
   prepare(dest,update,ready,stop)
  except Exception as e:
   traceback.print_exc()
   update(str(e) or 'Comprueba la conexión');phase='error'
 def ready():
  global phase
  cfg.write_text(str(dest),encoding='utf8');phase='done'
 threading.Thread(target=task,daemon=True).start()
def launch(prepare):
 global phase
 c.windll.ole32.OleInitialize(None)
 show=fn(U,'ShowWindow',I,P,I)
 show(h,5)
 msg=w.MSG.from_buffer(c.create_string_buffer(96))
 peek=fn(U,'PeekMessageW',I,P,P,I,I,I)
 if not (U.GetAsyncKeyState(16) & 0x8000) and phase=="choose" and cfg.exists() and dest.is_dir() and (dest/'motor/.ready').exists():start(prepare)
 while phase!='done':
  while peek(c.byref(msg),None,0,0,1):
   if msg.message in (16,18):stop.set();return
   if msg.message==513 and msg.hWnd==h:
    x=(msg.lParam&65535)/scale;y=(msg.lParam>>16&65535)/scale
    if x>312 and y<48:stop.set();return
    if phase in ('choose','error') and 334<=y<=373:
     if 23<=x<=174:choose()
     elif 182<=x<=337:start(prepare)
    else:
     U.ReleaseCapture();send(h,161,2,0)
   else:
    U.TranslateMessage(c.byref(msg));U.DispatchMessageW(c.byref(msg))
  draw();time.sleep(.065)
 show(h,0)
 while not stop.wait(.5):
  if phase=='error':return launch(prepare)
