// web1: Library Pulse share PREVIEW. Renders the current chart frame as a PNG inside a dialog.
// No download, upload or share call: distribution stays off until data rights are cleared (0020/0021).
(function(){
  var btn=document.getElementById('lp-preview'),dlg=document.getElementById('lp-dialog'),c=document.getElementById('race');
  if(!btn||!dlg||!c||!dlg.showModal)return;
  btn.hidden=false;
  btn.addEventListener('click',function(){
    var img=dlg.querySelector('img');img.src=c.toDataURL('image/png');
    img.alt='Share image preview: '+(document.getElementById('summary')||{}).textContent;
    dlg.showModal();
  });
  dlg.querySelector('[data-close]').addEventListener('click',function(){dlg.close()});
})();
