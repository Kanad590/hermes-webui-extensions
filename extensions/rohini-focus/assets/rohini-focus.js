(function () {
  if (window.__hermesRohiniFocusLoaded) return;
  window.__hermesRohiniFocusLoaded = true;

  function register() {
    if (typeof window.registerHermesSkin !== 'function') return false;
    return window.registerHermesSkin({
      name: 'Rohini Focus',
      value: 'rohini',
      label: 'Rohini Focus',
      colors: ['#A86814', '#F6F2E8', '#151412'],
      tokens: {
        '--accent': '#A86814'
      }
    });
  }

  if (!register()) {
    window.addEventListener('DOMContentLoaded', register, { once: true });
  }
})();
