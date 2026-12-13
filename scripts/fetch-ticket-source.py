"""Fetch only public event material; no visitor projects or AI keys enter this job."""
import concurrent.futures,hashlib,html,io,json,os,re,sys,time,urllib.error,urllib.parse,urllib.request
from PIL import Image,ImageOps
from html.parser import HTMLParser
PID=int(os.environ['PROJECT_ID'])
if PID<1:raise SystemExit('Invalid event ID')
SITE=os.environ['SOURCE_SITE_URL'].rstrip('/')
if SITE!='https://ticket-studio-visitors-tomatovideo.lyricalcrystal16.chatgpt.site':raise SystemExit('Unexpected source destination')
KEY=os.environ['SOURCE_INGEST_KEY']
def allowed(url):
 u=urllib.parse.urlsplit(url)
 return u.scheme=='https' and not u.username and not u.password and u.port in (None,443) and any(u.hostname==h or u.hostname.endswith('.'+h) for h in ('bilibili.com','hdslb.com'))
class Redirects(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,req,fp,code,msg,headers,newurl):
  if not allowed(newurl):raise ValueError('Unsupported source redirect')
  return super().redirect_request(req,fp,code,msg,headers,newurl)
opener=urllib.request.build_opener(Redirects())
def get(url,limit=12_000_000):
 if not allowed(url):raise ValueError('Unsupported source URL')
 req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0','Referer':'https://show.bilibili.com/'})
 with opener.open(req,timeout=18) as response:
  data=response.read(limit+1);mime=response.headers.get('Content-Type','application/octet-stream').split(';')[0]
 if len(data)>limit:raise ValueError('Source asset too large')
 return data,mime
def post(path,data,mime='application/json',headers=None):
 req=urllib.request.Request(SITE+path,data=data,method='POST',headers={'Authorization':'Bearer '+KEY,'Content-Type':mime,'X-Ticket-Request':'platform','User-Agent':'TomatoVideo-Source-Reader/1.0',**(headers or {})})
 for attempt in range(3):
  try:
   with urllib.request.urlopen(req,timeout=40) as response:return json.load(response)
  except urllib.error.HTTPError as error:
   detail=error.read(240).decode(errors='replace')
   if error.code not in (429,500,502,503,504) or attempt==2:raise RuntimeError('Source callback '+str(error.code)+': '+detail) from None
   time.sleep(1+attempt)
class Pictures(HTMLParser):
 def __init__(self):super().__init__();self.urls=[]
 def handle_starttag(self,tag,attrs):
  if tag=='img':
   d=dict(attrs);url=d.get('src') or d.get('data-src')
   if url:self.urls.append(url)
def https(url):return 'https:'+url if url.startswith('//') else url
try:
 data=json.loads(get(f'https://show.bilibili.com/api/ticket/project/getV2?id={PID}&project_id={PID}',8_000_000)[0]).get('data')
 if not isinstance(data,dict) or not data.get('name'):raise ValueError('No public event data')
 try:
  comments=json.loads(get(f'https://show.bilibili.com/api/ticket/comment/alllist?pageNum=1&pageSize=20&subjectId={PID}&subPageSize=3&subjectType=2')[0]).get('data') or {}
  data['_comments']=[{'text':str(c.get('content',''))[:2000],'date':str(c.get('ctime',''))} for c in (comments.get('commonList',[])+comments.get('hotList',[]))[:20]]
 except Exception:data['_commentUnavailable']=True
 images=data.get('performance_image') or {}
 if isinstance(images,str):
  try:images=json.loads(images)
  except ValueError:images={}
 wanted=[(images.get('first') or {}).get('url') or data.get('cover') or ''];desc=data.get('performance_desc') or {};modules=desc.get('list',[]) if isinstance(desc,dict) else [{'details':desc}]
 for module in modules[:30]:
  raw=module.get('details');parts=[r.get('content','') for r in raw if isinstance(r,dict)] if isinstance(raw,list) else [str(raw or '')]
  for part in parts:
   parser=Pictures();parser.feed(part);wanted.extend(parser.urls)
 wanted=list(dict.fromkeys(https(html.unescape(url)) for url in wanted if url))[:31]
 def image(url):
  try:
   raw,mime=get(url,32_000_000)
   with Image.open(io.BytesIO(raw)) as picture:
    if picture.width*picture.height>65_000_000:raise ValueError('Image resolution too large')
    if len(raw)>10_000_000 or picture.width>2160 or picture.height>24000 or mime not in ('image/jpeg','image/png','image/webp'):
     picture=ImageOps.exif_transpose(picture);picture.thumbnail((1600,20000));output=io.BytesIO();picture.convert('RGB').save(output,'JPEG',quality=88,optimize=True);raw=output.getvalue();mime='image/jpeg'
   if len(raw)>12_000_000:raise ValueError('Compressed image too large')
   digest=hashlib.sha256(url.encode()).hexdigest();post('/api/source-image-ingest/'+digest,raw,mime,{'X-Source-URL':urllib.parse.quote(url,safe='')});return True
  except Exception as error:
   print(json.dumps({'imageSkipped':urllib.parse.urlsplit(url).path[-80:],'reason':type(error).__name__,'status':getattr(error,'code',None)}),flush=True);return False
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:downloaded=sum(pool.map(image,wanted))
 post('/api/source-ingest/'+str(PID),json.dumps({'status':'complete','data':data,'imageCount':len(wanted),'downloaded':downloaded},ensure_ascii=False).encode())
 print(json.dumps({'sourceId':PID,'name':data['name'],'images':len(wanted),'downloaded':downloaded},ensure_ascii=False))
except Exception as error:
 try:post('/api/source-ingest/'+str(PID),json.dumps({'status':'failed','message':'官方资料暂时未能读取，请稍后重试，或手动补充活动信息。'}).encode())
 except Exception:pass
 print('Public event source could not be read:',type(error).__name__,getattr(error,'code',''),getattr(error,'url','').split('?')[0])
 if isinstance(error,urllib.error.HTTPError):print('Source error detail:',error.read(200).decode(errors='replace'))
 raise SystemExit(1)
