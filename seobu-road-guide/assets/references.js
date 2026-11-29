(() => {
  'use strict';
  let messageTimer;
  const status = document.querySelector('[data-reference-status]');
  function announce(message) {
    if (!status) return;
    status.hidden = false;
    status.textContent = message;
    clearTimeout(messageTimer);
    messageTimer = setTimeout(() => { status.hidden = true; }, 3500);
  }

  document.querySelectorAll('[data-reference-print], [data-print]').forEach(button => {
    button.addEventListener('click', () => window.print());
  });
  document.querySelectorAll('[data-reference-copy], [data-copy]').forEach(button => {
    button.addEventListener('click', async () => {
      try {
        if (!navigator.clipboard) throw new Error('Clipboard unavailable');
        await navigator.clipboard.writeText(location.href);
        announce('현재 자료의 링크를 복사했습니다.');
      } catch { announce('주소창의 현재 페이지 주소를 복사해주세요.'); }
    });
  });

  let closedBeforePrint = [];
  window.addEventListener('beforeprint', () => {
    closedBeforePrint = [...document.querySelectorAll('details:not([open])')];
    closedBeforePrint.forEach(detail => { detail.open = true; });
  });
  window.addEventListener('afterprint', () => {
    closedBeforePrint.forEach(detail => { detail.open = false; });
    closedBeforePrint = [];
  });

  const pictures = [...document.querySelectorAll('[data-reference-image]')];
  if (pictures.length && 'HTMLDialogElement' in window && 'showModal' in HTMLDialogElement.prototype) {
    const dialog = document.createElement('dialog');
    dialog.className = 'image-dialog';
    dialog.setAttribute('aria-labelledby', 'reference-image-caption');
    const toolbar = document.createElement('div');
    toolbar.className = 'dialog-toolbar';
    const caption = document.createElement('strong');
    caption.id = 'reference-image-caption';
    const close = document.createElement('button');
    close.type = 'button';
    close.textContent = '닫기 ×';
    close.setAttribute('aria-label', '확대 이미지 닫기');
    const image = document.createElement('img');
    image.className = 'dialog-image';
    image.alt = '';
    toolbar.append(caption, close);
    dialog.append(toolbar, image);
    document.body.append(dialog);
    pictures.forEach(link => {
      link.addEventListener('click', event => {
        event.preventDefault();
        const description = link.dataset.referenceCaption || '참고 이미지';
        caption.textContent = description;
        image.alt = description;
        image.src = link.dataset.referenceImage;
        dialog.showModal();
      });
    });
    close.addEventListener('click', () => dialog.close());
    dialog.addEventListener('click', event => {
      if (event.target !== dialog) return;
      const box = dialog.getBoundingClientRect();
      if (event.clientX < box.left || event.clientX > box.right || event.clientY < box.top || event.clientY > box.bottom) dialog.close();
    });
  }

  const contentsLinks = [...document.querySelectorAll('.reference-toc a[href^="#"]')];
  const sectionLinks = new Map();
  contentsLinks.forEach(link => {
    const target = document.getElementById(decodeURIComponent(link.hash.slice(1)));
    if (target) sectionLinks.set(target, link);
  });
  if ('IntersectionObserver' in window && sectionLinks.size) {
    const visible = new Set();
    const observer = new IntersectionObserver(entries => {
      entries.forEach(entry => entry.isIntersecting ? visible.add(entry.target) : visible.delete(entry.target));
      const current = [...sectionLinks.keys()].find(section => visible.has(section));
      if (!current) return;
      contentsLinks.forEach(link => link.removeAttribute('aria-current'));
      sectionLinks.get(current).setAttribute('aria-current', 'location');
    }, { rootMargin: '-110px 0px -55% 0px' });
    sectionLinks.forEach((_, section) => observer.observe(section));
  }
})();
