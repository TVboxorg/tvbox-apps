(function(){var q=document.getElementById('q');if(!q)return;var cat='*',plat='*',shown=48,STEP=48;
var main=document.querySelector('main[data-default-plat]');
if(main)plat=main.dataset.defaultPlat;
try{var qp=new URLSearchParams(location.search).get('platform');if(qp)plat=qp;}catch(e){}
var cards=[].slice.call(document.querySelectorAll('.card')),more=document.getElementById('more');
function apply(){var kw=q.value.trim().toLowerCase(),n=0,total=0;
cards.forEach(function(c){
var ok=(cat==='*'||c.dataset.cat===cat)&&(plat==='*'||(' '+(c.dataset.plat||'')+' ').indexOf(' '+plat+' ')>-1)&&(!kw||c.dataset.name.toLowerCase().indexOf(kw)>-1);
if(ok){total++;if(total<=shown){c.style.display='';n++;}else c.style.display='none';}
else c.style.display='none';
c.querySelectorAll('.ptag').forEach(function(t){t.classList.toggle('on',plat!=='*'&&t.dataset.plat===plat);});});
var e=document.querySelector('.empty');if(e)e.hidden=total>0;
if(more){more.hidden=total<=shown;
more.textContent=total>shown?more.dataset.moreLeft.replace('{n}',total-shown):more.dataset.more;}}
q.addEventListener('input',function(){shown=STEP;apply();});
document.querySelectorAll('.filters-cat button').forEach(function(b){
if(b.dataset.filter==='*')b.classList.add('on');
b.addEventListener('click',function(){cat=b.dataset.filter;shown=STEP;
document.querySelectorAll('.filters-cat button').forEach(function(x){x.classList.toggle('on',x===b);});apply();});});
document.querySelectorAll('.filters-plat button').forEach(function(b){
if(b.dataset.plat===plat)b.classList.add('on');
b.addEventListener('click',function(){plat=b.dataset.plat;shown=STEP;
document.querySelectorAll('.filters-plat button').forEach(function(x){x.classList.toggle('on',x===b);});apply();});});
if(more)more.addEventListener('click',function(){shown+=STEP;apply();});
apply();})();

/* shortcode-copy 2026-12-22: tap short address to copy */
(function(){document.querySelectorAll('.shortcode[data-copy]').forEach(function(b){var orig=b.innerHTML;
b.addEventListener('click',function(){var t=b.dataset.copy;
function done(){b.innerHTML=t.replace('https://','')+' <small>'+(b.dataset.copied||'Copied')+'</small>';setTimeout(function(){b.innerHTML=orig;},2000);}
if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(t).then(done).catch(done);}
else{var i=document.createElement('textarea');i.value=t;document.body.appendChild(i);i.select();try{document.execCommand('copy');}catch(e){}i.remove();done();}});});})();
