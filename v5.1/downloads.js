// Keep the public release links usable when native dialogs are unavailable.
const chinese = document.documentElement.lang === 'zh-Hans';
const builds = document.getElementById('builds');
if (typeof builds.showModal === 'function') {
  const chooser = document.querySelector('.get-build');
  const system = navigator.userAgentData?.platform || navigator.platform;
  const mobile = /Android|iPhone|iPad|iPod/.test(navigator.userAgent) ||
    (system === 'MacIntel' && navigator.maxTouchPoints > 1);
  const platforms = { macos: 'macOS', windows: 'Windows', linux: 'Linux' };
  const detected = mobile ? '' : /^mac/i.test(system) ? 'macos' :
    /^win/i.test(system) ? 'windows' : /linux/i.test(system) ? 'linux' : '';
  if (detected) {
    chooser.dataset.build = detected;
    chooser.querySelector('span').textContent = chinese ? '下载 ' + platforms[detected] + ' 版' : 'Download for ' + platforms[detected];
    document.querySelector('.platform-links span').textContent = chinese ? '其他平台：' : 'Other platforms:';
    document.querySelector('.platform-links [data-build="' + detected + '"]').hidden = true;
  }
  for (const link of document.querySelectorAll('[data-build]')) {
    link.setAttribute('aria-haspopup', 'dialog');
    link.addEventListener('click', event => {
      if (event.button || event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) return;
      event.preventDefault();
      link.focus({ preventScroll: true });
      builds.showModal();
      const group = document.getElementById('build-' + link.dataset.build);
      if (group) group.focus();
    });
  }
}

const tour = document.querySelector('#tour');
const tourLink = document.getElementById('tour-link');
if (typeof tour.showModal === 'function') {
  const video = tour.querySelector('video');
  let retry;
  let localVideo;
  tourLink.setAttribute('aria-haspopup', 'dialog');
  // Some static hosts stream the MP4 without length or range support. WebKit can
  // play the same small file from a Blob with a known length after that read fails.
  video.addEventListener('error', async () => {
    if (!tour.open || video.src !== tourLink.href || retry) return;
    const request = new AbortController();
    retry = request;
    try {
      const response = await fetch(tourLink.href, { signal: request.signal });
      if (!response.ok) return;
      const blob = await response.blob();
      if (!tour.open || request.signal.aborted) return;
      localVideo = URL.createObjectURL(blob);
      video.src = localVideo;
      await video.play();
    } catch {
      // The native controls remain available if playback needs a second gesture.
    }
  });
  tourLink.addEventListener('click', event => {
    if (event.button || event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) return;
    event.preventDefault();
    tourLink.focus({ preventScroll: true });
    tour.showModal();
    video.src = tourLink.href;
    video.play().catch(() => {}); // Native controls remain available when playback requires another gesture.
  });
  tour.addEventListener('close', () => {
    retry?.abort();
    retry = undefined;
    video.pause();
    video.removeAttribute('src');
    video.load();
    if (localVideo) URL.revokeObjectURL(localVideo);
    localVideo = undefined;
  });
}
