import streamlit as st
import json, base64, subprocess, tempfile, zipfile, io, shutil
from pathlib import Path
from openai import OpenAI
from PIL import Image, ImageDraw, ImageFont
import imageio_ffmpeg
st.set_page_config(page_title='Gustavo AI Studio',page_icon='🎬',layout='centered')
st.title('🎬 Gustavo AI Studio')
st.caption('AI 쇼츠 제작기 · 한국어 / Español')
with st.expander('API 연결 및 설정', expanded=True):
 key=st.text_input('OpenAI API key',type='password',help='API 사용료는 별도입니다. 신뢰할 수 있는 개인 서버에서만 입력하세요.')
 fontfile=st.file_uploader('사용자 글꼴 (선택)',type=['ttf','otf','ttc'])
font_default=Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
st.caption('실사 이미지 · 세로형 MP4 · 약 60초')
topic=st.text_input('주제','AI 부업')
count=st.number_input('주제 개수',1,3,3)
langs=st.multiselect('언어',['한국어','Español'],default=['한국어','Español'])
quality=st.selectbox('이미지 품질',['low','medium','high'])
if not fontfile and not font_default.exists(): st.warning('서버에 한글 글꼴이 없습니다. 설정에서 글꼴을 선택하세요.')
st.warning('실제 API 요금이 발생합니다. 주제 3개 × 이미지 6장 = 18장, 두 언어 음성 36개 요청. 자동 업로드는 지원하지 않습니다.')
ff=imageio_ffmpeg.get_ffmpeg_exe()
def run(*args):
 subprocess.run([ff,'-hide_banner','-loglevel','error','-y',*map(str,args)],check=True,capture_output=True)
def audio_filter(path):
 import re
 info=subprocess.run([ff,'-hide_banner','-i',str(path)],capture_output=True,text=True).stderr
 m=re.search(r'Duration: (\d+):(\d+):(\d+(?:\.\d+)?)',info)
 duration=sum(float(v)*f for v,f in zip(m.groups(),[3600,60,1])) if m else 0
 speed=max(1,duration/9.7)
 filters=[]
 while speed>2: filters.append('atempo=2'); speed/=2
 if speed>1: filters.append(f'atempo={speed:.5f}')
 return ','.join(filters+['apad'])
def wrap(text,font,width,draw):
 lines=[]; line=''
 for c in text:
  if draw.textlength(line+c,font=font)>width and line:
   lines.append(line.strip()); line=c
  else: line+=c
 if line: lines.append(line.strip())
 return '\n'.join(lines)
def render(img,caption,fontpath,out):
 im=Image.open(img).convert('RGB'); w,h=im.size; target=9/16
 if w/h>target:
  nw=int(h*target); im=im.crop(((w-nw)//2,0,(w+nw)//2,h))
 else:
  nh=int(w/target); im=im.crop((0,(h-nh)//2,w,(h+nh)//2))
 im=im.resize((1080,1920)); d=ImageDraw.Draw(im); f=ImageFont.truetype(str(fontpath),58)
 s=wrap(caption,f,900,d); b=d.multiline_textbbox((0,0),s,font=f,spacing=12,stroke_width=2); height=b[3]-b[1]; y=1450-height//2
 d.rounded_rectangle((55,y-35,1025,y+height+45),radius=25,fill='black'); d.multiline_text((540,y),s,font=f,fill='white',anchor='ma',align='center',spacing=12,stroke_width=2,stroke_fill='black'); im.save(out)
if st.button('영상 제작 시작',type='primary',disabled=not(key and (fontfile or font_default.exists()) and langs and topic.strip())):
 st.session_state['results']=[]
 try:
  client=OpenAI(api_key=key)
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp); font=font_default
   if fontfile:
    font=p/Path(fontfile.name).name; font.write_bytes(fontfile.getvalue())
   for i in range(int(count)):
    st.info(f'주제 {i+1}/{count} 제작 중')
    prompt=f'''Create a distinct factual short video idea about {topic}, variation {i+1}. Return JSON object with title_ko,title_es,description_ko,description_es,scenes (exactly 6 objects with image_prompt,ko,es,caption_ko,caption_es). Each scene narration should last around 9 seconds, Korean about 35-45 characters, Spanish about 18-22 words. Captions shorter than narration, max 45 characters. Spanish natural Latin American. Image prompts photorealistic vertical editorial photography, no text. No invented earnings or guarantees. Previous titles: {st.session_state.get('titles',[])}'''
    r=client.chat.completions.create(model='gpt-4o-mini',messages=[{'role':'user','content':prompt}],response_format={'type':'json_object'})
    plan=json.loads(r.choices[0].message.content); scenes=plan['scenes']; assert len(scenes)==6,'Expected six scenes'
    st.session_state.setdefault('titles',[]).append(plan['title_ko'])
    for j,s in enumerate(scenes):
     st.write(f'이미지 {j+1}/6')
     res=client.images.generate(model='gpt-image-1',prompt=s['image_prompt'],size='1024x1536',quality=quality,n=1)
     (p/f'image{j}.png').write_bytes(base64.b64decode(res.data[0].b64_json))
    for lang in langs:
     code='ko' if lang=='한국어' else 'es'; clips=[]
     for j,s in enumerate(scenes):
      audio=p/f'{code}{j}.mp3'; still=p/f'{code}{j}.png'; clip=p/f'{code}{j}.mp4'
      with client.audio.speech.with_streaming_response.create(model='gpt-4o-mini-tts',voice='alloy',input=s[code],instructions='Speak naturally in Korean.' if code=='ko' else 'Speak in natural Argentine Spanish.') as response: response.stream_to_file(audio)
      render(p/f'image{j}.png',s['caption_'+code],font,still)
      run('-loop','1','-framerate','25','-i',still,'-i',audio,'-c:v','libx264','-preset','ultrafast','-pix_fmt','yuv420p','-c:a','aac','-ar','48000','-af',audio_filter(audio),'-t','10',clip)
      clips.append(clip)
     listing=p/'concat.txt'; listing.write_text('\n'.join("file '"+x.name+"'" for x in clips))
     out=p/f'video_{i+1}_{code}.mp4'; run('-f','concat','-safe','0','-i',listing,'-c','copy','-movflags','+faststart',out)
     st.session_state['results'].append((out.name,out.read_bytes(),plan['title_'+code],plan['description_'+code]))
 except Exception as e: st.error(f'제작 중 오류: {e}')
for name,data,title,desc in st.session_state.get('results',[]):
 st.subheader(title); st.video(data); st.write(desc); st.download_button('MP4 저장',data,file_name=name,mime='video/mp4',key=name)
if st.session_state.get('results'):
 buf=io.BytesIO()
 with zipfile.ZipFile(buf,'w') as z:
  for name,data,title,desc in st.session_state['results']:
   z.writestr(name,data); z.writestr(name+'.txt',title+'\n'+desc+'\nAI-generated voice and visuals.')
 st.download_button('전체 ZIP 저장',buf.getvalue(),file_name='shorts.zip')
