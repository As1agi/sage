(() => {
  const $ = (id) => document.getElementById(id);
  const appShell = $('appShell');
  const sidebar = $('sidebar');
  const sidebarScrim = $('sidebarScrim');
  const recordBtn = $('recordBtn');
  const stopBtn = $('stopBtn');
  const clearBtn = $('clearBtn');
  const statusEl = $('status');
  const transcriptEl = $('transcriptOutput');
  const commandOutputEl = $('commandOutput');
  const commandSummaryEl = $('commandSummary');
  const feedbackCard = $('feedbackCard');
  const errorCard = $('errorCard');
  const timerEl = $('recordingTime');
  const testTextBtn = $('testTextBtn');

  let recorder = null;
  let stream = null;
  let chunks = [];
  let startedAt = 0;
  let timerHandle = null;
  let isBusy = false;
  let toastHandle = null;

  function setStatus(message, kind = '') {
    statusEl.className = `status-line ${kind}`;
    statusEl.textContent = message;
  }

  function formatTime(ms) {
    const seconds = Math.floor(ms / 1000);
    return `${String(Math.floor(seconds / 60)).padStart(2, '0')}:${String(seconds % 60).padStart(2, '0')}`;
  }

  function chooseMimeType() {
    const candidates = ['audio/webm;codecs=opus', 'audio/webm', 'audio/ogg;codecs=opus', 'audio/ogg', 'audio/mp4'];
    return candidates.find(type => window.MediaRecorder && MediaRecorder.isTypeSupported(type)) || '';
  }

  function extensionForMime(mimeType) {
    const base = (mimeType || '').split(';')[0].toLowerCase();
    if (base.includes('ogg')) return 'ogg';
    if (base.includes('mp4')) return 'm4a';
    if (base.includes('wav')) return 'wav';
    if (base.includes('mpeg') || base.includes('mp3')) return 'mp3';
    return 'webm';
  }

  async function stopTracks() {
    if (stream) {
      stream.getTracks().forEach(track => track.stop());
      stream = null;
    }
  }

  function clearPipelineSteps() {
    ['stepRecord', 'stepTranscribe', 'stepInterpret', 'stepResult'].forEach(id => $(id).classList.remove('active', 'done'));
  }

  function setStep(id, state) {
    const element = $(id);
    if (element) element.classList.add(state);
  }

  function setBusy(busy) {
    isBusy = busy;
    recordBtn.disabled = busy || (recorder && recorder.state === 'recording');
    stopBtn.disabled = busy || !recorder || recorder.state !== 'recording';
    testTextBtn.disabled = busy;
    clearBtn.disabled = busy;
  }

  function clearResults() {
    transcriptEl.textContent = 'Your transcribed words will appear here after recording.';
    transcriptEl.classList.add('placeholder');
    commandOutputEl.textContent = 'No command generated yet.';
    commandSummaryEl.className = 'command-summary';
    commandSummaryEl.replaceChildren();
    const icon = document.createElement('div');
    icon.className = 'empty-command-icon';
    icon.textContent = '{ }';
    const text = document.createElement('span');
    text.textContent = 'Your structured command will appear here.';
    commandSummaryEl.append(icon, text);
    $('transcriptMeta').textContent = 'No recording processed';
    $('commandMeta').textContent = 'No command generated';
    $('resultTag').textContent = 'Waiting for audio';
    $('resultTag').className = 'result-tag';
    feedbackCard.hidden = true;
    errorCard.hidden = true;
    clearPipelineSteps();
  }

  function showError(data, fallbackMessage) {
    const message = data?.error || fallbackMessage || 'The request could not be completed.';
    $('errorTitle').textContent = data?.stage ? `Problem during ${String(data.stage).replaceAll('_', ' ')}` : 'Processing failed';
    $('errorMessage').textContent = message;
    $('errorHint').textContent = data?.hint || 'Try again. If the issue persists, check the Flask server log.';
    $('errorRequestId').textContent = data?.request_id ? `Request ID: ${data.request_id}` : '';
    errorCard.hidden = false;
    feedbackCard.hidden = true;
    setStatus(message, 'error');
  }

  function renderCommand(command) {
    commandSummaryEl.replaceChildren();
    commandSummaryEl.className = 'command-summary has-command';
    const name = document.createElement('span');
    name.className = 'command-name';
    name.textContent = command?.command || 'unknown';
    const intent = document.createElement('p');
    intent.className = 'command-intent';
    intent.textContent = command?.intent || 'No intent description returned.';
    const chips = document.createElement('div');
    chips.className = 'command-fields';
    const params = command?.parameters || {};
    const entries = Object.entries(params).slice(0, 8);
    if (entries.length) {
      for (const [key, value] of entries) {
        const chip = document.createElement('span');
        chip.className = 'field-chip';
        chip.textContent = `${key}: ${typeof value === 'string' ? value : JSON.stringify(value)}`;
        chips.append(chip);
      }
    } else {
      const chip = document.createElement('span');
      chip.className = 'field-chip';
      chip.textContent = 'No parameters extracted';
      chips.append(chip);
    }
    commandSummaryEl.append(name, intent, chips);
  }

  function renderResult(data) {
    transcriptEl.textContent = data.transcript || '(No transcript text returned)';
    transcriptEl.classList.toggle('placeholder', !data.transcript);
    const command = data.command || {};
    commandOutputEl.textContent = JSON.stringify(command, null, 2);
    renderCommand(command);
    if (command.user_feedback) {
      $('feedbackText').textContent = command.user_feedback;
      $('clarificationText').textContent = command.requires_clarification && command.clarification_question
        ? `Clarification needed: ${command.clarification_question}` : '';
      feedbackCard.hidden = false;
    } else {
      feedbackCard.hidden = true;
    }
    errorCard.hidden = true;
    $('transcriptMeta').textContent = data.models?.transcription
      ? `Transcribed with ${data.models.transcription}${data.transcription_note ? ' · fallback used' : ''}`
      : 'Transcript received';
    $('commandMeta').textContent = data.models?.command_processing
      ? `Interpreted with ${data.models.command_processing} · confidence ${Math.round((command.confidence || 0) * 100)}%`
      : 'Command generated';
    $('resultTag').textContent = 'Processed successfully';
    $('resultTag').className = 'result-tag ready';
    setStep('stepRecord', 'done');
    setStep('stepTranscribe', 'done');
    setStep('stepInterpret', 'done');
    setStep('stepResult', 'done');
    clearBtn.disabled = false;
  }

  async function parseResponse(response) {
    const text = await response.text();
    let data;
    try { data = text ? JSON.parse(text) : {}; }
    catch { data = { error: `The server returned an unreadable response (${response.status}).` }; }
    if (!response.ok) {
      const error = new Error(data.error || `Request failed (${response.status})`);
      error.payload = data;
      error.status = response.status;
      throw error;
    }
    return data;
  }

  async function sendAudio(blob, mimeType) {
    if (!blob || blob.size < 256) {
      setStatus('The recording is empty or too short. Please record again.', 'error');
      setBusy(false);
      return;
    }
    const form = new FormData();
    form.append('audio', blob, `recording.${extensionForMime(mimeType)}`);
    setBusy(true);
    clearPipelineSteps();
    setStep('stepTranscribe', 'active');
    setStatus('Uploading audio and requesting transcription…');
    $('recordPrompt').textContent = 'Gemini is processing your recording';
    transcriptEl.textContent = 'Transcribing audio…';
    transcriptEl.classList.add('placeholder');
    commandOutputEl.textContent = 'Waiting for transcript…';
    errorCard.hidden = true;
    feedbackCard.hidden = true;
    try {
      const response = await fetch('/api/process-audio', { method: 'POST', body: form });
      const data = await parseResponse(response);
      setStep('stepTranscribe', 'done');
      setStep('stepInterpret', 'active');
      renderResult(data);
      setStatus(data.transcription_note ? 'Processed using the fallback transcription model.' : 'Done. Transcript and command JSON are ready.', 'success');
      $('recordPrompt').textContent = 'Your voice request has been processed';
    } catch (error) {
      const payload = error.payload || {};
      if (payload.transcript) {
        transcriptEl.textContent = payload.transcript;
        transcriptEl.classList.remove('placeholder');
        setStep('stepTranscribe', 'done');
      } else {
        transcriptEl.textContent = 'No transcript returned.';
      }
      commandOutputEl.textContent = payload.details ? JSON.stringify(payload.details, null, 2) : (payload.code || error.message);
      showError(payload, error.message);
      $('recordPrompt').textContent = 'There was a problem processing your request';
    } finally {
      setBusy(false);
      recorder = null;
      $('recorderStage').classList.remove('processing');
    }
  }

  recordBtn.addEventListener('click', async () => {
    if (isBusy) return;
    if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
      setStatus('This browser cannot record audio. Use a current browser over HTTPS or localhost.', 'error');
      return;
    }
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } });
      const mimeType = chooseMimeType();
      recorder = mimeType ? new MediaRecorder(stream, { mimeType }) : new MediaRecorder(stream);
      chunks = [];
      recorder.addEventListener('dataavailable', event => {
        if (event.data && event.data.size > 0) chunks.push(event.data);
      });
      recorder.addEventListener('stop', async () => {
        clearInterval(timerHandle);
        const finalType = recorder?.mimeType || mimeType || 'audio/webm';
        const blob = new Blob(chunks, { type: finalType });
        await stopTracks();
        $('waveform').classList.remove('active');
        $('recordState').className = 'record-state processing';
        $('recordStateText').textContent = 'Processing';
        $('recordPrompt').textContent = 'Preparing your recording';
        await sendAudio(blob, finalType);
        $('recordState').className = 'record-state';
        $('recordStateText').textContent = 'Ready';
        $('waveform').classList.remove('active');
      }, { once: true });
      recorder.start(250);
      startedAt = Date.now();
      timerEl.textContent = '00:00';
      timerHandle = setInterval(() => { timerEl.textContent = formatTime(Date.now() - startedAt); }, 250);
      recordBtn.disabled = true;
      recordBtn.classList.add('recording');
      $('recordState').className = 'record-state recording';
      $('recordStateText').textContent = 'Recording';
      $('recordPrompt').textContent = 'Listening… speak clearly';
      $('waveform').classList.add('active');
      stopBtn.disabled = false;
      clearBtn.disabled = true;
      setStatus('Recording. Press “Stop & process” when you are finished.');
      setStep('stepRecord', 'active');
    } catch (error) {
      await stopTracks();
      $('recordState').className = 'record-state';
      $('recordStateText').textContent = 'Ready';
      setStatus(`Could not access the microphone: ${error.message}`, 'error');
    }
  });

  stopBtn.addEventListener('click', () => {
    if (recorder && recorder.state !== 'inactive') {
      stopBtn.disabled = true;
      recordBtn.classList.remove('recording');
      clearInterval(timerHandle);
      recorder.stop();
      $('recordState').className = 'record-state processing';
      $('recordStateText').textContent = 'Finishing';
      setStatus('Finishing the recording…');
    }
  });

  clearBtn.addEventListener('click', () => {
    clearResults();
    $('recordPrompt').textContent = 'Press the microphone to start recording';
    setStatus('Results cleared. Ready for another recording.');
    clearBtn.disabled = true;
  });

  testTextBtn.addEventListener('click', async () => {
    const transcript = $('manualTranscript').value.trim();
    if (!transcript) { setStatus('Enter some text before testing the command parser.', 'error'); return; }
    setBusy(true);
    clearPipelineSteps();
    setStep('stepTranscribe', 'done');
    setStep('stepInterpret', 'active');
    transcriptEl.textContent = transcript;
    transcriptEl.classList.remove('placeholder');
    commandOutputEl.textContent = 'Interpreting transcript…';
    feedbackCard.hidden = true;
    errorCard.hidden = true;
    setStatus('Sending text to Gemini for command interpretation…');
    try {
      const response = await fetch('/api/process-text', {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ transcript })
      });
      const data = await parseResponse(response);
      renderResult(data);
      $('transcriptMeta').textContent = 'Manually supplied transcript';
      setStatus('Command JSON generated.', 'success');
      $('resultTag').textContent = 'Text test complete';
    } catch (error) {
      const payload = error.payload || {};
      commandOutputEl.textContent = payload.details ? JSON.stringify(payload.details, null, 2) : error.message;
      showError(payload, error.message);
    } finally {
      setBusy(false);
    }
  });

  document.querySelectorAll('[data-copy]').forEach(button => {
    button.addEventListener('click', async () => {
      const element = $(button.dataset.copy);
      const text = element?.textContent || '';
      if (!text || text.startsWith('Your ') || text.startsWith('No ')) { showToast('Nothing to copy yet.'); return; }
      try { await navigator.clipboard.writeText(text); showToast('Copied to clipboard.'); }
      catch { showToast('Clipboard access is unavailable in this browser.'); }
    });
  });

  function showToast(message) {
    const toast = $('toast');
    toast.textContent = message;
    toast.classList.add('show');
    clearTimeout(toastHandle);
    toastHandle = setTimeout(() => toast.classList.remove('show'), 2200);
  }

  function setView(view) {
    const assistant = view === 'assistant';
    $('assistantView').classList.toggle('active', assistant);
    $('assistantView').hidden = !assistant;
    $('paymentsView').classList.toggle('active', !assistant);
    $('paymentsView').hidden = assistant;
    $('currentSection').textContent = assistant ? 'Assistant' : 'Payments';
    document.querySelectorAll('.nav-item').forEach(item => {
      const selected = item.dataset.view === view;
      item.classList.toggle('active', selected);
      if (selected) item.setAttribute('aria-current', 'page'); else item.removeAttribute('aria-current');
    });
    closeMobileSidebar();
  }

  function closeMobileSidebar() {
    sidebar.classList.remove('mobile-open');
    sidebarScrim.classList.remove('visible');
  }
  $('collapseSidebar').addEventListener('click', () => appShell.classList.toggle('sidebar-collapsed'));
  $('openSidebar').addEventListener('click', () => { sidebar.classList.add('mobile-open'); sidebarScrim.classList.add('visible'); });
  sidebarScrim.addEventListener('click', closeMobileSidebar);
  document.querySelectorAll('.nav-item').forEach(item => item.addEventListener('click', () => setView(item.dataset.view)));
  $('backToAssistant').addEventListener('click', () => setView('assistant'));

  const aboutDialog = $('aboutDialog');
  $('helpButton').addEventListener('click', () => aboutDialog.showModal());
  $('closeAbout').addEventListener('click', () => aboutDialog.close());
  $('aboutOk').addEventListener('click', () => aboutDialog.close());

  async function checkHealth() {
    try {
      const response = await fetch('/health', { cache: 'no-store' });
      const data = await response.json();
      const pill = $('connectionPill');
      if (response.ok && data.gemini_configured) {
        pill.className = 'connection-pill online';
        $('connectionText').textContent = 'Gemini configured';
      } else {
        pill.className = 'connection-pill offline';
        $('connectionText').textContent = 'API key required';
      }
    } catch {
      $('connectionPill').className = 'connection-pill offline';
      $('connectionText').textContent = 'Server unavailable';
    }
  }

  checkHealth();
  window.addEventListener('beforeunload', () => {
    clearInterval(timerHandle);
    if (recorder && recorder.state !== 'inactive') recorder.stop();
    stopTracks();
  });
})();
