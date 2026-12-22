import sys,json,gzip,hashlib,subprocess,urllib.request,time
PROJ='ttbfixing-69b09'
BASE='https://raw.githubusercontent.com/rrksharjah-eng/kampallur-poster/main/gold-purity/'
NAMES=['index.html','hark.css','hark-hero.css','hark.js']
tok=subprocess.check_output(['gcloud','auth','print-access-token']).decode().strip()
API='https://firebasehosting.googleapis.com/v1beta1/'
def call(method,path,body=None,raw=None,url=None,ct='application/json',ok=False):
    data=raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    req=urllib.request.Request(url or API+path,data=data,method=method,headers={'Authorization':'Bearer '+tok,'Content-Type':ct,'x-goog-user-project':PROJ})
    try:
        r=urllib.request.urlopen(req).read();return json.loads(r or b'{}')
    except urllib.error.HTTPError as e:
        msg=e.read().decode()[:400]
        if ok: return {'_err':e.code,'_msg':msg}
        print('HTTP',e.code,msg);sys.exit(1)
SITE=None
for c in ['goldpurity','gold-purity','rrk-goldpurity','goldpurity-rrk','gold-purity-calculator']:
    g=call('GET',f'projects/{PROJ}/sites/{c}',ok=True)
    if '_err' not in g: SITE=c;break
    r=call('POST',f'projects/{PROJ}/sites?siteId={c}',{},ok=True)
    if '_err' not in r: SITE=c;break
    print('skip',c,r['_err'])
assert SITE,'no site name free'
print('site',SITE)
FILES={}
for n in NAMES:
    FILES['/'+n]=urllib.request.urlopen(BASE+n+'?t='+str(time.time())).read()
v=call('POST',f'sites/{SITE}/versions',{'config':{}})
ver=v['name']
GZ={};HM={}
for n,b in FILES.items():
    gz=gzip.compress(b,mtime=0);h=hashlib.sha256(gz).hexdigest();GZ[h]=gz;HM[n]=h
p=call('POST',f'{ver}:populateFiles',{'files':HM})
for h in p.get('uploadRequiredHashes',[]):
    call('POST',None,raw=GZ[h],url=p['uploadUrl']+'/'+h,ct='application/octet-stream')
call('PATCH',f'{ver}?update_mask=status',{'status':'FINALIZED'})
call('POST',f'sites/{SITE}/releases?versionName={ver}',{})
print('\n*** LIVE: https://'+SITE+'.web.app ***')
