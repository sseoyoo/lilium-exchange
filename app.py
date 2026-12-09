import streamlit as st
import json, base64, html
st.set_page_config(page_title='Echo. — 語隙',layout='wide')
st.markdown('''<style>.stApp{background:#F8F7F2;color:#292927} h1,h2,h3{font-family:Georgia,serif;color:#292927} [data-testid="stHeader"]{background:#F8F7F2} .block-container{max-width:960px} </style>''',unsafe_allow_html=True)
st.markdown('[lilium. — 返回語隙](https://sseoyoo.github.io/-/)　　CHAPTER / 07')
st.title('Echo.')
st.markdown('聲音・迴響　｜　聽力教材與互動練習生成器')
st.caption('Meaning begins with listening. — 教師備課工作室')
a,b,c=st.tabs(['01 / Design 命題','02 / Sound 語音','03 / Compose 整合'])
with a:
    source=st.text_input('教材與課次')
    level=st.selectbox('程度',['TBCL '+str(i) for i in range(1,8)]+['TOCFL 準備級','TOCFL 入門級','TOCFL 基礎級','TOCFL 進階級','TOCFL 高階級','TOCFL 流利級'])
    passage=st.text_area('參考課文或對話',height=150)
    vocab=st.text_area('已學生詞（含本課及先前已學）')
    grammar=st.text_area('已學語法')
    target=st.text_input('本課目標詞彙／語法')
    n=st.number_input('題數',1,15,3)
    k=st.radio('選項數',[3,4],index=1,horizontal=True)
    strategies=st.multiselect('對話改寫策略',['立場反轉','情境微調','邏輯重組','語用延伸'],default=['立場反轉','情境微調'])
    writing=st.checkbox('加入延伸寫作任務')
    extra=st.text_area('教師補充需求（選填）')
    if st.button('生成命題提示詞'):
        if not passage.strip() or not vocab.strip() or not grammar.strip() or not strategies: st.error('請提供參考文本、已學詞彙與語法，並選擇改寫策略。若無特定語法請填「無」。')
        else:
            schema={'title':'教材標題','questions':[{'transcript':'A：……\nB：……','tts_text':'……\n……','stem':'請選出最適合的回答。','options':['選項'+str(i+1) for i in range(k)],'answer':0,'explanation':'正解依據','strategy':'改寫策略','writing_task':'','writing_sample':''}]}
            st.session_state.prompt=f'''你是臺灣華語教師與聽力命題專家。依下列教師資料設計 {n} 題聽力單選題，每題 {k} 個完整句子選項。\n教材：{source}\n程度：{level}\n參考文本：{passage}\n已學詞彙：{vocab}\n已學語法：{grammar}\n目標：{target}\n改寫策略：{'、'.join(strategies)}\n補充：{extra}\n規則：保留核心語言但改寫情境，不直接複製課文答案。每題為一輪自然臺灣華語對話，A說一句、B說一句；依所選策略變化，題目須依聽到的資訊才能回答。題幹、對話、選項及學生指令均不得超出已學範圍與指定程度；無法確定時採用已提供語料，不宣稱已查核官方詞表。唯一正解，干擾項合理且不含歧義，答案位置分散，不以長度暗示答案。tts_text 必須與 transcript 逐句一致，但移除角色標記，不含拼音、翻譯、說明。教師可分別製作兩個聲線後合成。解析指出音檔中的依據。{'每題加入程度適切的延伸寫作任務與教師參考答案：初級情境續寫、中級語體轉換、高級立場翻轉或因果說明，明確限制字數與目標語言。' if writing else 'writing_task 與 writing_sample 均留空。'}\n輸出前自行檢查語言範圍、答案唯一性與音文一致性。僅輸出合法 JSON，不要 Markdown 或其他文字。answer 為從 0 開始的選項索引。questions 必須有 {n} 筆。格式：\n{json.dumps(schema,ensure_ascii=False,indent=2)}'''
    if 'prompt' in st.session_state:
        st.code(st.session_state.prompt,language=None)
        st.download_button('下載提示詞',st.session_state.prompt,'echo-prompt.txt')
