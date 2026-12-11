import streamlit as st
import subprocess,tempfile,asyncio,io,zipfile,re,json,urllib.request,urllib.parse,math,wave,struct
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
import imageio_ffmpeg
import edge_tts
st.set_page_config(page_title='Gustavo AI Studio V4',page_icon='🎬')
st.title('🎬 Gustavo AI Studio V4')
st.caption('무료 모드 · 한국어 / Español · 60초 MP4')
st.info('OpenAI 키 불필요. 사진 자동 검색과 대본 틀 제공. AI 대본은 선택 사항입니다.')
plans=[('AI로 상품 설명 만들기','Crear descripciones con IA',['판매할 상품 하나를 선택하세요.','상품의 특징과 실제 가격을 정리하세요.','무료 AI에 고객과 상품 정보를 입력하세요.','짧고 명확한 상품 설명을 요청하세요.','사실과 다른 내용이 없는지 확인하세요.','완성한 예시로 고객에게 서비스를 제안하세요.'],['Elegí un producto para vender.','Anotá sus características y su precio real.','Ingresá los datos del producto y del cliente en una IA gratuita.','Pedí una descripción breve y clara.','Revisá que no haya información falsa.','Usá el ejemplo para ofrecer tu servicio a clientes.']),('AI로 자막 서비스 시작하기','Ofrecer subtítulos con IA',['짧은 영상 하나를 준비하세요.','무료 자막 도구로 음성을 글로 바꾸세요.','이름과 숫자를 직접 확인하세요.','읽기 쉬운 자막으로 문장을 나누세요.','완성한 영상으로 작업 예시를 만드세요.','고객에게 작업 범위와 가격을 제안하세요.'],['Prepará un video corto.','Usá una herramienta gratuita para transcribir el audio.','Revisá los nombres y los números.','Dividí el texto en subtítulos fáciles de leer.','Prepará una muestra con el video terminado.','Ofrecé el servicio con un precio y alcance claros.']),('AI로 SNS 콘텐츠 기획하기','Planificar contenido con IA',['작은 가게의 고객층을 파악하세요.','자주 묻는 질문을 모아 보세요.','무료 AI로 게시물 아이디어를 정리하세요.','실제 상품 사진과 정확한 정보를 추가하세요.','일주일치 게시 일정을 작성하세요.','작업 예시를 보여주고 피드백을 받으세요.'],['Identificá al público de un pequeño negocio.','Reuní las preguntas frecuentes de sus clientes.','Organizá ideas de publicaciones con una IA gratuita.','Agregá fotos reales e información correcta.','Armá un calendario de publicaciones para una semana.','Mostrá tu trabajo y pedí comentarios.'])]
topic=st.text_input('영상 주제','AI 부업')
search=st.text_input('사진 검색어 (영어 권장)','artificial intelligence computer')
langs=st.multiselect('언어',['한국어','Español'],default=['한국어'])
count=1
key=st.text_input('Gemini API 키 (선택, 무료 할당량은 계정에 따라 다름)',type='password')
model=st.text_input('Gemini 모델','gemini-2.5-flash') if key else ''
def request(url,body=None):
 req=urllib.request.Request(url,data=json.dumps(body).encode() if body else None,headers={'User-Agent':'GustavoAIStudio/4.0 (educational video creator)','Content-Type':'application/json',**({'x-goog-api-key':key} if body else {})})
 with urllib.request.urlopen(req,timeout=45) as r: return r.read()
