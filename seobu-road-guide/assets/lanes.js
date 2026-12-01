(() => {
  'use strict';
  const pending = new WeakMap();
  const status = document.querySelector('[data-lane-status]');
  let statusTimer;
  function say(message) {
    if (!status) return;
    clearTimeout(statusTimer);
    status.textContent = message;
    status.hidden = false;
    statusTimer = setTimeout(() => { status.hidden = true; }, 5000);
  }
  function clock(seconds) {
    return `${String(Math.floor(seconds / 60)).padStart(2, '0')}:${String(Math.floor(seconds % 60)).padStart(2, '0')}`;
  }
  document.querySelectorAll('[data-roadview-start]').forEach(button => {
    button.addEventListener('click', () => {
      const seconds = Number(button.dataset.roadviewStart);
      if (!Number.isFinite(seconds) || seconds < 0) return;
      const scope = button.closest('[data-lane-course]');
      const video = scope?.querySelector('video') || document.querySelector('.roadview-panel video');
      if (!video) { say('이 페이지의 거리뷰 영상을 찾을 수 없습니다. 영상·근거 상세페이지에서 확인해주세요.'); return; }
      const previous = pending.get(video);
      const request = { seconds };
      pending.set(video, request);
      const apply = () => {
        if (pending.get(video) !== request) return;
        const duration = video.duration;
        const target = Number.isFinite(duration) && duration > 0 ? Math.min(seconds, Math.max(0, duration - 0.05)) : seconds;
        try {
          video.pause();
          video.currentTime = target;
          pending.delete(video);
          video.scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth', block: 'center' });
          video.focus({ preventScroll: true });
          say(`거리뷰 ${clock(target)}로 이동했습니다. 재생 버튼으로 이어보세요.`);
        } catch { pending.delete(video); say('영상 시점으로 이동하지 못했습니다. 영상 재생 후 다시 선택해주세요.'); }
      };
      if (video.readyState >= 1) apply();
      else {
        video.addEventListener('loadedmetadata', apply, { once: true });
        video.addEventListener('error', () => {
          if (pending.get(video) === request) { pending.delete(video); say('영상을 불러오지 못했습니다. 연결 상태를 확인한 뒤 다시 선택해주세요.'); }
        }, { once: true });
        video.preload = 'metadata';
        if (!previous || video.error) video.load();
      }
    });
  });
})();
