(() => {
  'use strict';
  const course = document.body.dataset.course;
  const toast = document.querySelector('.toast');
  let toastTimer;
  function say(message) {
    toast.textContent = message;
    toast.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { toast.hidden = true; }, 3500);
  }

  const tabs = [...document.querySelectorAll('[data-step]')];
  const panels = [...document.querySelectorAll('[data-panel]')];
  const tabList = document.querySelector('.step-list');
  const narrowLayout = matchMedia('(max-width: 620px)');
  tabList.setAttribute('role', 'tablist');
  const updateOrientation = () => tabList.setAttribute('aria-orientation', narrowLayout.matches ? 'horizontal' : 'vertical');
  updateOrientation();
  narrowLayout.addEventListener('change', updateOrientation);
  function select(index, focus = false) {
    tabs.forEach((tab, n) => {
      tab.setAttribute('role', 'tab');
      tab.setAttribute('aria-selected', String(n === index));
      tab.setAttribute('aria-controls', panels[n].id);
      tab.tabIndex = n === index ? 0 : -1;
      panels[n].hidden = n !== index;
      panels[n].setAttribute('role', 'tabpanel');
      panels[n].setAttribute('aria-labelledby', tab.id);
      panels[n].tabIndex = 0;
    });
    if (focus) tabs[index].focus();
  }
  tabs.forEach((tab, n) => {
    tab.addEventListener('click', (event) => {
      event.preventDefault();
      select(n);
      history.replaceState(null, '', tab.getAttribute('href'));
    });
    tab.addEventListener('keydown', (event) => {
      let next;
      if (['ArrowDown', 'ArrowRight'].includes(event.key)) next = (n + 1) % tabs.length;
      if (['ArrowUp', 'ArrowLeft'].includes(event.key)) next = (n - 1 + tabs.length) % tabs.length;
      if (event.key === 'Home') next = 0;
      if (event.key === 'End') next = tabs.length - 1;
      if (next !== undefined) { event.preventDefault(); select(next, true); }
    });
  });
  const hashMatch = panels.findIndex(panel => '#' + panel.id === location.hash);
  select(hashMatch >= 0 ? hashMatch : 0);
  document.documentElement.classList.add('js-enabled');
  window.addEventListener('hashchange', () => {
    const match = panels.findIndex(panel => '#' + panel.id === location.hash);
    if (match >= 0) select(match);
  });

  const player = document.getElementById('education-player');
  document.querySelectorAll('[data-play]').forEach(button => {
    button.addEventListener('click', () => {
      const start = Math.max(0, Number(button.dataset.play) || 0);
      const iframe = document.createElement('iframe');
      iframe.src = `https://www.youtube-nocookie.com/embed/${player.dataset.videoId}?start=${start}&autoplay=1&rel=0`;
      iframe.title = `${course} 코스 교육영상 ${Math.floor(start / 60)}분 ${start % 60}초부터 재생`;
      iframe.allow = 'autoplay; encrypted-media; picture-in-picture; fullscreen';
      iframe.referrerPolicy = 'strict-origin-when-cross-origin';
      iframe.allowFullscreen = true;
      player.replaceChildren(iframe);
      document.querySelectorAll('.chapter-button').forEach(chapter => {
        chapter.classList.toggle('selected', chapter.dataset.play === String(start));
      });
      player.scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth', block: 'center' });
      iframe.focus({ preventScroll: true });
    });
  });

  const dialog = document.querySelector('.image-dialog');
  document.querySelectorAll('[data-image]').forEach(link => {
    link.addEventListener('click', event => {
      if (!dialog.showModal) return;
      event.preventDefault();
      const caption = link.dataset.caption || '원본 이미지';
      document.getElementById('dialog-caption').textContent = caption;
      const image = dialog.querySelector('img');
      image.src = link.dataset.image;
      image.alt = caption;
      dialog.showModal();
    });
  });
  dialog.querySelector('[data-close-dialog]').addEventListener('click', () => dialog.close());
  dialog.addEventListener('click', event => {
    if (event.target !== dialog) return;
    const bounds = dialog.getBoundingClientRect();
    if (event.clientX < bounds.left || event.clientX > bounds.right || event.clientY < bounds.top || event.clientY > bounds.bottom) dialog.close();
  });

  const checks = [...document.querySelectorAll('[data-check]')];
  const key = `seobu-guide:checklist:v1:${course}`;
  let canSave = true;
  try {
    const saved = JSON.parse(localStorage.getItem(key) || '[]');
    if (Array.isArray(saved)) checks.forEach((input, i) => { input.checked = saved.includes(i); });
  } catch { canSave = false; }
  function updateChecks(save = false) {
    const selected = checks.flatMap((input, i) => input.checked ? [i] : []);
    document.getElementById('check-count').textContent = selected.length;
    checks.forEach(input => input.closest('label').classList.toggle('checked', input.checked));
    if (save && canSave) {
      try { localStorage.setItem(key, JSON.stringify(selected)); }
      catch { canSave = false; say('체크는 가능하지만 이 브라우저에서 저장할 수 없습니다.'); }
    }
  }
  checks.forEach(input => input.addEventListener('change', () => updateChecks(true)));
  document.querySelector('.reset-checks').addEventListener('click', () => {
    checks.forEach(input => { input.checked = false; });
    updateChecks(true);
    say(`${course} 코스 체크를 초기화했습니다.`);
  });
  updateChecks();
  if (!canSave) document.querySelector('.checklist-footer .small-note').textContent = '이 브라우저에서는 체크 상태가 저장되지 않습니다.';

  document.querySelector('[data-print]').addEventListener('click', () => window.print());
  let printDetails = [];
  window.addEventListener('beforeprint', () => {
    printDetails = [...document.querySelectorAll('details')].filter(detail => !detail.open);
    printDetails.forEach(detail => { detail.open = true; });
  });
  window.addEventListener('afterprint', () => {
    printDetails.forEach(detail => { detail.open = false; });
    printDetails = [];
  });
  document.querySelector('[data-copy]').addEventListener('click', async () => {
    try {
      if (!navigator.clipboard) throw new Error('Clipboard unavailable');
      await navigator.clipboard.writeText(location.href);
      say('현재 코스 링크를 복사했습니다.');
    } catch { say('주소창의 현재 페이지 주소를 복사해주세요.'); }
  });
})();
