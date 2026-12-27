/* 링크 방어: 수집한 글·주소에 실행 코드(javascript: 등)가 섞여도 링크·새 창으로 열리지 않게 한다. */
(function(){
  var BAD=/^(javascript|vbscript|data):/i;
  function norm(u){return String(u==null?'':u).replace(/[\u0000-\u0020]+/g,'');}
  function ok(a){var s=norm(a.getAttribute('href'));
    if(!BAD.test(s)||/^javascript:(void\(0\))?;?$/i.test(s))return true;
    return /^data:/i.test(s)&&a.hasAttribute('download');}
  function fix(n){if(n.nodeType!==1)return;
    if((n.localName==='a'||n.localName==='area')&&!ok(n))n.removeAttribute('href');
    var l=n.querySelectorAll?n.querySelectorAll('a[href],area[href]'):[];
    for(var i=0;i<l.length;i++)if(!ok(l[i]))l[i].removeAttribute('href');}
  new MutationObserver(function(ms){ms.forEach(function(m){
    if(m.type==='attributes'){if(m.target.hasAttribute('href'))fix(m.target);}
    else m.addedNodes.forEach(fix);});})
    .observe(document.documentElement,{childList:true,subtree:true,attributes:true,attributeFilter:['href','download']});
  function stop(e){var a=e.target&&e.target.closest&&e.target.closest('a[href],area[href]');if(a&&!ok(a)){e.preventDefault();e.stopImmediatePropagation();}}
  document.addEventListener('click',stop,true);document.addEventListener('auxclick',stop,true);
  var wo=window.open;window.open=function(u){if(u&&BAD.test(norm(u)))return null;return wo.apply(window,arguments);};
})();
