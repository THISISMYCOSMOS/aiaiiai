(() => {
  const byId = (id) => document.getElementById(id);
  const editStatus = byId('edit-status');
  const loadStatus = byId('load-status');
  const exportStatus = byId('export-status');
  const takeList = byId('take-list');
  const compareTracks = byId('compare-tracks');
  const lengthInput = byId('pause-length');
  const approvalChoice = byId('approval-choice');
  const takeViews = new Map();
  const waveforms = new Map();
  const buffers = new WeakMap();
  const workspaces = {
    demo: { takes: [], revisions: new Map() },
    live: { takes: [], revisions: new Map() },
  };
  const storageKey = 'neomokbo.profile.v1';
  let mode = 'demo';
  let workspace = workspaces.demo;
  let demoProfile;
  let service;
  let savedProfile;
  let draft;
  let generation;
  let busy;
  let demoError;
  let context;
  let playing;
  let playbackRequest = 0;
  let frame = 0;
  let downloadUrl;

  function milliseconds(clip) {
    return Math.round(1000 * (clip.pauseEnd - clip.pauseStart) / clip.sampleRate);
  }

  function duration(clip) {
    return (clip.samples.length / clip.sampleRate).toFixed(2) + '초';
  }

  async function asset(file) {
    if (window.studioAssets) return window.studioAssets[file];
    const response = await fetch('assets/' + file);
    if (!response.ok) throw new Error('예시 파일을 읽지 못했습니다.');
    return file.endsWith('.json') ? response.json() : response.arrayBuffer();
  }

  async function loadClip(file, pause) {
    return decodeClip(await asset(file), pause);
  }

  function decodeClip(bytes, pause) {
    const clip = VoiceAudio.decodeMonoWav(bytes);
    if (!pause) return clip;
    const [pauseStart, pauseEnd] = pause;
    if (!Number.isInteger(pauseStart) || !Number.isInteger(pauseEnd)
        || pauseStart < 1 || pauseStart >= pauseEnd || pauseEnd >= clip.samples.length
        || clip.samples.subarray(pauseStart, pauseEnd).some((sample) => sample !== 0)) {
      throw new Error('예시 파일의 쉼 위치를 확인하지 못했습니다.');
    }
    return { ...clip, pauseStart, pauseEnd };
  }

  function setPlayButton(button, isPlaying) {
    button.classList.toggle('playing', isPlaying);
    button.setAttribute('aria-label', button.dataset.label + (isPlaying ? ' 중지' : ' 듣기'));
    button.firstElementChild.textContent = isPlaying ? '■' : '▶';
  }

  function drawWave(canvas, info, progress) {
    const pen = canvas.getContext('2d');
    const width = canvas.width;
    const height = canvas.height;
    pen.clearRect(0, 0, width, height);
    const { clip, peaks } = info;
    const size = clip.samples.length;
    if (clip.pauseEnd) {
      pen.fillStyle = '#f9e8b3';
      pen.fillRect(width * clip.pauseStart / size, 0, width * (clip.pauseEnd - clip.pauseStart) / size, height);
    }
    for (let bar = 0; bar < peaks.length; bar++) {
      const ratio = bar / peaks.length;
      const amplitude = Math.max(2, peaks[bar] * height * .9);
      pen.fillStyle = progress !== undefined && ratio <= progress ? '#195440' : '#8eaa9d';
      pen.fillRect(ratio * width, (height - amplitude) / 2, width / peaks.length * .63, amplitude);
    }
    if (progress !== undefined) {
      pen.fillStyle = '#17483e';
      pen.fillRect(width * progress, 0, 2, height);
    }
  }

  function registerWave(canvas, clip) {
    const barCount = Math.round(canvas.width / 4);
    const peaks = Array.from({ length: barCount }, (_, bar) => {
      const start = Math.floor(clip.samples.length * bar / barCount);
      const end = Math.floor(clip.samples.length * (bar + 1) / barCount);
      let peak = 0;
      for (let index = start; index < end; index++) peak = Math.max(peak, Math.abs(clip.samples[index]));
      return peak / 32768;
    });
    const info = { clip, peaks };
    waveforms.set(canvas, info);
    drawWave(canvas, info);
  }

  function drawPlayhead() {
    if (!playing) return;
    const { canvas, clip, start, began } = playing;
    if (canvas) {
      const sample = start + (context.currentTime - began) * clip.sampleRate;
      drawWave(canvas, waveforms.get(canvas), sample / clip.samples.length);
    }
    frame = requestAnimationFrame(drawPlayhead);
  }

  function stopPlayback() {
    playbackRequest++;
    cancelAnimationFrame(frame);
    if (!playing) return;
    const { source, button, canvas } = playing;
    playing = undefined;
    source.onended = null;
    source.stop();
    source.disconnect();
    setPlayButton(button, false);
    if (canvas) drawWave(canvas, waveforms.get(canvas));
  }

  function playbackBounds(clip, isComparison) {
    if (!isComparison || !clip.pauseEnd || byId('play-scope').value === 'full') {
      return [0, clip.samples.length];
    }
    return [
      Math.max(0, clip.pauseStart - Math.round(.75 * clip.sampleRate)),
      Math.min(clip.samples.length, clip.pauseEnd + Math.round(.9 * clip.sampleRate)),
    ];
  }

  async function play(clip, button, canvas, isComparison = false) {
    const current = playing;
    const isStopping = current?.button === button;
    let [start, end] = playbackBounds(clip, isComparison);
    if (isComparison && clip.pauseEnd && current?.isComparison && !isStopping) {
      const currentSample = current.start + (context.currentTime - current.began) * current.clip.sampleRate;
      const mapped = VoiceAudio.correspondingSample(currentSample, current.clip, clip);
      if (mapped < end - clip.sampleRate * .05) start = Math.max(start, mapped);
    }
    stopPlayback();
    if (isStopping) return;
    const request = playbackRequest;
    try {
      context ??= new AudioContext();
      await context.resume();
      if (request !== playbackRequest) return;
      if (!buffers.has(clip)) {
        const buffer = context.createBuffer(1, clip.samples.length, clip.sampleRate);
        buffer.copyToChannel(Float32Array.from(clip.samples, (sample) => sample / 32768), 0);
        buffers.set(clip, buffer);
      }
      const source = context.createBufferSource();
      source.buffer = buffers.get(clip);
      source.connect(context.destination);
      const began = context.currentTime;
      source.start(began, start / clip.sampleRate, (end - start) / clip.sampleRate);
      playing = { source, clip, button, canvas, start, began, isComparison };
      setPlayButton(button, true);
      source.onended = () => {
        if (playing?.source === source) stopPlayback();
      };
      drawPlayhead();
      return true;
    } catch (error) {
      if (request !== playbackRequest) return;
      loadStatus.hidden = false;
      loadStatus.textContent = '음성을 재생하지 못했습니다. 브라우저의 오디오 설정을 확인해 주세요.';
      console.error(error);
    }
  }

  function renderTakes() {
    takeList.querySelectorAll('canvas').forEach((canvas) => waveforms.delete(canvas));
    takeList.replaceChildren();
    takeViews.clear();
    for (const take of workspace.takes) {
      const card = byId('take-template').content.firstElementChild.cloneNode(true);
      const button = card.querySelector('.play');
      const canvas = card.querySelector('.wave');
      const choice = card.querySelector('.choice');
      card.querySelector('h3').textContent = take.title;
      const pause = take.clip.pauseEnd ? '쉼 ' + milliseconds(take.clip) + ' ms' : '대사 전체';
      card.querySelector('.take-name p').textContent = take.speed ? take.speed.toFixed(2) + '× · ' + pause : pause;
      card.querySelector('.duration').textContent = duration(take.clip);
      button.dataset.label = take.title;
      setPlayButton(button, false);
      button.addEventListener('click', () => play(take.clip, button, canvas));
      choice.addEventListener('click', () => selectTake(take));
      takeList.append(card);
      registerWave(canvas, take.clip);
      takeViews.set(take, { card, choice });
    }
  }

  function renderCompare() {
    compareTracks.querySelectorAll('canvas').forEach((canvas) => waveforms.delete(canvas));
    compareTracks.replaceChildren();
    if (!workspace.selected) return;
    const versions = [['A 원본', workspace.selected.clip], ['B 수정본', workspace.revisions.get(workspace.selected)]];
    for (const [label, clip] of versions) {
      const row = byId('compare-template').content.firstElementChild.cloneNode(true);
      const button = row.querySelector('.play');
      const canvas = row.querySelector('.wave');
      row.querySelector('strong').textContent = label;
      row.querySelector('.duration').textContent = clip ? duration(clip) : '미생성';
      button.dataset.label = label;
      setPlayButton(button, false);
      button.disabled = !clip;
      compareTracks.append(row);
      if (clip) {
        registerWave(canvas, clip);
        button.addEventListener('click', () => play(clip, button, canvas, true));
      }
    }
  }

  function renderApproval(defaultVersion = 'A') {
    const { selected, approved, revisions } = workspace;
    approvalChoice.replaceChildren(new Option(
      selected ? 'A 원본 · ' + selected.title : '선택할 후보 없음', 'A'
    ));
    if (revisions.has(selected)) approvalChoice.add(new Option('B 수정본 · ' + selected.title, 'B'));
    approvalChoice.value = defaultVersion;
    approvalChoice.disabled = !selected;
    byId('approve').disabled = !selected;
    byId('download').disabled = !approved;
    exportStatus.textContent = approved
      ? approved.label + ' 승인 완료. ' + duration(approved.clip) + ' · ' + approved.clip.sampleRate / 1000 + ' kHz'
      : '선택한 테이크를 승인하면 WAV를 저장할 수 있습니다.';
  }

  function updateAdjustment() {
    const value = Number(lengthInput.value);
    byId('pause-value').value = value + ' ms';
    lengthInput.setAttribute('aria-valuetext', value + ' 밀리초');
    const compared = workspace.revisions.get(workspace.selected) ?? workspace.selected?.clip;
    byId('apply').disabled = !compared?.pauseEnd || value === milliseconds(compared);
  }

  function selectTake(take) {
    if (workspace.selected === take) return;
    stopPlayback();
    workspace.selected = take;
    renderEditor();
  }

  function renderEditor() {
    const { selected, revisions } = workspace;
    for (const [item, { card, choice }] of takeViews) {
      const active = item === selected;
      card.classList.toggle('selected', active);
      choice.textContent = active ? '편집 기준으로 선택됨' : '이 후보 다듬기';
      choice.setAttribute('aria-pressed', String(active));
    }
    const revision = revisions.get(selected);
    const canEdit = Boolean(selected?.clip.pauseEnd);
    const originalMs = canEdit ? milliseconds(selected.clip) : 0;
    byId('base-label').textContent = selected ? '기준 · ' + selected.title : '기준 선택 대기';
    byId('segments').hidden = !canEdit;
    byId('pause-form').hidden = !canEdit;
    byId('play-scope').disabled = !canEdit;
    byId('play-scope').value = canEdit ? 'pause' : 'full';
    lengthInput.disabled = !canEdit;
    byId('phrase-before').textContent = selected?.phrases?.[0] ?? '';
    byId('phrase-after').textContent = selected?.phrases?.[1] ?? '';
    byId('gap-label').textContent = '원본 쉼 ' + originalMs + ' ms';
    if (revision) {
      showRevision(revision);
    } else {
      editStatus.textContent = canEdit ? '수정본을 만들면 원본과 번갈아 들을 수 있습니다.'
        : selected ? '이 대사는 전체로 들을 수 있습니다. 쉼을 편집하려면 대사를 구절로 나눠 다시 생성해 주세요.'
          : '후보를 선택하면 쉼 편집을 시작할 수 있습니다.';
    }
    if (canEdit) lengthInput.value = revision ? milliseconds(revision) : originalMs;
    updateAdjustment();
    renderCompare();
    renderApproval(revision ? 'B' : 'A');
  }

  function showRevision(clip) {
    editStatus.textContent = '쉼 ' + milliseconds(workspace.selected.clip) + ' → ' + milliseconds(clip)
      + ' ms. 쉼 앞뒤의 음성 샘플은 원본과 같습니다.';
  }

  byId('pause-form').addEventListener('submit', (event) => {
    event.preventDefault();
    const { selected, revisions } = workspace;
    if (!selected || byId('apply').disabled) return;
    stopPlayback();
    const revision = VoiceAudio.editPause(selected.clip, Number(lengthInput.value));
    revisions.set(selected, revision);
    renderCompare();
    renderApproval('B');
    updateAdjustment();
    showRevision(revision);
    compareTracks.querySelectorAll('button')[1].focus({ preventScroll: true });
  });
  lengthInput.addEventListener('input', updateAdjustment);
  byId('play-scope').addEventListener('change', stopPlayback);
  byId('approve').addEventListener('click', () => {
    const { selected, revisions } = workspace;
    const version = approvalChoice.value;
    const clip = version === 'B' ? revisions.get(selected) : selected.clip;
    if (!clip) return;
    const label = selected.title + ' · ' + (version === 'B' ? 'B 수정본' : 'A 원본');
    const prefix = selected.character || 'haru';
    const filename = prefix.replace(/[^\p{L}\p{N}_-]+/gu, '-')
      + '-scene-' + selected.id + '-' + version.toLowerCase() + '.wav';
    workspace.approved = { clip, label, filename };
    renderApproval(version);
  });
  byId('download').addEventListener('click', () => {
    const { approved } = workspace;
    if (!approved) return;
    const wav = new Blob([VoiceAudio.encodeMonoWav(approved.clip)], { type: 'audio/wav' });
    if (downloadUrl) URL.revokeObjectURL(downloadUrl);
    downloadUrl = URL.createObjectURL(wav);
    const link = document.createElement('a');
    link.href = downloadUrl;
    link.download = approved.filename;
    document.body.append(link);
    link.click();
    link.remove();
    exportStatus.textContent = approved.label + ' WAV 저장 요청을 보냈습니다.';
  });

  function bytesFromBase64(encoded) {
    return Uint8Array.from(atob(encoded), (char) => char.charCodeAt(0)).buffer;
  }

  async function post(path, payload) {
    const response = await fetch(path, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || '음성을 만들지 못했습니다.');
    return result;
  }

  function profileInput() {
    return { name: byId('character-name').value.trim(), signature: byId('signature').value.trim() };
  }

  function draftMatchesInput() {
    const { name, signature } = profileInput();
    return draft && draft.name === name && draft.signature === signature;
  }

  function renderLiveControls() {
    const canSubmit = service?.connected && !busy;
    const hasDraft = Boolean(draftMatchesInput());
    byId('make-profile').disabled = !canSubmit;
    byId('profile-actions').hidden = !hasDraft;
    byId('draft-play').disabled = !hasDraft || Boolean(busy);
    byId('save-profile').disabled = !canSubmit || !hasDraft || !draft.listened || draft === savedProfile;
    byId('generate-takes').disabled = !canSubmit || !savedProfile;
    for (const id of ['character-name', 'signature', 'line-input', 'scene-input', 'mode-demo', 'mode-live']) {
      byId(id).disabled = Boolean(busy);
    }
  }

  function renderWorkspace() {
    const live = mode === 'live';
    for (const id of ['live-profile', 'live-scene']) byId(id).hidden = !live;
    for (const id of ['demo-profile', 'demo-scene']) byId(id).hidden = live;
    byId('mode-live').setAttribute('aria-pressed', String(live));
    byId('mode-demo').setAttribute('aria-pressed', String(!live));
    byId('intro-text').textContent = live
      ? '캐릭터의 말투를 듣고 저장한 뒤, 장면에 맞는 대사를 만들어 보세요.'
      : '같은 목소리로 읽은 두 테이크를 듣고, 쉼의 길이를 다듬어 보세요.';
    const setup = byId('setup-status');
    setup.hidden = !live || Boolean(service?.connected);
    setup.textContent = '직접 제작은 로컬 서버에서 실행합니다. 프로젝트 폴더에서 python3 prototype/serve.py --configure를 실행하고 터미널에 ElevenLabs 키를 입력하세요.';
    loadStatus.hidden = workspace.takes.length > 0;
    loadStatus.textContent = live ? '왼쪽에서 캐릭터와 장면을 입력하면 후보가 여기에 나타납니다.'
      : demoError || '예시 음성을 불러오는 중입니다.';
    byId('take-description').textContent = live && workspace.line
      ? '생성한 대사 · ' + workspace.line
      : '후보를 들어보고, 바로 승인하거나 편집할 기준을 선택하세요.';
    renderTakes();
    workspace.selected ??= workspace.takes[0];
    renderEditor();
    renderLiveControls();
  }

  function switchMode(nextMode) {
    if (nextMode === mode) return;
    stopPlayback();
    mode = nextMode;
    workspace = workspaces[mode];
    renderWorkspace();
  }

  function restoreProfile() {
    try {
      const stored = JSON.parse(localStorage.getItem(storageKey));
      if (stored && stored.voice === service.voice) {
        const clip = decodeClip(bytesFromBase64(stored.wav));
        savedProfile = draft = { ...stored, clip, listened: true };
        byId('character-name').value = stored.name;
        byId('signature').value = stored.signature;
        byId('profile-status').textContent = stored.name + ' · ' + stored.label + ' · 저장됨';
        byId('scene-status').textContent = stored.name + '의 이번 대사와 장면 설명을 입력하세요.';
      }
    } catch {
      byId('profile-status').textContent = '이전 캐릭터를 읽지 못했습니다. 새 초안을 만들어 주세요.';
    }
  }

  byId('mode-live').addEventListener('click', () => switchMode('live'));
  byId('mode-demo').addEventListener('click', () => switchMode('demo'));
  const draftButton = byId('draft-play');
  draftButton.dataset.label = '말투 초안';
  setPlayButton(draftButton, false);
  draftButton.addEventListener('click', async () => {
    const currentDraft = draft;
    if (await play(currentDraft.clip, draftButton)) {
      currentDraft.listened = true;
      renderLiveControls();
    }
  });
  byId('profile-form').addEventListener('input', () => {
    if (playing?.button === draftButton) stopPlayback();
    const status = byId('profile-status');
    if (!busy && !draftMatchesInput()) {
      status.textContent = savedProfile ? savedProfile.name + ' 캐릭터가 저장되어 있습니다. 새 초안을 만들면 바꿀 수 있어요.'
        : '이름과 대표 대사로 말투 초안을 만들어 보세요.';
    } else if (draftMatchesInput()) {
      status.textContent = draft.label + (draft === savedProfile ? ' · 저장됨' : ' · 미리 듣고 저장하세요.');
    }
    renderLiveControls();
  });
  byId('profile-form').addEventListener('submit', async (event) => {
    event.preventDefault();
    if (busy || !service?.connected) return;
    busy = 'profile';
    stopPlayback();
    renderLiveControls();
    const input = profileInput();
    const status = byId('profile-status');
    status.textContent = 'ElevenLabs에서 대표 대사를 합성하는 중입니다.';
    try {
      const result = await post('/api/profile/preview', input);
      const clip = decodeClip(bytesFromBase64(result.wav));
      draft = { ...input, ...result, clip, listened: false, voice: service.voice };
      status.textContent = draft.label + ' · ' + draft.speed.toFixed(2) + '×. 미리 듣고 저장하세요.';
    } catch (error) {
      status.textContent = error.message;
    } finally {
      busy = undefined;
      renderLiveControls();
    }
  });
  byId('save-profile').addEventListener('click', () => {
    if (!draftMatchesInput() || !draft.listened) return;
    savedProfile = draft;
    const { clip, listened, ...record } = savedProfile;
    let persistent = true;
    try {
      localStorage.setItem(storageKey, JSON.stringify(record));
    } catch {
      persistent = false;
    }
    byId('profile-status').textContent = savedProfile.name + (persistent ? ' · 이 브라우저에 저장됨' : ' · 이 페이지에서 사용 가능');
    byId('scene-status').textContent = savedProfile.name + '의 이번 대사와 장면 설명을 입력하세요.';
    renderLiveControls();
  });
  byId('scene-form').addEventListener('submit', async (event) => {
    event.preventDefault();
    if (busy || !savedProfile || !service?.connected) return;
    const status = byId('scene-status');
    const input = {
      name: savedProfile.name,
      signature: savedProfile.signature,
      line: byId('line-input').value.trim(),
      scene: byId('scene-input').value.trim(),
    };
    const key = JSON.stringify(input);
    if (generation?.key !== key || generation.results.size === 2) {
      generation = { key, results: new Map() };
    }
    const results = generation.results;
    const errors = [];
    busy = 'takes';
    renderLiveControls();
    try {
      for (const variant of [0, 1]) {
        if (results.has(variant)) continue;
        status.textContent = (variant + 1) + '번 후보를 ElevenLabs에서 합성하는 중입니다.';
        try {
          const data = await post('/api/takes', { ...input, variant });
          const clip = decodeClip(bytesFromBase64(data.wav), data.pause);
          results.set(variant, { ...data, clip, character: input.name });
        } catch (error) {
          errors.push(error.message);
          // A failed first request may indicate an invalid key or provider outage.
          if (!results.size) break;
        }
      }
      if (results.size) {
        stopPlayback();
        const nextTakes = [...results.values()].sort((a, b) => a.id.localeCompare(b.id));
        const extending = workspace.takes.some((take) => nextTakes.includes(take));
        workspace.takes = nextTakes;
        workspace.line = input.line;
        if (!extending) {
          workspace.selected = nextTakes[0];
          workspace.approved = undefined;
          workspace.revisions.clear();
        }
        renderWorkspace();
      }
      byId('generate-takes').textContent = errors.length && results.size ? '실패한 후보 다시 만들기' : '후보 두 개 만들기';
      status.textContent = errors.length
        ? (results.size ? '생성된 후보 1개를 사용할 수 있습니다. ' : '') + errors[0]
        : input.name + ' · 후보 두 개를 만들었습니다.';
    } finally {
      busy = undefined;
      renderLiveControls();
    }
  });

  async function init() {
    if (!window.studioAssets && location.protocol !== 'file:') {
      try {
        const response = await fetch('/api/status', { cache: 'no-store' });
        if (response.ok) {
          service = await response.json();
          restoreProfile();
          switchMode('live');
        }
      } catch {
        // A static host can still offer the example workflow.
      }
    }
    try {
      const manifest = await asset('demo.json');
      const loaded = await Promise.all(manifest.takes.map(async (take) => ({
        ...take, clip: await loadClip(take.file, take.pause),
        phrases: ['진짜 왔네', '안 올 줄 알았는데'],
      })));
      demoProfile = await loadClip('profile.wav');
      workspaces.demo.takes.push(...loaded);
      const profileButton = byId('profile-play');
      profileButton.replaceChildren(document.createElement('span'));
      profileButton.firstElementChild.setAttribute('aria-hidden', 'true');
      profileButton.append(' 대표 대사 듣기');
      profileButton.dataset.label = '대표 대사';
      setPlayButton(profileButton, false);
      profileButton.addEventListener('click', () => play(demoProfile, profileButton));
      profileButton.disabled = false;
      if (mode === 'demo') renderWorkspace();
    } catch (error) {
      demoError = '예시 음성을 불러오지 못했습니다. 로컬 서버로 열거나 단일 HTML 버전을 사용해 주세요.';
      if (mode === 'demo') renderWorkspace();
      console.error(error);
    }
  }

  init();
})();
