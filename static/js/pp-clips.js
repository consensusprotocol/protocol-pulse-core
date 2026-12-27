/* Short clips: starting one stops the one before. */
document.addEventListener('click', function (e) {
  if (!e.target.closest || !e.target.closest('.sv [data-play]')) return;
  document.querySelectorAll('.sv .vframe[src*="autoplay=1"]').forEach(function (f) { f.src = f.src.replace('autoplay=1', 'autoplay=0'); });
}, true);
