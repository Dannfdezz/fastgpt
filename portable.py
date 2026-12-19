from pathlib import Path
import os,sys,zipfile,hashlib,subprocess,shutil,time,socket,urllib.request,runpy,traceback
base=Path(__file__).resolve().parent
os.chdir(base)
def unpack(src,dst,digest):
    src=Path(src); dst=Path(dst)
    stamp=dst/'.ready'
    if stamp.exists() and stamp.read_text()==digest:return
    print('Verificando',src.name,flush=True)
    with src.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=digest:
            if src.name=='motor.zip':src.unlink()
            raise ValueError('Descarga incompleta o incorrecta. Abre FastGPT de nuevo.')
    with zipfile.ZipFile(src) as z:
        for i in z.infolist():
            if not (dst/i.filename).resolve().is_relative_to(dst.resolve()):raise ValueError('Ruta incorrecta')
            z.extract(i,dst)
    stamp.write_text(digest)
def prepare(dest,update,ready,stop):
    update('Verificando componentes')
    unpack('whisper.zip','voice','ecca07b277d943e9b9f4712856a144b857271a6b333104e511e1988e80db582b')
    partial=dest/'motor.part'
    archive=dest/'motor.zip'
    motor=dest/'motor'
    (dest/'models').mkdir(exist_ok=True)
    unpack('cli.zip','cli','fbf16c540c4c167fd0b55da15e52cd62ee47a36bdb54e3092583699eff301ef7')
    unpack('git.zip','git','e9a9cad9be796c049d2bf709aadb728d85615011675b8e0c67548bda66f30d28')
    digest='facd06d85ff7375a14e8f32a0b32295357a8325500090b7768ab3d3b05dbda7d'
    if not (motor/'.ready').exists() or (motor/'.ready').read_text()!=digest:
        print('Primera apertura. Descargando el motor local (1,8 GB) en',base)
        if not archive.exists():
            if shutil.disk_usage(dest).free<15*1024**3:raise OSError('Deja al menos 15 GB libres para el motor y el modelo.')
            url='https://github.com/ollama/ollama/releases/download/v0.40.24/ollama-windows-amd64.zip'
            update('Conectando con el servidor')
            offset=partial.stat().st_size if partial.exists() else 0
            if offset!=1784363396:
                req=urllib.request.Request(url,headers={'Range':f'bytes={offset}-'} if 0<offset<1784363396 else {})
                with urllib.request.urlopen(req,timeout=120) as r:
                    if r.status!=206:offset=0
                    if offset and not r.headers.get('Content-Range','').startswith(f'bytes {offset}-'):raise ValueError('Respuesta de descarga incorrecta')
                    t=time.monotonic()
                    with partial.open('ab' if offset else 'wb') as f:
                        while data:=r.read(512*1024):
                            if stop.is_set():return
                            f.write(data)
                            speed=(f.tell()-offset)/max(.1,time.monotonic()-t)/1e6
                            update('Descargando motor local',f.tell()/1784363396,f'{speed:.1f} MB/s')
            partial.replace(archive)
        update('Verificando el motor')
        unpack(archive,motor,digest)
        archive.unlink()
    exe=next(motor.rglob('ollama.exe'))
    for d in ['home','github','models','tmp','cache']:Path(d).mkdir(exist_ok=True)
    real_profile=os.environ.get('USERPROFILE',str(Path.home()))
    os.environ.update(PATH=os.pathsep.join(map(str,[base/'git/cmd',base/'cli/bin',exe.parent,os.environ['PATH']])),GH_CONFIG_DIR=str(base/'github'),GH_NO_UPDATE_NOTIFIER='1',GH_NO_EXTENSION_UPDATE_NOTIFIER='1',HOME=str(base/'home'),USERPROFILE=str(base/'home'),OLLAMA_MODELS=str(dest/'models'),OLLAMA_NO_CLOUD='1',OLLAMA_HOST='127.0.0.1:21437',TEMP=str(base/'tmp'),TMP=str(base/'tmp'),GIT_CONFIG_GLOBAL=str(base/'home/.gitconfig'),GH_HOST='github.com')
    update('Iniciando el motor local')
    # Reutiliza el motor si sobrevivió al cierre anterior de la ventana.
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open('http://127.0.0.1:21437/api/version',timeout=2) as r:
            engine_ready=(r.status==200)
    except Exception:
        engine_ready=False
    proc=None
    log=None
    try:
        if not engine_ready:
            with socket.socket() as sock:sock.bind(('127.0.0.1',21437))
            log=open('motor.log','w')
            proc=subprocess.Popen([exe,'serve'],stdout=log,stderr=log)
        else:log=open(os.devnull,'w')
    except OSError:raise RuntimeError('El motor local anterior sigue cerrándose. Espera unos segundos y vuelve a abrir FastGPT.')
    with log:
        try:
            if proc is not None:
                for i in range(90):
                    if proc.poll()!=None:raise RuntimeError('No se pudo iniciar el motor. Consulta motor.log')
                    try:
                        with socket.create_connection(('127.0.0.1',21437),timeout=1):break
                    except OSError:time.sleep(1)
                else:raise TimeoutError('El motor no responde')
            model='qwen3.5:9b'
            if subprocess.run([exe,'show',model],capture_output=True).returncode:
                update('Preparando Qwen 3.5 · 9B')
                req=urllib.request.Request('http://127.0.0.1:21437/api/pull',json.dumps(dict(model=model,stream=True)).encode(),{'Content-Type':'application/json'})
                parts={};t=time.monotonic();first=None
                with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req,timeout=600) as r:
                    for line in r:
                        if stop.is_set():return
                        item=json.loads(line)
                        if 'error' in item:raise RuntimeError(item['error'])
                        if item.get('total'):
                            parts[item.get('digest')]=(item.get('completed',0),item['total'])
                            done,total=map(sum,zip(*parts.values()))
                            if first is None:first=done
                            update('Descargando Qwen 3.5 · 9B',done/total,f'{max(0,done-first)/max(.2,time.monotonic()-t)/1e6:.1f} MB/s')
                        else:update('Comprobando el modelo')
                    if item.get('status')!='success':raise RuntimeError('Descarga del modelo incompleta')
            update('Abriendo FastGPT',1,'Listo')
            import fastgpt as app
            threading.Thread(target=app.warm,daemon=True).start()
            server=app.ThreadingHTTPServer(('127.0.0.1',0),app.Handler)
            app.host='127.0.0.1:'+str(server.server_port)
            threading.Thread(target=server.serve_forever,daemon=True).start()
            browser=subprocess.Popen([str(base/'Aurora.exe'),'http://'+app.host+'/'],env=dict(os.environ,USERPROFILE=real_profile,HOME=real_profile))
            time.sleep(.8)
            if browser.poll() is not None:raise RuntimeError('No se pudo abrir la ventana. Consulta ventana.log')
            ready()
            while not stop.wait(.5):
                if app.closing.is_set() or browser.poll()!=None:break
            if browser.poll() is None:browser.terminate()
            server.shutdown()
        finally:
            if proc is not None:
                proc.terminate()
                proc.wait(timeout=10)
            if 'server' in locals():stop.set()
if __name__=='__main__':
    import json,threading,ctypes
    sys.stderr=sys.stdout=open('inicio.log','w',encoding='utf8',buffering=1)
    original=subprocess.Popen
    class Silent(original):
        def __init__(self,*args,**kwargs):
            if not kwargs.get('creationflags'):kwargs['creationflags']=subprocess.CREATE_NO_WINDOW
            super().__init__(*args,**kwargs)
    subprocess.Popen=Silent
    try:
        import splash
        splash.launch(prepare)
    except Exception:
        traceback.print_exc()
        ctypes.windll.user32.MessageBoxW(None,'Consulta FastGPT-data/inicio.log','FastGPT',16)