if st.button('대본 자동 준비'):
 try:
  if key:
   prompt=f'Write a factual short video about {topic}. Return only JSON with keys ko and es, each an array of exactly six short sentences, Korean and Argentine Spanish respectively. No invented facts.'
   data=json.loads(request('https://generativelanguage.googleapis.com/v1beta/models/'+urllib.parse.quote(model,safe='')+':generateContent',{'contents':[{'parts':[{'text':prompt}]}],'generationConfig':{'responseMimeType':'application/json'}}))
   d=json.loads(data['candidates'][0]['content']['parts'][0]['text']); ks,es=d['ko'],d['es']
  else:
   ks=[f'{topic}, 어디서부터 시작할까요?','먼저 핵심 개념을 알아보세요.','신뢰할 수 있는 자료를 두 가지 이상 찾아보세요.','작은 실험으로 직접 확인해 보세요.','결과와 비용을 비교하고 기록하세요.','도움이 됐다면 저장하고 다음에 활용하세요.']
   es=[f'{topic}: ¿por dónde empezar?','Primero, conocé los conceptos básicos.','Buscá al menos dos fuentes confiables.','Hacé una prueba pequeña.','Compará los resultados y los costos.','Guardá este video para consultarlo después.']
  st.session_state['k']='\n'.join(ks); st.session_state['e']='\n'.join(es)
 except Exception as ex: st.error('대본 생성 실패: '+str(ex))
st.caption('키 없이 사용하면 일반 대본 틀이 생성됩니다. 실제 AI 대본은 Gemini 키가 필요합니다.')
a=st.text_area('한국어 대본 (6줄)',key='k'); b=st.text_area('Español (6 líneas)',key='e'); entries=[(a.splitlines(),b.splitlines())]
mode=st.radio('사진 등록',['자동 검색 (Wikimedia Commons)','파일 선택 (한 장씩)','사진 없이 테스트'])
photos=[]
if mode.startswith('자동'):
 if st.button('사진 검색'):
  found=[]
  try:
   q=urllib.parse.urlencode({'action':'query','generator':'search','gsrsearch':search+' filetype:bitmap','gsrnamespace':6,'gsrlimit':15,'prop':'imageinfo','iiprop':'url|extmetadata','iiurlwidth':1000,'format':'json'})
   data=json.loads(request('https://commons.wikimedia.org/w/api.php?'+q))
   for item in data.get('query',{}).get('pages',{}).values():
    info=item['imageinfo'][0]; meta=info.get('extmetadata',{}); license=meta.get('LicenseShortName',{}).get('value','')
    if license not in ('CC0','Public domain','CC BY 4.0','CC BY 3.0','CC BY-SA 4.0','CC BY-SA 3.0'): continue
    try:
     im=Image.open(io.BytesIO(request(info.get('thumburl',info['url'])))).convert('RGB'); im.thumbnail((1200,1200)); buf=io.BytesIO(); im.save(buf,format='JPEG'); found.append((buf.getvalue(),item['title'],license,info['descriptionurl'],re.sub('<[^>]+>','',meta.get('Artist',{}).get('value',''))))
    except Exception: continue
    if len(found)>=6: break
   st.session_state['found']=found
   if not found: st.warning('검색 결과 없음. 영어 검색어를 바꾸거나 사진을 직접 올리세요.')
  except Exception as ex: st.error('사진 검색 실패: '+str(ex))
 for i,(raw,title,lic,url,artist) in enumerate(st.session_state.get('found',[])):
  st.image(raw,width=150); st.caption(f'{title} | {artist} | {lic} | {url}')
  if st.checkbox('사용',True,key=f'use{i}'): photos.append(io.BytesIO(raw))
 st.caption('사진의 관련성, 저작자 표시, 라이선스 및 상표·초상권을 확인하세요. CC BY-SA는 추가 조건이 있습니다.')
elif mode.startswith('파일'):
 for i in range(st.number_input('사진 수',1,6,1)):
  f=st.file_uploader(f'사진 {i+1}',key=f'photo{i}')
  if f:
   try:
    im=ImageOps.exif_transpose(Image.open(f)).convert('RGB'); im.thumbnail((1600,1600)); buf=io.BytesIO(); im.save(buf,format='JPEG'); photos.append(buf); st.image(im,width=150)
   except Exception as ex: st.error(str(ex))
else:
 im=Image.new('RGB',(720,1280),(25,40,65)); buf=io.BytesIO(); im.save(buf,format='PNG'); photos.append(buf)
