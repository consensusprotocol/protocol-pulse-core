/* Welcome page: choosing where to start marks the welcome as seen, so it is not shown again. */
(function () {
  'use strict';
  var box = document.querySelector('[data-onboarding]'); if (!box) return;
  box.addEventListener('click', function (e) {
    if (e.target.closest('a')) fetch('/api/user/onboarding-complete', {method: 'POST', keepalive: true}).catch(function () {});
  });
})();
