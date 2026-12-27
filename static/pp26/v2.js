// web1: click-to-load video (no request to YouTube until the reader presses play) and cover fallbacks.
(function(){
  document.querySelectorAll('[data-video] .v2-play').forEach(function(btn){
    btn.addEventListener('click',function(){
      var box=btn.closest('[data-video]'),id=box.getAttribute('data-video');
      if(!/^[A-Za-z0-9_-]{6,20}$/.test(id))return;
      var f=document.createElement('iframe');
      f.src='https://www.youtube-nocookie.com/embed/'+id+'?autoplay=1&rel=0';
      f.title=box.getAttribute('data-title')||'Video';
      f.allow='autoplay; encrypted-media; picture-in-picture; fullscreen';
      f.referrerPolicy='strict-origin-when-cross-origin';
      box.appendChild(f);btn.remove();
    });
  });
  document.querySelectorAll('.v2-covers img').forEach(function(i){
    var hide=function(){i.hidden=true};i.addEventListener('error',hide);if(i.complete&&!i.naturalWidth)hide();
  });
})();
