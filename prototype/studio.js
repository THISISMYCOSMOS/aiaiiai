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
  const revisions = new Map();
  const waveforms = new Map();
  const buffers = new WeakMap();
  const takes = [];
  let profile;
  let selected;
  let approved;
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
    const bytes = await asset(file);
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
    if (!isComparison || byId('play-scope').value === 'full') {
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
    if (isComparison && current?.isComparison && !isStopping) {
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
    } catch (error) {
      if (request !== playbackRequest) return;
      loadStatus.hidden = false;
      loadStatus.textContent = '음성을 재생하지 못했습니다. 브라우저의 오디오 설정을 확인해 주세요.';
      console.error(error);
    }
  }

  function renderTakes() {
    for (const take of takes) {
      const card = byId('take-template').content.firstElementChild.cloneNode(true);
      const button = card.querySelector('.play');
      const canvas = card.querySelector('.wave');
      const choice = card.querySelector('.choice');
      card.querySelector('h3').textContent = take.title;
      card.querySelector('.take-name p').textContent = '쉼 ' + milliseconds(take.clip) + ' ms';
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
    const versions = [['A 원본', selected.clip], ['B 수정본', revisions.get(selected)]];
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
    approvalChoice.replaceChildren(new Option('A 원본 · ' + selected.title, 'A'));
    if (revisions.has(selected)) approvalChoice.add(new Option('B 수정본 · ' + selected.title, 'B'));
    approvalChoice.value = defaultVersion;
    approvalChoice.disabled = false;
    byId('approve').disabled = false;
  }

  function updateAdjustment() {
    const value = Number(lengthInput.value);
    byId('pause-value').value = value + ' ms';
    lengthInput.setAttribute('aria-valuetext', value + ' 밀리초');
    const compared = revisions.get(selected) ?? selected.clip;
    byId('apply').disabled = value === milliseconds(compared);
  }

  function selectTake(take) {
    if (selected === take) return;
    stopPlayback();
    selected = take;
    for (const [item, { card, choice }] of takeViews) {
      const active = item === selected;
      card.classList.toggle('selected', active);
      choice.textContent = active ? '편집 기준으로 선택됨' : '이 후보 다듬기';
      choice.setAttribute('aria-pressed', String(active));
    }
    const revision = revisions.get(take);
    const originalMs = milliseconds(take.clip);
    byId('base-label').textContent = '기준 · ' + take.title;
    byId('gap-label').textContent = '원본 쉼 ' + originalMs + ' ms';
    lengthInput.disabled = false;
    lengthInput.value = revision ? milliseconds(revision) : originalMs;
    if (!revision) {
      editStatus.textContent = '수정본을 만들면 원본과 번갈아 들을 수 있습니다.';
    } else {
      showRevision(revision);
    }
    updateAdjustment();
    renderCompare();
    renderApproval(revision ? 'B' : 'A');
  }

  function showRevision(clip) {
    editStatus.textContent = '쉼 ' + milliseconds(selected.clip) + ' → ' + milliseconds(clip)
      + ' ms. 쉼 앞뒤의 음성 샘플은 원본과 같습니다.';
  }

  byId('pause-form').addEventListener('submit', (event) => {
    event.preventDefault();
    if (!selected || byId('apply').disabled) return;
    stopPlayback();
    const revision = VoiceAudio.editPause(selected.clip, Number(lengthInput.value));
    revisions.set(selected, revision);
    renderCompare();
    renderApproval('B');
    updateAdjustment();
    showRevision(revision);
    const compareButton = compareTracks.querySelectorAll('button')[1];
    compareButton.focus({ preventScroll: true });
  });
  lengthInput.addEventListener('input', updateAdjustment);
  byId('play-scope').addEventListener('change', stopPlayback);
  byId('approve').addEventListener('click', () => {
    const version = approvalChoice.value;
    const clip = version === 'B' ? revisions.get(selected) : selected.clip;
    if (!clip) return;
    const label = selected.title + ' · ' + (version === 'B' ? 'B 수정본' : 'A 원본');
    approved = { clip, label, filename: 'haru-scene-' + selected.id + '-' + version.toLowerCase() + '.wav' };
    byId('download').disabled = false;
    exportStatus.textContent = label + ' 승인 완료. ' + duration(clip) + ' · ' + clip.sampleRate / 1000 + ' kHz';
  });
  byId('download').addEventListener('click', () => {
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

  async function init() {
    try {
      const manifest = await asset('demo.json');
      const loaded = await Promise.all(manifest.takes.map(async (take) => ({
        ...take, clip: await loadClip(take.file, take.pause),
      })));
      profile = await loadClip('profile.wav');
      takes.push(...loaded);
      renderTakes();
      const profileButton = byId('profile-play');
      profileButton.replaceChildren(document.createElement('span'));
      profileButton.firstElementChild.setAttribute('aria-hidden', 'true');
      profileButton.append(' 대표 대사 듣기');
      profileButton.dataset.label = '대표 대사';
      setPlayButton(profileButton, false);
      profileButton.addEventListener('click', () => play(profile, profileButton));
      profileButton.disabled = false;
      selectTake(takes[0]);
      loadStatus.hidden = true;
    } catch (error) {
      loadStatus.textContent = '예시 음성을 불러오지 못했습니다. 로컬 서버로 열거나 단일 HTML 버전을 사용해 주세요.';
      console.error(error);
    }
  }

  init();
})();
