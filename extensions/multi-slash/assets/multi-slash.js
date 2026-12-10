(function () {
  if (window.__hermesMultiSlashLoaded) return;
  window.__hermesMultiSlashLoaded = true;

  window._activeSlashCommandOffset = function _activeSlashCommandOffset(text) {
    if (!text || text.indexOf('\n') !== -1) return -1;
    for (let i = text.length - 1; i >= 0; i--) {
      if (text[i] === '/') {
        if (i === 0) return i;
        if (/\s/.test(text[i - 1])) {
          if (i + 1 < text.length && text[i + 1] === '~') continue;
          return i;
        }
      }
    }
    return -1;
  };
})();
