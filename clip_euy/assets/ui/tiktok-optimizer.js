// Client-side TikTok-Ready Video Optimizer using @ffmpeg/ffmpeg (single-thread via toBlobURL)
// Runs on localhost without COOP/COEP headers, with automatic server fallback if libx264 is unavailable.

(function () {
  const FFMPEG_ESM_URL = 'https://cdn.jsdelivr.net/npm/@ffmpeg/ffmpeg@0.12.10/dist/esm/index.js';
  const UTIL_ESM_URL = 'https://cdn.jsdelivr.net/npm/@ffmpeg/util@0.12.1/dist/esm/index.js';
  const CORE_BASE_URL = 'https://cdn.jsdelivr.net/npm/@ffmpeg/core@0.12.6/dist/esm';

  const state = {
    isLoaded: false,
    isProcessing: false,
    progress: 0,
    error: null,
  };

  let ffmpegInstance = null;
  let fetchFileFn = null;
  let toBlobURLFn = null;
  let hasLibx264Cache = null;

  function updateState(patch, onStateChange) {
    Object.assign(state, patch);
    if (typeof onStateChange === 'function') {
      onStateChange({ ...state });
    }
  }

  async function ensureLoaded(onStatus, onStateChange) {
    if (state.isLoaded && ffmpegInstance) return ffmpegInstance;

    if (typeof onStatus === 'function') onStatus('Memuat FFmpeg WASM (single-thread)...');

    const [{ FFmpeg }, { fetchFile, toBlobURL }] = await Promise.all([
      import(FFMPEG_ESM_URL),
      import(UTIL_ESM_URL),
    ]);

    fetchFileFn = fetchFile;
    toBlobURLFn = toBlobURL;

    const ffmpeg = new FFmpeg();
    const coreURL = await toBlobURLFn(`${CORE_BASE_URL}/ffmpeg-core.js`, 'text/javascript');
    const wasmURL = await toBlobURLFn(`${CORE_BASE_URL}/ffmpeg-core.wasm`, 'application/wasm');

    await ffmpeg.load({ coreURL, wasmURL });
    ffmpegInstance = ffmpeg;
    updateState({ isLoaded: true, error: null }, onStateChange);
    return ffmpeg;
  }

  async function checkLibx264Support(ffmpeg) {
    if (hasLibx264Cache !== null) return hasLibx264Cache;
    let logBuffer = '';
    const onLog = ({ message }) => {
      if (message) logBuffer += message + '\n';
    };
    ffmpeg.on('log', onLog);
    try {
      await ffmpeg.exec(['-encoders']);
      hasLibx264Cache = /\blibx264\b/.test(logBuffer);
    } catch (_) {
      hasLibx264Cache = false;
    } finally {
      if (typeof ffmpeg.off === 'function') {
        ffmpeg.off('log', onLog);
      }
    }
    return hasLibx264Cache;
  }

  async function fallbackServerOptimize(inputBlob, filename, onStatus, onProgress) {
    if (typeof onStatus === 'function') {
      onStatus('Codec libx264 WASM tidak tersedia, memakai fallback server...');
    }
    if (typeof onProgress === 'function') onProgress(25);

    const fd = new FormData();
    fd.append('file', inputBlob, filename || 'video.mp4');
    const resp = await fetch('/api/tiktok-optimize', { method: 'POST', body: fd });
    if (!resp.ok) {
      const err = await resp.json().catch(() => ({}));
      throw new Error(err.detail || 'Server TikTok optimization fallback failed');
    }
    if (typeof onProgress === 'function') onProgress(95);
    return await resp.blob();
  }

  function triggerBlobDownload(blob, filename) {
    const objectUrl = URL.createObjectURL(blob);
    try {
      const a = document.createElement('a');
      a.href = objectUrl;
      a.download = filename;
      a.style.display = 'none';
      document.body.appendChild(a);
      a.click();
      a.remove();
    } finally {
      // Delay slightly so the browser starts reading the blob before revoking
      setTimeout(() => URL.revokeObjectURL(objectUrl), 1500);
    }
  }

  async function optimize(sourceUrlOrBlob, options = {}) {
    const {
      filename = 'tiktok-ready.mp4',
      onProgress = null,
      onStatus = null,
      onStateChange = null,
    } = options;

    if (state.isProcessing) {
      throw new Error('TikTok Optimizer sedang berjalan.');
    }

    updateState({ isProcessing: true, progress: 0, error: null }, onStateChange);

    const inputName = `in_${Date.now()}.mp4`;
    const outputName = `out_${Date.now()}.mp4`;
    let ffmpeg = null;
    let progressHandler = null;
    let createdObjectUrl = null;

    try {
      if (typeof onStatus === 'function') onStatus('Mengambil video hasil export...');
      let inputBlob;
      if (sourceUrlOrBlob instanceof Blob) {
        inputBlob = sourceUrlOrBlob;
      } else {
        const res = await fetch(sourceUrlOrBlob);
        if (!res.ok) throw new Error('Gagal mengunduh video sumber untuk optimasi.');
        inputBlob = await res.blob();
      }

      ffmpeg = await ensureLoaded(onStatus, onStateChange);
      const hasX264 = await checkLibx264Support(ffmpeg);

      let outBlob;
      if (!hasX264) {
        outBlob = await fallbackServerOptimize(inputBlob, filename, onStatus, (pct) => {
          updateState({ progress: pct }, onStateChange);
          if (typeof onProgress === 'function') onProgress(pct);
        });
      } else {
        if (typeof onStatus === 'function') onStatus('Normalisasi video untuk TikTok (Anti-Blur)...');
        progressHandler = ({ progress }) => {
          const pct = Math.max(0, Math.min(100, Math.round((Number(progress) || 0) * 100)));
          updateState({ progress: pct }, onStateChange);
          if (typeof onProgress === 'function') onProgress(pct);
        };
        ffmpeg.on('progress', progressHandler);

        const inputBytes = await fetchFileFn(inputBlob);
        await ffmpeg.writeFile(inputName, inputBytes);

        const exitCode = await ffmpeg.exec([
          '-i', inputName,
          '-vf', "scale='min(1080,iw)':-2:flags=lanczos,setsar=1",
          '-c:v', 'libx264',
          '-profile:v', 'high',
          '-level', '4.2',
          '-preset', 'faster',
          '-crf', '18',
          '-maxrate', '8000k',
          '-bufsize', '16000k',
          '-pix_fmt', 'yuv420p',
          '-colorspace', 'bt709',
          '-color_primaries', 'bt709',
          '-color_trc', 'bt709',
          '-fps_mode', 'cfr',
          '-map_metadata', '-1',
          '-movflags', '+faststart',
          '-c:a', 'aac',
          '-b:a', '192k',
          '-ar', '44100',
          outputName,
        ]);

        if (exitCode !== 0) {
          throw new Error(`FFmpeg WASM keluar dengan kode ${exitCode}`);
        }

        const outData = await ffmpeg.readFile(outputName);
        outBlob = new Blob([outData.buffer], { type: 'video/mp4' });
      }

      updateState({ progress: 100 }, onStateChange);
      if (typeof onProgress === 'function') onProgress(100);
      if (typeof onStatus === 'function') onStatus('Selesai! Mengunduh video TikTok-Ready...');

      createdObjectUrl = URL.createObjectURL(outBlob);
      const a = document.createElement('a');
      a.href = createdObjectUrl;
      a.download = filename;
      a.style.display = 'none';
      document.body.appendChild(a);
      a.click();
      a.remove();

      return outBlob;
    } catch (err) {
      const msg = err && err.message ? err.message : 'Gagal mengoptimasi video untuk TikTok.';
      updateState({ error: msg }, onStateChange);
      throw err;
    } finally {
      if (ffmpeg) {
        if (progressHandler && typeof ffmpeg.off === 'function') {
          ffmpeg.off('progress', progressHandler);
        }
        try { await ffmpeg.deleteFile(inputName); } catch (_) {}
        try { await ffmpeg.deleteFile(outputName); } catch (_) {}
      }
      if (createdObjectUrl) {
        setTimeout(() => URL.revokeObjectURL(createdObjectUrl), 1500);
      }
      updateState({ isProcessing: false }, onStateChange);
    }
  }

  window.TikTokOptimizer = {
    getState: () => ({ ...state }),
    optimize,
    triggerBlobDownload,
  };
})();
