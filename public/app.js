const $=id=>document.getElementById(id);
const text=$('src'),lang=$('lang'),out=$('out');
const groups=[
 [['অ','Bengali + English','Ami ajke office jabo na.'],['अ','Hindi + English','Kal meeting cancel ho gayi thi.'],['অ','All three languages','Kal mera exam ache.']],
 [['অ','Bengali + English','Tumi ki homework complete korecho?'],['अ','Hindi + English','Mujhe help chahiye.'],['অ','Bengali + English','আজ আমার meeting আছে।']],
 [['अ','Hindi + English','आज शाम meeting है, please bring the report.'],['অ','Bengali + English','Bhai please amake help koro.'],['অ','Bengali + English','Please send the report আগামীকাল।']]
];
const scripts=[
 ['Hindi',/[\u0904-\u0939\u0958-\u0961\u0972-\u097f]|\b(hogi|thi|mera|meri|mujhe|kya|hai|hain|nahi|chahiye|kaam|bhejo|gayi|karo|hoga|kaise|tum|bahut|ghar|main|hoon|madad|jaunga|namaste|shukriya|theek|kahan|baje|hu|ho)\b/i],
 ['Bengali',/[\u0980-\u09ff]|\b(ami|amar|achi|achhi|acho|tomar|kemon|tumi|korcho|jabo|bhalo|valo|amake|koro|korecho|ache|achhe|hobe|dorkar|pathao|kothay|ajke|kalke|kokhon|kobe|bari|tui+|ch?inb[ieay]+|bujh?b[ie]|dekhb[ie]|ash?b[ie]|jab[ie])\b/i],
 ['English',/\b(meeting|hel+o+|hi|please|report|send|today|tomorrow|file|exam|help|school|project|home|work|class|can|we|is|was|going|are|you|call|have|the|your|my|starts|thank|thanks|for|good|i|help|deadline|at|how|where|what|need|office|homework|complete|finished|college|university|library|book|market|check|water|sorry|busy|confused|tired|free|bring|cancel|message|later|email|friend|bank|park|hospital|morning|night|link|address|photo|assignment|presentation|interview|lecture|match|workshop|appointment|hey|love|english|actually)\b/i]
];
let current=null,group=0,busy=false,timer;
function toast(message){$('toast').textContent=message;clearTimeout(timer);timer=setTimeout(()=>$('toast').textContent='',2800)}
function read(k){try{return JSON.parse(localStorage.getItem('scratch-switch-'+k))||[]}catch{return []}}
function write(k,list){try{localStorage.setItem('scratch-switch-'+k,JSON.stringify(list))}catch{toast('Browser storage unavailable')}}
function el(tag,label){const e=document.createElement(tag);e.textContent=label;return e}
function icon(name){let i=document.createElement('i');i.dataset.lucide=name;return i}
function samples(){
 $('examples').replaceChildren();
 for(const [letter,label,s] of groups[group]){
  const b=el('button',''),row=el('div',''),badge=el('span',letter);
  b.className='example';row.className='row';badge.className='badge';
  row.append(badge,el('span',label),icon('arrow-up-right'));b.append(row,el('span',s));
  b.onclick=()=>{text.value=s;lang.value='English';reset();text.focus();text.scrollIntoView({block:'nearest'})};
  $('examples').append(b)
 }
 lucide.createIcons();
}
function saved(x){return x&&read('saved').some(v=>v.id===x.id)}
function isPartial(x){return /Ambiguous|Outside coverage|Word hints/.test(x.model)}
function actions(){
 $('copy').disabled=!current; $('save').disabled=!current||isPartial(current);
 $('save').classList.toggle('on',!!saved(current));
 $('save').setAttribute('aria-label',saved(current)?'Remove bookmark':'Save translation');
}
function reset(){
 current=null;out.textContent='';out.classList.remove('uncertain');$('notice').textContent='';$('engine').textContent='';
 $('count').textContent=text.value.length+' / 500';$('clear').hidden=!text.value;
 const labels=scripts.filter(([,r])=>r.test(text.value)).map(([n])=>n);
 if(!labels.includes('Bengali')&&!labels.includes('Hindi')&&/\b(kal|aaj)\b/i.test(text.value))labels.unshift('Bengali or Hindi');
 $('tags').replaceChildren(...labels.map(n=>el('span',n)));
 actions()
}
function display(x){
 current=x;out.textContent=x.output;out.classList.toggle('uncertain',Boolean(x.note));
 $('engine').textContent=x.model||'';
 const missing=(x.input.match(/https?:\/\/\S+|[\d]+(?:[.:]\d+)*|@[a-z0-9_]+/gi)||[]).filter(token=>!x.output.includes(token));
 $('notice').textContent=[x.note,missing.length?'Check these details: '+missing.join(', '):''].filter(Boolean).join(' ');
 actions()
}
async function run(){
 if(busy)return;
 if(!text.value.trim()){text.focus();toast('Enter a message first');return}
 busy=true;reset();
 const controls=[text,lang,$('clear'),$('paste'),$('shuffle'),...document.querySelectorAll('.example'),$('go')];
 controls.forEach(b=>b.disabled=true);
 const input=text.value.trim(),target=lang.value;
 out.textContent='Translating…';
 try{
  const response=await fetch('/translate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text:input,target})});
  const data=await response.json();
  if(!response.ok)throw Error(data.error);
  const x={input,target,output:data.output,model:data.model,note:data.note,id:Date.now()};
  display(x);if(!isPartial(x))write('history',[x,...read('history')].slice(0,50));route()
 }catch(e){out.textContent=e.message||'Unable to translate. Please try again.'}
 finally{busy=false;controls.forEach(b=>b.disabled=false)}
}
function toggle(x){
 if(!x)return;
 const list=read('saved'),remove=saved(x);
 write('saved',remove?list.filter(v=>v.id!==x.id):[x,...list]);actions();route();
 toast(remove?'Removed from saved':'Translation saved')
}
function route(){
 const key=['#history','#saved'].includes(location.hash)?location.hash.slice(1):'translate';
 document.querySelectorAll('nav a').forEach(a=>a.classList.toggle('active',a.hash==='#'+key));
 $('translator').hidden=key!=='translate';$('library').hidden=key==='translate';
 if(key==='translate')return;
 const list=read(key);
 $('heading').textContent=key==='history'?'Translation history':'Saved translations';
 $('removeAll').hidden=key!=='history'||!list.length;
 $('items').replaceChildren();
 if(!list.length)$('items').append(el('article',key==='history'?'Your recent translations will appear here.':'Bookmark a translation to keep it here.'));
 for(const x of list){
  const entry=el('article',''),row=el('div',''),open=el('button','Open'),mark=el('button',saved(x)?'Unsave':'Save');
  row.className='row';mark.onclick=()=>toggle(x);
  open.onclick=()=>{if(busy)return toast('Please wait for the current translation');text.value=x.input;const supported=[...lang.options].some(o=>o.value===x.target);lang.value=supported?x.target:'English';reset();if(supported)display(x);else toast('Previous language unavailable. Choose a new target.');location.hash='translate'};
  const buttons=el('div','');buttons.className='row';buttons.append(mark,open);
  row.append(el('small',x.target+' · '+new Date(x.id).toLocaleString()),buttons);
  entry.append(row,el('p',x.input),el('p',x.output));$('items').append(entry)
 }
}
$('removeAll').onclick=()=>{if(confirm('Clear translation history? Saved translations will stay.')){write('history',[]);route()}};
$('paste').onclick=async()=>{try{const value=await navigator.clipboard.readText();if(!busy){text.value=value.slice(0,500);reset();if(value.length>500)toast('Pasted the first 500 characters')}}catch{text.focus();toast('Use Ctrl+V or ⌘V to paste')}};
$('copy').onclick=async()=>{try{await navigator.clipboard.writeText(current.output);toast('Copied')}catch{toast('Select the result to copy it')}};
$('save').onclick=()=>toggle(current);
$('modelInfo').onclick=$('about').onclick=()=>$('info').showModal();
$('close').onclick=()=>$('info').close();
$('shuffle').onclick=()=>{group=(group+1)%groups.length;samples()};
$('clear').onclick=()=>{text.value='';reset();text.focus()};
text.oninput=lang.onchange=reset;text.onkeydown=e=>{if((e.ctrlKey||e.metaKey)&&e.key==='Enter')run()};
$('go').onclick=run;window.onhashchange=route;
samples();reset();route();
