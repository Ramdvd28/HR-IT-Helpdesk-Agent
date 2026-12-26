const el = s => document.querySelector(s);
const log = el('#log'), form = el('form'), field = el('form input'), mic = el('#mic');
const state = el('#state'), speak = el('#speak'), synth = window.speechSynthesis;
let busy = false, listening = false;
function add(parent, tag, text, cls='') {
  const item = document.createElement(tag);
  item.className = cls;
  item.textContent = text;
  parent.append(item);
  return item;
}
window.addEventListener('DOMContentLoaded',()=>{
  fetch('/health').then(r=>r.json()).then(r=>{
    el('#mode').textContent='Demo · E001 · '+r.mode;
    if(r.local_voice===false) disableLocalVoice();
  }).catch(()=>state.textContent='Offline');
});
for (const q of ['How do I request annual leave?', 'What is my leave balance?', 'What is my department?', 'How do I connect to VPN?', 'Open a device ticket']) {
  add(el('#examples'),'button',q).onclick=()=>send(q);
}
async function send(text, token, voiceInput = false) {
  if(busy || listening || !text.trim()) return;
  busy=true;
  synth?.cancel();
  if (!voiceInput) field.value='';
  el('#local').disabled=true;
  el('#send').disabled=true;
  mic.disabled=true;
  add(log,'article',text,'user');
  log.scrollTop=log.scrollHeight;
  state.textContent='Checking…';
  try {
    const response=await fetch(token?'/confirm':'/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(token?{token}:{text})});
    const data=await response.json();
    const msg=add(log,'article',data.answer,data.status);
    for(const c of data.citations) add(msg,'small',c);
    if(data.status==='confirm'){
      const controls=add(msg,'div','');
      add(controls,'button','Confirm ticket').onclick=()=>{
        if(busy||listening)return;
        controls.remove();
        send('Confirm ticket',data.token);
      };
      add(controls,'button','Cancel').onclick=()=>controls.replaceWith('Cancelled');
    }
    state.textContent=({answered:'Ready',refused:'Request declined',confirm:'Confirmation needed',error:'Service error',unavailable:'No supported answer'})[data.status];
    if(speak.checked && synth){
      const voice=new SpeechSynthesisUtterance(data.answer);
      voice.lang='en-US';
      voice.onerror=e=>{if(!['canceled','interrupted'].includes(e.error)) state.textContent='Speech failed. Read the answer above.'};
      synth.speak(voice);
    }
  } catch {
    state.textContent='Connection failed. Check with IT before retrying a ticket.';
  } finally {
    busy=false;
    el('#local').disabled=!localAvailable;
    el('#send').disabled=false;
    mic.disabled=!Recognition || !window.isSecureContext;
    log.scrollTop=log.scrollHeight;
    field.focus();
  }
}
form.onsubmit=e=>{e.preventDefault();send(field.value)};
el('#stop').onclick=()=>synth?.cancel();
if(!synth){speak.disabled=true;el('#stop').textContent='Playback unsupported'}
const Recognition=window.SpeechRecognition||window.webkitSpeechRecognition;
if(!Recognition || !window.isSecureContext){
  mic.disabled=true;
  el('#note').textContent='Browser recognition unavailable. Try Local mic or type. Use fictional data only.';
} else {
  const rec=new Recognition();
  rec.lang='en-US';
  let finalText='', accepting=false;
  rec.onresult=e=>{
    const result=e.results[e.resultIndex];
    if(accepting && result.isFinal) finalText=result[0].transcript.trim();
  };
  rec.onerror=()=>{accepting=false;finalText='';state.textContent='Recognition unavailable. Try Local mic or type.'};
  rec.onend=()=>{
    accepting=false;
    listening=false;
    mic.textContent='Browser mic';
    const text=finalText;
    finalText='';
    if(text) send(text,null,true);
    else if(state.textContent==='Listening…') state.textContent='No transcript. Try Local mic or type.';
  };
  mic.onclick=()=>{
    if(listening){rec.stop();return}
    synth?.cancel();
    try{finalText='';rec.start();accepting=true;listening=true;mic.textContent='Finish';state.textContent='Listening…'}
    catch{state.textContent='Recognition unavailable. Type instead.'}
  };
}