st.write(f'등록된 사진: {len(photos)}장')
st.text_area('제목 / 설명 / 해시태그 (수정 가능)',f'{topic} | 60초 가이드\n{topic} 핵심 내용을 짧게 알아보세요.\n#Shorts #정보 #'+re.sub(r'\W','',topic))
ff=imageio_ffmpeg.get_ffmpeg_exe()
def run(*args):
 subprocess.run([ff,'-hide_banner','-loglevel','error','-y',*map(str,args)],check=True,capture_output=True,timeout=180)
def filt(path):
 info=subprocess.run([ff,'-i',str(path)],capture_output=True,text=True).stderr
 m=re.search(r'Duration: (\d+):(\d+):(\d+(?:\.\d+)?)',info)
 duration=sum(float(v)*f for v,f in zip(m.groups(),[3600,60,1])) if m else 0
 speed=max(1,duration/9.5); fs=[]
 while speed>2: fs.append('atempo=2'); speed/=2
 if speed>1: fs.append(f'atempo={speed:.5f}')
 return ','.join(fs+['apad'])
def still(photo,caption,out):
 im=ImageOps.fit(Image.open(io.BytesIO(photo)).convert('RGB'),(720,1280)); d=ImageDraw.Draw(im)
 f=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',38)
 lines=[]; line=''
 for c in caption:
  if d.textlength(line+c,font=f)>620 and line: lines.append(line); line=c
  else: line+=c
 lines.append(line); s='\n'.join(lines); h=d.multiline_textbbox((0,0),s,font=f,spacing=8)[3]; y=max(40,1000-h//2)
 d.rectangle((20,y-15,700,min(1260,y+h+25)),fill='black'); d.multiline_text((360,y),s,font=f,anchor='ma',align='center',fill='white',spacing=8); im.save(out)
async def speak(t,v,p):
 await edge_tts.Communicate(t,v).save(str(p))
if st.button('무료 영상 제작',type='primary',disabled=not(photos and langs)):
 st.session_state['results']=[]
 try:
  if any(len(pair[idx])!=6 or any(not t.strip() or len(t)>180 for t in pair[idx]) for pair in entries for idx in ([0] if langs==['한국어'] else [1] if langs==['Español'] else [0,1])): raise ValueError('각 대본은 6줄, 한 줄 180자 이하로 입력하세요.')
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)
   for i,pair in enumerate(entries):
    for lang in langs:
     code='ko' if lang=='한국어' else 'es'; voice='ko-KR-SunHiNeural' if code=='ko' else 'es-AR-ElenaNeural'; clips=[]
     for j,t in enumerate(pair[0 if code=='ko' else 1]):
      st.write(f'{i+1} / {count} · {lang} · {j+1}/6')
      a=p/'audio.mp3'; img=p/'still.png'; clip=p/f'clip{j}.mp4'
      asyncio.run(speak(t,voice,a)); still(photos[j%len(photos)].getvalue(),t,img)
      run('-loop','1','-framerate','24','-i',img,'-i',a,'-vf',"scale=1440:2560,zoompan=z='min(1.035,1+0.00015*on)':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s=720x1280:fps=24",'-c:v','libx264','-preset','ultrafast','-pix_fmt','yuv420p','-c:a','aac','-ar','48000','-af',filt(a),'-t','10',clip); clips.append(clip)
     listing=p/'concat.txt'; listing.write_text('\n'.join("file '"+x.name+"'" for x in clips)); out=p/f'video_{i+1}_{code}.mp4'; run('-f','concat','-safe','0','-i',listing,'-c','copy','-movflags','+faststart',out); st.session_state['results'].append((out.name,out.read_bytes()))
 except Exception as e: st.error(f'제작 실패: {e}')
for name,data in st.session_state.get('results',[]):
 st.video(data); st.download_button('MP4 저장 '+name,data,file_name=name,mime='video/mp4',key=name)
st.caption('온라인 음성 서비스는 비공식 연결이며 차단 또는 제한될 수 있습니다. 상업적 사용 전 음성 서비스 및 사진의 이용 조건을 확인하세요. 자동 업로드 및 자동 일일 실행은 지원하지 않습니다.')
