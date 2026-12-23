var G=__G__,pushed=false,set=[],i=0;
function $(id){return document.getElementById(id)}
var sheet=$('s'),view=$('v'),grid=$('g'),big=$('big');
function key(){return location.hash.slice(1)}
function openSheet(k,push){
  var d=G[k];if(!d)return;
  set=d.p;$('tt').innerHTML=d.title;grid.innerHTML='';
  set.forEach(function(name,j){
    var b=document.createElement('button'),s=b.style;
    b.setAttribute('aria-label','Photo '+(j+1));
    s.backgroundImage='url(img/sheet-'+k+'.webp)';
    s.backgroundSize='400% '+d.rows*100+'%';
    s.backgroundPosition=(j%4/3*100)+'% '+(d.rows>1?Math.floor(j/4)/(d.rows-1)*100:0)+'%';
    b.onclick=function(){show(j);view.showModal()};
    grid.appendChild(b);
  });
  if(!sheet.open)sheet.showModal();
  sheet.scrollTop=0;
  if(push){try{history.pushState(1,'','#'+k);pushed=true}catch(e){}}
}
function closeSheet(){
  sheet.close();
  if(pushed){pushed=false;history.back();return}
  try{history.replaceState(null,'',location.pathname+location.search)}catch(e){}
}
function show(n){
  i=(n+set.length)%set.length;
  big.src='img/'+set[i]+'.webp';
  big.alt='Photo '+(i+1);
  $('ct').textContent=(i+1)+' / '+set.length;
}
document.querySelectorAll('[data-g]').forEach(function(a){a.onclick=function(e){e.preventDefault();openSheet(a.dataset.g,true)}});
$('bk').onclick=closeSheet;
sheet.addEventListener('cancel',function(e){e.preventDefault();closeSheet()});
addEventListener('popstate',function(){if(view.open)view.close();if(sheet.open&&!G[key()]){pushed=false;sheet.close()}});
$('x').onclick=function(){view.close()};
$('pv').onclick=function(){show(i-1)};
$('nx').onclick=function(){show(i+1)};
view.onkeydown=function(e){if(e.key=='ArrowLeft')show(i-1);if(e.key=='ArrowRight')show(i+1)};
var x0;
big.ontouchstart=function(e){x0=e.touches[0].clientX};
big.ontouchend=function(e){var dx=e.changedTouches[0].clientX-x0;if(Math.abs(dx)>40)show(i+(dx<0?1:-1))};
$('lang').onclick=function(){var h=document.documentElement;h.dataset.l=h.lang=h.dataset.l=='vi'?'en':'vi'};
openSheet(key(),false);
