// Capture once, stop after a pause, then send only a successful transcript.
const localMic = el('#local');
const cancelVoice = el('#cancelVoice');
let localAvailable = !!(navigator.mediaDevices?.getUserMedia && window.MediaRecorder && window.AudioContext);
let activeRecorder;
if (!localAvailable) {
  localMic.disabled = true;
  localMic.textContent = 'Local mic unsupported';
}
function disableLocalVoice() {
  localAvailable = false;
  localMic.disabled = true;
  localMic.textContent = 'Local mic unavailable';
  el('#note').textContent = 'Local speech model missing. Run python scripts/voice_model.py or use Browser mic or text.';
}

localMic.onclick = async () => {
  if (activeRecorder?.state === 'recording') {
    activeRecorder.stop();
    return;
  }
  if (busy || listening) return;
  listening = true;
  mic.disabled = true;
  localMic.disabled = true;
  el('#send').disabled = true;
  synth?.cancel();
  state.textContent = 'Starting microphone…';
  let stream, ctx, timer, meter, cancelled = false;
  const release = () => {
    clearTimeout(timer);
    clearInterval(meter);
    stream?.getTracks().forEach(t => t.stop());
  };
  const reset = () => {
    release();
    ctx?.close();
    listening = false;
    activeRecorder = null;
    localMic.textContent = 'Local mic';
    cancelVoice.hidden = true;
    localMic.disabled = false;
    mic.disabled = !Recognition || !window.isSecureContext;
    el('#send').disabled = false;
  };
  try {
    ctx = new AudioContext({sampleRate:16000});
    await ctx.resume();
    stream = await navigator.mediaDevices.getUserMedia({
      audio:{channelCount:1, echoCancellation:true, noiseSuppression:true, autoGainControl:true}
    });
    const recorder = new MediaRecorder(stream);
    activeRecorder = recorder;
    const analyser = ctx.createAnalyser();
    ctx.createMediaStreamSource(stream).connect(analyser);
    analyser.fftSize = 1024;
    const frame = new Float32Array(analyser.fftSize);
    const parts = [];
    let voiced = 0, lastVoice = 0;
    recorder.ondataavailable = e => parts.push(e.data);
    let completed = false;
    recorder.onerror = () => {cancelled = true;};
    recorder.onstop = async () => {
      if (completed) return;
      completed = true;
      release();
      localMic.disabled = true;
      let transcript = '';
      try {
        if (cancelled) return;
        state.textContent = 'Transcribing locally…';
        const audio = await ctx.decodeAudioData(await new Blob(parts).arrayBuffer());
        const pcm = Int16Array.from(audio.getChannelData(0).subarray(0,160000),
          x => Math.max(-1,Math.min(1,x))*32767);
        const response = await fetch('/transcribe', {
          method:'POST',headers:{'Content-Type':'application/octet-stream'},body:pcm
        });
        if (!response.ok) throw Error();
        transcript = (await response.json()).text.trim();
        if (!transcript) state.textContent = 'I couldn’t hear that clearly. Try again or type.';
      } catch {
        state.textContent = 'Local transcription unavailable. Try Browser mic or type.';
      } finally {
        reset();
        if (cancelled) state.textContent = 'Recording cancelled.';
      }
      if (transcript && !cancelled) send(transcript, null, true);
    };
    cancelVoice.onclick = () => {
      cancelled = true;
      if (recorder.state === 'recording') recorder.stop();
    };
    recorder.start();
    cancelVoice.hidden = false;
    localMic.disabled = false;
    localMic.textContent = 'Finish';
    state.textContent = 'Listening… Pause to send automatically.';
    meter = setInterval(() => {
      if (recorder.state !== 'recording') return;
      analyser.getFloatTimeDomainData(frame);
      let energy = 0;
      for (const value of frame) energy += value * value;
      if (Math.sqrt(energy / frame.length) > 0.012) {
        voiced++;
        lastVoice = performance.now();
      }
      if (voiced >= 4 && performance.now() - lastVoice > 1050) recorder.stop();
    }, 50);
    timer = setTimeout(() => {
      if (recorder.state === 'recording') recorder.stop();
    }, 9500);
  } catch {
    reset();
    state.textContent = 'Microphone unavailable. Check permission or type.';
  }
};
