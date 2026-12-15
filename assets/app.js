(function(){var q=document.getElementById('q');if(!q)return;var cat='全部';
function apply(){var kw=q.value.trim().toLowerCase(),n=0;
document.querySelectorAll('.card').forEach(function(c){
var ok=(cat==='全部'||c.dataset.cat===cat)&&(!kw||c.dataset.name.indexOf(kw)>-1);
c.style.display=ok?'':'none';if(ok)n++;});
var e=document.querySelector('.empty');if(e)e.hidden=n>0;}
q.addEventListener('input',apply);
document.querySelectorAll('.filters button').forEach(function(b){
if(b.dataset.filter==='全部')b.classList.add('on');
b.addEventListener('click',function(){cat=b.dataset.filter;
document.querySelectorAll('.filters button').forEach(function(x){x.classList.toggle('on',x===b);});apply();});});})();
