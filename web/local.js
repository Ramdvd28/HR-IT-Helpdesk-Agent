// Browser capture with local server recognition when Web Speech is unavailable.
const localMic = el('#local');
let activeRecorder;
if(!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder || !window.AudioContext){
  localMic.disabled=true;
  localMic.textContent='Local mic unsupported';
}
localMic.onclick=async()=>{
  if(activeRecorder?.state==='recording'){activeRecorder.stop();return}
  if(busy||listening)return;
  listening=true;
  mic.disabled=true;
  synth?.cancel();
  let stream, timer;
  const release=()=>{
    clearTimeout(timer);
    stream?.getTracks().forEach(t=>t.stop());
  };
  const reset=()=>{
    release();
    listening=false;
    localMic.textContent='Local mic';
    mic.disabled=!Recognition || !window.isSecureContext;
  };
  try{
    stream=await navigator.mediaDevices.getUserMedia({audio:true});
    const recorder=new MediaRecorder(stream);
    activeRecorder=recorder;
    const parts=[];
    recorder.ondataavailable=e=>parts.push(e.data);
    recorder.onstop=async()=>{
      release();
      state.textContent='Transcribing locally…';
      let ctx;
      try{
        ctx=new AudioContext({sampleRate:16000});
        const audio=await ctx.decodeAudioData(await new Blob(parts).arrayBuffer());
        const pcm=Int16Array.from(audio.getChannelData(0).subarray(0,160000),x=>Math.max(-1,Math.min(1,x))*32767);
        const r=await fetch('/transcribe',{method:'POST',headers:{'Content-Type':'application/octet-stream'},body:pcm});
        if(!r.ok)throw Error();
        field.value=(await r.json()).text;
        state.textContent=field.value?'Check the transcript and press Send.':'No transcript. Type instead.';
      }catch{state.textContent='Local transcription failed. Type instead.'}
      finally{ctx?.close();reset()}
    };
    recorder.start();
    localMic.textContent='Finish';
    state.textContent='Listening locally…';
    timer=setTimeout(()=>{if(recorder.state==='recording')recorder.stop()},8500);
  }catch{reset();state.textContent='Microphone unavailable. Type instead.'}
};