with b:
    st.markdown('將各題的朗讀文本貼入語音網站，下載音檔。若需要不同聲線，可分別生成兩句後自行合成；請勿讓角色標記被念出。')
    for name,url in [('馬克語音生成','https://ttsmaker.com/zh-hk'),('雅婷文字轉語音','https://tts.yating.tw/'),('超擬真','https://www.voai.ai/')]: st.link_button(name,url)
    st.caption('建議使用自然臺灣華語，依程度調整語速，確認聲調、變調、停頓與音文一致。外部網站額度與功能依各平台為準。')
def parse(raw):
    raw=raw.strip()
    if raw.startswith('```'): raw='\n'.join(raw.splitlines()[1:-1])
    d=json.loads(raw)
    if not isinstance(d,dict) or not isinstance(d.get('title'),str) or not isinstance(d.get('questions'),list) or not 1<=len(d['questions'])<=15: raise ValueError('需要 title 與 1–15 筆 questions。')
    for i,q in enumerate(d['questions'],1):
        if not isinstance(q,dict): raise ValueError(f'第 {i} 題格式錯誤')
        for key in ['transcript','tts_text','stem','explanation']:
            if not isinstance(q.get(key),str) or not q[key].strip(): raise ValueError(f'第 {i} 題缺少 {key}')
        opts=q.get('options'); ans=q.get('answer')
        if not isinstance(opts,list) or len(opts) not in (3,4) or not all(isinstance(x,str) and x.strip() for x in opts) or len(set(opts))!=len(opts) or type(ans)!=int or not 0<=ans<len(opts): raise ValueError(f'第 {i} 題選項或答案索引錯誤')
        for key in ['writing_task','writing_sample']:
            if not isinstance(q.get(key,''),str): raise ValueError(f'第 {i} 題 {key} 格式錯誤')
    return d

def export(d, audios, limit, reveal, explain):
    payload=json.dumps({'data':d,'audio':audios,'limit':limit,'reveal':reveal,'explain':explain},ensure_ascii=False).replace('<','\\u003c')
    return '''<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Echo. 聽力練習</title><style>body{background:#f8f7f2;color:#292927;font:17px/1.7 system-ui;max-width:780px;margin:auto;padding:24px}h1{font-family:Georgia,serif;font-weight:normal}section{border-top:1px solid #d4d2cb;padding:20px 0}label{display:block;padding:6px}button{background:#292927;color:white;padding:10px 18px;border:0;cursor:pointer}button:disabled{opacity:.45}textarea{width:95%;min-height:90px}pre{white-space:pre-wrap;font:inherit}audio{max-width:100%}</style><header>lilium. / ECHO.</header><h1 id="title"></h1><p>請聆聽音檔並選出答案，全部完成後交卷。</p><main id="main"></main><button id="submit">交卷</button><p id="score" role="status"></p><script>const cfg='''+payload+''';const el=(tag,text,parent)=>{let e=document.createElement(tag);if(text!==null)e.textContent=text;if(parent)parent.append(e);return e};document.getElementById('title').textContent=cfg.data.title;const records=[];let done=false;cfg.data.questions.forEach((q,i)=>{let s=el('section',null,document.getElementById('main'));el('h2','第 '+(i+1)+' 題',s);let audio=el('audio',null,s);audio.src=cfg.audio[i];audio.preload='none';let count=0;let playing=false;let play=el('button','播放音檔',s);let status=el('p','播放次數：0',s);play.onclick=async()=>{if(playing||done||(cfg.limit&&count>=cfg.limit))return;playing=true;play.disabled=true;try{audio.currentTime=0;await audio.play();count++;status.textContent='播放次數：'+count+(cfg.limit?' / '+cfg.limit:'')}catch(e){playing=false;play.disabled=false;status.textContent='無法播放，請確認瀏覽器支援音檔格式。'}};audio.onended=()=>{playing=false;play.disabled=done||Boolean(cfg.limit&&count>=cfg.limit)};audio.onerror=()=>{playing=false;play.disabled=false;status.textContent='音檔無法播放'};el('p',q.stem,s);let inputs=q.options.map((o,j)=>{let l=el('label',null,s);let r=el('input',null,l);r.type='radio';r.name='q'+i;r.value=j;l.append(document.createTextNode(' '+String.fromCharCode(65+j)+'. '+o));return r});let feedback=el('div',null,s);if(cfg.reveal==='always')el('pre',q.transcript,s);records.push({q,inputs,feedback,audio,play,s})});document.getElementById('submit').onclick=()=>{if(done)return;if(records.some(r=>!r.inputs.some(x=>x.checked))){document.getElementById('score').textContent='請完成所有題目。';return}done=true;let score=0;records.forEach(r=>{let correct=r.inputs[r.q.answer].checked;score+=Number(correct);r.inputs.forEach(x=>x.disabled=true);r.audio.pause();r.play.disabled=true;el('p',(correct?'答對了。':'答錯了。')+' 正解：'+String.fromCharCode(65+r.q.answer),r.feedback);if(cfg.explain)el('p',r.q.explanation,r.feedback);if(cfg.reveal==='after')el('pre',r.q.transcript,r.feedback);if(r.q.writing_task){el('h3','延伸寫作',r.feedback);el('p',r.q.writing_task,r.feedback);let t=el('textarea',null,r.feedback);t.placeholder='在此練習寫作（不會自動儲存或評分）';if(r.q.writing_sample){let details=el('details',null,r.feedback);el('summary','參考答案',details);el('p',r.q.writing_sample,details)}}});document.getElementById('score').textContent='得分：'+score+' / '+records.length;document.getElementById('submit').disabled=true};</script></html>'''
