const VoiceAudio = (() => {
  function decodeMonoWav(bytes) {
    const view = new DataView(bytes);
    const chunkName = (offset) => String.fromCharCode(...new Uint8Array(bytes, offset, 4));
    if (bytes.byteLength < 44 || chunkName(0) !== 'RIFF' || chunkName(8) !== 'WAVE') {
      throw new Error('올바른 WAV 파일이 아닙니다.');
    }
    let sampleRate;
    let audioChunk;
    for (let offset = 12; offset + 8 <= bytes.byteLength;) {
      const name = chunkName(offset);
      const size = view.getUint32(offset + 4, true);
      const start = offset + 8;
      if (start + size > bytes.byteLength) throw new Error('WAV 파일이 잘렸습니다.');
      if (name === 'fmt ' && size >= 16) {
        const format = view.getUint16(start, true);
        const channels = view.getUint16(start + 2, true);
        const bits = view.getUint16(start + 14, true);
        if (format !== 1 || channels !== 1 || bits !== 16) {
          throw new Error('16비트 PCM 모노 WAV가 필요합니다.');
        }
        sampleRate = view.getUint32(start + 4, true);
      }
      if (name === 'data') audioChunk = { start, size };
      offset = start + size + (size % 2);
    }
    if (!sampleRate || !audioChunk?.size || audioChunk.size % 2) {
      throw new Error('WAV의 음성 정보를 읽지 못했습니다.');
    }
    const samples = new Int16Array(audioChunk.size / 2);
    for (let index = 0; index < samples.length; index++) {
      samples[index] = view.getInt16(audioChunk.start + index * 2, true);
    }
    return { samples, sampleRate };
  }

  function encodeMonoWav({ samples, sampleRate }) {
    const bytes = new ArrayBuffer(44 + samples.length * 2);
    const view = new DataView(bytes);
    const write = (offset, value) => {
      for (const char of value) view.setUint8(offset++, char.charCodeAt(0));
    };
    write(0, 'RIFF');
    view.setUint32(4, bytes.byteLength - 8, true);
    write(8, 'WAVEfmt ');
    view.setUint32(16, 16, true);
    view.setUint16(20, 1, true);
    view.setUint16(22, 1, true);
    view.setUint32(24, sampleRate, true);
    view.setUint32(28, sampleRate * 2, true);
    view.setUint16(32, 2, true);
    view.setUint16(34, 16, true);
    write(36, 'data');
    view.setUint32(40, samples.length * 2, true);
    samples.forEach((sample, index) => view.setInt16(44 + index * 2, sample, true));
    return bytes;
  }

  function editPause(clip, lengthMs) {
    const { samples, sampleRate, pauseStart, pauseEnd } = clip;
    const newLength = Math.round(sampleRate * lengthMs / 1000);
    if (!Number.isFinite(lengthMs) || newLength < 1 || !Number.isInteger(pauseStart)
        || !Number.isInteger(pauseEnd) || pauseStart < 1 || pauseStart >= pauseEnd
        || pauseEnd >= samples.length) {
      throw new Error('편집할 쉼 구간을 확인해 주세요.');
    }
    const nextEnd = pauseStart + newLength;
    const edited = new Int16Array(nextEnd + samples.length - pauseEnd);
    edited.set(samples.subarray(0, pauseStart));
    edited.set(samples.subarray(pauseEnd), nextEnd);
    return { samples: edited, sampleRate, pauseStart, pauseEnd: nextEnd };
  }

  function correspondingSample(sample, current, next) {
    if (sample <= current.pauseStart) return sample;
    if (sample >= current.pauseEnd) return next.pauseEnd + sample - current.pauseEnd;
    const share = (sample - current.pauseStart) / (current.pauseEnd - current.pauseStart);
    return next.pauseStart + share * (next.pauseEnd - next.pauseStart);
  }

  return { decodeMonoWav, encodeMonoWav, editPause, correspondingSample };
})();