with c:
    raw=st.text_area('貼上 AI 生成的 JSON',height=220)
    if raw.strip():
        try: d=parse(raw)
        except (ValueError,TypeError,KeyError) as e: st.error(str(e)); d=None
        if d:
            st.success('JSON 格式檢查通過；仍須由教師確認內容與程度。')
            limit=st.selectbox('每題播放次數',[0,1,2,3],format_func=lambda x:'不限' if x==0 else str(x)+' 次')
            reveal=st.radio('對話原文',['after','always','never'],format_func=lambda x:{'after':'交卷後顯示','always':'作答時顯示','never':'不顯示'}[x])
            explain=st.checkbox('交卷後顯示解析',True)
            audios=[]; total=0
            for i,q in enumerate(d['questions']):
                with st.expander(f'第 {i+1} 題',expanded=True):
                    st.write(q['transcript']); st.caption('TTS 專用文本'); st.code(q['tts_text'],language=None)
                    st.write(q['stem']); st.write('\n\n'.join(f'{chr(65+j)}. {o}' for j,o in enumerate(q['options']))); st.caption('正解：'+chr(65+q['answer'])+'｜'+q['explanation'])
                    if q.get('writing_task'): st.write(q['writing_task']); st.caption(q.get('writing_sample',''))
                    f=st.file_uploader('上傳本題音檔',type=['mp3','wav','ogg','m4a'],key=f'audio{i}')
                    if f:
                        data=f.getvalue(); total+=len(data); st.audio(data,format={'mp3':'audio/mpeg','wav':'audio/wav','ogg':'audio/ogg','m4a':'audio/mp4'}[f.name.rsplit('.',1)[-1].lower()]); audios.append('data:'+{'mp3':'audio/mpeg','wav':'audio/wav','ogg':'audio/ogg','m4a':'audio/mp4'}[f.name.rsplit('.',1)[-1].lower()]+';base64,'+base64.b64encode(data).decode())
                    else: audios.append(None)
            if total>20*1024*1024: st.warning('音檔總量超過 20 MB，建議壓縮後再輸出。')
            checked=st.checkbox('已確認音文一致、詞彙語法範圍、唯一正解及音檔品質')
            if all(audios) and checked and total<=20*1024*1024:
                st.download_button('下載獨立互動教材 HTML',export(d,audios,limit,reveal,explain),'echo-listening.html','text/html')
            else: st.info('請上傳全部音檔、完成教師檢核，且音檔總量不超過 20 MB。')
    st.caption('教材在瀏覽器本機作答，不傳送成績。播放限制為一般練習用途，並非防作弊機制。')
