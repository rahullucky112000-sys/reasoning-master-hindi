const SUPABASE_URL='https://ppujnjgikemwvttvoelh.supabase.co';
const SUPABASE_KEY='sb_publishable_tO3tW752_U6tz6wMri8cZQ_Plm4rKut';
const categories={number:'Number Series',coding:'Coding-Decoding',blood:'Blood Relations',direction:'Direction Test',analogy:'Analogy',classification:'Classification',math:'Mathematical Reasoning',verbal:'Verbal Reasoning',logic:'Logical Reasoning',puzzle:'Puzzles',nonverbal:'Non-Verbal Reasoning',missing:'Missing Numbers'};
const labels={mix:'मिक्स टेस्ट',...categories};
const BANK_BASE=SUPABASE_URL+'/storage/v1/object/public/question-bank/';
let bankManifestPromise=null;
async function getBankManifest(){
 if(!bankManifestPromise)bankManifestPromise=fetch(BANK_BASE+'manifest.json',{cache:'force-cache'}).then(r=>{if(!r.ok)throw Error('Question bank manifest unavailable');return r.json()}).then(m=>{if(m.total_questions!==1200000||!Array.isArray(m.shards))throw Error('Question bank manifest invalid');localStorage.setItem('rm-bank-manifest',JSON.stringify(m));return m}).catch(e=>{bankManifestPromise=null;const saved=localStorage.getItem('rm-bank-manifest');if(saved){const m=JSON.parse(saved);if(m.total_questions===1200000&&Array.isArray(m.shards))return m}throw e});
 return bankManifestPromise;
}
function openQuestionCache(){
 return new Promise((resolve,reject)=>{const req=indexedDB.open('reasoning-master-hindi-bank',1);req.onupgradeneeded=()=>req.result.createObjectStore('shards',{keyPath:'path'});req.onsuccess=()=>resolve(req.result);req.onerror=()=>reject(req.error)});
}
async function getCachedShard(path){
 try{const db=await openQuestionCache();return await new Promise((resolve,reject)=>{const tx=db.transaction('shards','readonly'),req=tx.objectStore('shards').get(path);req.onsuccess=()=>resolve(req.result?.bytes||null);req.onerror=()=>reject(req.error)})}catch{return null}
}
async function cacheShard(path,bytes){
 try{const db=await openQuestionCache();await new Promise((resolve,reject)=>{const tx=db.transaction('shards','readwrite');tx.objectStore('shards').put({path,bytes,stored_at:Date.now()});tx.oncomplete=resolve;tx.onerror=()=>reject(tx.error)})}catch(e){console.warn('Offline cache unavailable',e)}
}
async function loadShardBytes(shard){
 try{const response=await fetch(BANK_BASE+shard.path,{cache:'force-cache'});if(!response.ok)throw Error('Network shard fetch failed');const bytes=await response.arrayBuffer();await cacheShard(shard.path,bytes);return bytes}
 catch(error){const cached=await getCachedShard(shard.path);if(cached)return cached;throw error}
}
function shuffled(items){const a=[...items];for(let i=a.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[a[i],a[j]]=[a[j],a[i]]}return a}
async function loadPackagedQuestions(mode,requestedCount){
 const manifest=await getBankManifest();
 const categoryName=categories[mode];
 const available=manifest.shards.filter(s=>mode==='mix'||s.category===categoryName);
 const shards=[];let capacity=0;
 for(const s of shuffled(available)){shards.push(s);capacity+=s.count;if(capacity>=requestedCount)break;}
 if(capacity<requestedCount)throw Error('चुनी गई श्रेणी में इतने सवाल उपलब्ध नहीं हैं।');
 const batches=await Promise.all(shards.map(async s=>{const bytes=await loadShardBytes(s);let rows;if(new Uint8Array(bytes,0,2)[0]===0x1f&&new Uint8Array(bytes,0,2)[1]===0x8b){if(typeof DecompressionStream==='undefined')throw Error('इस ब्राउज़र में gzip decoding उपलब्ध नहीं है');const stream=new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));rows=JSON.parse(await new Response(stream).text())}else{rows=JSON.parse(new TextDecoder().decode(bytes))}if(!Array.isArray(rows)||rows.length!==s.count)throw Error('Question shard failed validation');return rows}));
 const rows=shuffled(batches.flat()).slice(0,requestedCount);
 if(rows.length!==requestedCount)throw Error('Not enough questions in selected shards');
 return rows.map(q=>({c:q.category,q:q.question_hi,o:q.options,a:Number(q.correct_option),e:q.explanation_hi}));
}
const demo=[
{c:'Number Series',q:'श्रृंखला पूरी करो: 2, 4, 8, 16, __',o:['20','24','32','30'],a:2,e:'हर संख्या को 2 से गुणा किया गया है। 16 × 2 = 32।'},
{c:'Number Series',q:'5, 10, 15, 20, __ में अगली संख्या?',o:['22','25','30','35'],a:1,e:'हर बार 5 जोड़ा जा रहा है। अगली संख्या 25 है।'},
{c:'Number Series',q:'3, 6, 12, 24, __ में अगली संख्या?',o:['36','42','48','50'],a:2,e:'हर संख्या पिछली संख्या की दोगुनी है। 24 × 2 = 48।'},
{c:'Number Series',q:'100, 90, 80, 70, __ में अगली संख्या?',o:['65','60','50','55'],a:1,e:'हर बार 10 घट रहा है। इसलिए उत्तर 60 है।'},
{c:'Logical Reasoning',q:'एक कमरे में 4 कोने हैं। हर कोने में एक बिल्ली बैठी है। कुल कितनी बिल्लियाँ हैं?',o:['4','8','12','16'],a:0,e:'हर कोने में एक बिल्ली है, इसलिए कुल 4 बिल्लियाँ।'},
{c:'Logical Reasoning',q:'राम, श्याम से लंबा है। श्याम, मोहन से लंबा है। सबसे छोटा कौन है?',o:['राम','श्याम','मोहन','कह नहीं सकते'],a:2,e:'राम > श्याम > मोहन, इसलिए मोहन सबसे छोटा है।'},
{c:'Logical Reasoning',q:'आज सोमवार है। 3 दिन बाद कौन-सा दिन होगा?',o:['बुधवार','गुरुवार','शुक्रवार','शनिवार'],a:1,e:'मंगलवार (1), बुधवार (2), गुरुवार (3)।'},
{c:'Logical Reasoning',q:'अगर सभी गुलाब फूल हैं और कुछ फूल लाल हैं, तो क्या सभी गुलाब लाल हैं?',o:['हाँ','नहीं, निश्चित नहीं','सभी सफेद हैं','कोई गुलाब फूल नहीं'],a:1,e:'कुछ फूल लाल हैं, इससे यह साबित नहीं होता कि सभी गुलाब लाल हैं।'},
{c:'Classification',q:'इनमें से अलग कौन है?',o:['आम','केला','गाजर','सेब'],a:2,e:'गाजर सब्ज़ी है, जबकि बाकी फल हैं।'},
{c:'Analogy',q:'पुस्तक का संबंध पढ़ने से है, तो भोजन का संबंध किससे है?',o:['लिखने','खाने','चलने','सोने'],a:1,e:'पुस्तक पढ़ी जाती है और भोजन खाया जाता है।'},
{c:'Verbal Reasoning',q:'अंग्रेज़ी अक्षरों में B के बाद कौन-सा अक्षर आता है?',o:['A','C','D','E'],a:1,e:'अक्षर क्रम A, B, C, D... होता है।'},
{c:'Analogy',q:'दिन का संबंध रात से है, तो उजाले का संबंध किससे है?',o:['सूरज','अँधेरा','सुबह','गर्मी'],a:1,e:'दिन और रात विपरीत हैं, उसी तरह उजाला और अँधेरा विपरीत हैं।'},
{c:'Number Series',q:'श्रृंखला पूरी करो: 1, 4, 9, 16, __',o:['20','24','25','36'],a:2,e:'ये वर्ग संख्याएँ हैं: 1², 2², 3², 4²; अगली 5² = 25।'},
{c:'Logical Reasoning',q:'एक दर्जन में कितनी वस्तुएँ होती हैं?',o:['10','12','15','20'],a:1,e:'एक दर्जन में 12 वस्तुएँ होती हैं।'},
{c:'Analogy',q:'डॉक्टर का संबंध अस्पताल से है, तो शिक्षक का संबंध किससे है?',o:['बाज़ार','विद्यालय','थाना','बैंक'],a:1,e:'डॉक्टर अस्पताल में काम करते हैं और शिक्षक विद्यालय में।'}
];
let questions=[],answers=[],index=0,started=0,deadline=0,isTimedTest=false,timer=null,source='database',selectedMode='mix',requestedCount=10,stats=JSON.parse(localStorage.getItem('rmstats')||'{"played":0,"correct":0,"best":0}');
const $=id=>document.getElementById(id);
let authClient=null,currentAuthUser=null;
function authMessage(message){const el=$('authMessage');if(el)el.textContent=message||''}
function showAuth(){const gate=$('authGate');if(gate)gate.classList.remove('hide')}
function hideAuth(){const gate=$('authGate');if(gate)gate.classList.add('hide')}
function updateAuthControls(){
 const status=$('accountStatus'),login=$('profileLogin'),logout=$('profileLogout');
 if(status)status.textContent=!authClient?'Login सेवा उपलब्ध नहीं है।':!currentAuthUser?'आप Login नहीं हैं।':currentAuthUser.is_anonymous?'Guest के रूप में Login हैं।':('Login हैं'+(currentAuthUser.email?' · '+currentAuthUser.email:'')+'.');
 if(login)login.disabled=!authClient;
 if(logout)logout.disabled=!currentAuthUser;
}
function openProfileLogin(){
 if(!authClient){authMessage('Login सेवा लोड नहीं हुई। इंटरनेट चालू करके पेज रीफ्रेश करें।');showAuth();return}
 authMessage(currentAuthUser?'दूसरे खाते से Login करने के लिए नीचे विकल्प चुनें।':'Login करने के लिए नीचे विकल्प चुनें।');
 showAuth();
}
async function logoutProfile(){
 if(!authClient||!currentAuthUser)return;
 const button=$('profileLogout');if(button)button.disabled=true;
 try{
  const {error}=await authClient.auth.signOut();if(error)throw error;
  currentAuthUser=null;updateAuthControls();authMessage('आप Logout हो गए हैं।');showAuth();
 }catch(e){authMessage('Logout नहीं हो पाया: '+(e.message||'दोबारा कोशिश करें।'));updateAuthControls()}
}
async function initAuth(){
 try{
  if(!window.supabase?.createClient)throw Error('लॉगिन सेवा लोड नहीं हुई। इंटरनेट चालू करके पेज रीफ्रेश करें।');
  authClient=window.supabase.createClient(SUPABASE_URL,SUPABASE_KEY,{auth:{persistSession:true,autoRefreshToken:true,detectSessionInUrl:true}});
  const {data,error}=await authClient.auth.getSession();if(error)throw error;
  currentAuthUser=data.session?.user||null;updateAuthControls();
  if(currentAuthUser){hideAuth();authMessage('');await ensurePlayerProfile();syncPendingScores().catch(()=>{});}else showAuth();
  authClient.auth.onAuthStateChange(async (_event,session)=>{currentAuthUser=session?.user||null;updateAuthControls();if(currentAuthUser){hideAuth();ensurePlayerProfile().then(()=>syncPendingScores()).catch(()=>{});}else showAuth();});
 }catch(e){updateAuthControls();showAuth();authMessage(e.message||'लॉगिन सेवा उपलब्ध नहीं है।')}
}
async function continueGuest(){
 const b=$('guestLogin');b.disabled=true;authMessage('Guest खाता बनाया जा रहा है…');
 try{
  if(!authClient||!navigator.onLine){
   let localId=localStorage.getItem('rm-offline-guest-id');
   if(!localId){localId=(crypto.randomUUID?crypto.randomUUID():'offline-'+Date.now()+'-'+Math.random().toString(36).slice(2));localStorage.setItem('rm-offline-guest-id',localId)}
   currentAuthUser={id:localId,is_anonymous:true,offline:true};
   localStorage.setItem('rm-offline-guest-mode','1');
   updateAuthControls();hideAuth();authMessage('');
   return;
  }
  const {data,error}=await authClient.auth.signInAnonymously();if(error)throw error;
  currentAuthUser=data.user;localStorage.removeItem('rm-offline-guest-mode');updateAuthControls();hideAuth();authMessage('');
  await ensurePlayerProfile();
 }catch(e){authMessage('Guest लॉगिन नहीं हो पाया। '+(e.message||'इंटरनेट चालू करके दोबारा कोशिश करें।'));}
 finally{b.disabled=false}
}
async function socialLogin(provider){
 authMessage('आपको '+provider+' पर भेजा जा रहा है…');
 const {error}=await authClient.auth.signInWithOAuth({provider,options:{redirectTo:location.origin+location.pathname}});
 if(error)authMessage(error.message);
}
async function sendEmailOtp(){
 const email=$('authEmail').value.trim();if(!email){authMessage('अपना ईमेल पता लिखें।');return}
 authMessage('ईमेल पर लॉगिन लिंक भेजा जा रहा है…');
 const {error}=await authClient.auth.signInWithOtp({email,options:{emailRedirectTo:location.origin+location.pathname}});
 authMessage(error?error.message:'ईमेल भेज दिया गया है। Inbox खोलकर लॉगिन लिंक दबाएँ।');
}
async function verifyPhoneOtp(){
 const phone=$('authPhone').value.trim(),token=$('phoneOtp').value.trim();if(!/^\\d{6}$/.test(token)){authMessage('6 अंकों का OTP लिखें।');return}
 const {data,error}=await authClient.auth.verifyOtp({phone,token,type:'sms'});if(error){authMessage(error.message);return}currentAuthUser=data.user;hideAuth();authMessage('');
}
async function sendPhoneOtp(){
 const phone=$('authPhone').value.trim();if(!/^\+[1-9]\d{7,14}$/.test(phone)){authMessage('मोबाइल नंबर देश कोड के साथ लिखें, जैसे +919876543210');return}
 authMessage('मोबाइल पर OTP भेजा जा रहा है…');
 const {error}=await authClient.auth.signInWithOtp({phone});
 if(error){authMessage(error.message);return}$('phoneOtp').classList.remove('hide');$('verifyPhoneOtp').classList.remove('hide');authMessage('OTP भेज दिया गया है। SMS में आया कोड नीचे लिखें।');
}

async function rpc(name,args={}){const r=await fetch(SUPABASE_URL+'/rest/v1/rpc/'+name,{method:'POST',headers:{apikey:SUPABASE_KEY,Authorization:'Bearer '+SUPABASE_KEY,'Content-Type':'application/json'},body:JSON.stringify(args)});if(!r.ok)throw Error('Database '+r.status);return r.json()}
function refresh(){$('best').textContent=stats.best;$('played').textContent=stats.played;$('totalCorrect').textContent=stats.correct}
async function refreshCount(){try{const m=await getBankManifest();$('bankStatus').textContent='ऑनलाइन सवाल-बैंक में '+m.total_questions.toLocaleString('en-IN')+' सवाल उपलब्ध हैं। 12 श्रेणियाँ · हर श्रेणी में 1,00,000 सवाल।'}catch{try{const n=Number(await rpc('get_quiz_question_count'));$('bankStatus').textContent='डेटाबेस में '+n.toLocaleString('en-IN')+' प्रकाशित सवाल उपलब्ध हैं।'}catch{$('bankStatus').textContent='सवाल-बैंक से संपर्क नहीं हो पाया। इंटरनेट उपलब्ध होने पर दोबारा कोशिश करें।'}}}
function start(mode){
 if(!currentAuthUser){showAuth();return}
 selectedMode=mode;
 $('setupTitle').textContent=labels[mode]+' — राउंड सेट करें';
 $('questionCount').value='10';
 $('roundSetup').classList.remove('hide');
 $('roundSetup').scrollIntoView({behavior:'smooth',block:'center'});
}
async function startSelected(){
 if(!currentAuthUser){showAuth();return}
 const count=Number($('questionCount').value);
 if(!Number.isSafeInteger(count)||count<1||count>100000){alert('कृपया 1 से 1,00,000 के बीच सवालों की संख्या चुनें।');return}
 requestedCount=count;isTimedTest=$('timedMock').checked;
 $('roundSetup').classList.add('hide');$('home').classList.add('hide');$('result').classList.add('hide');$('game').classList.remove('hide');
 $('question').textContent='आपके '+count.toLocaleString('en-IN')+' सवाल लोड हो रहे हैं…';$('options').innerHTML='';$('next').classList.add('hide');questions=[];
 try{questions=await loadPackagedQuestions(selectedMode,count);source='storage'}
 catch(storageError){
  try{const rows=await rpc('get_quiz_questions',{p_category:selectedMode==='mix'?null:categories[selectedMode],p_limit:count});questions=(Array.isArray(rows)?rows:[]).map(q=>({c:q.category,q:q.question_hi,o:q.options,a:Number(q.correct_option),e:q.explanation_hi}));source='database'}
  catch{questions=[]}
 }
 if(questions.length<count&&count<=demo.length){questions=shuffled(demo.filter(q=>selectedMode==='mix'||q.c===categories[selectedMode])).slice(0,count);source='demo'}
 if(questions.length<count){$('game').classList.add('hide');$('home').classList.remove('hide');$('roundSetup').classList.remove('hide');alert('अभी इस राउंड के लिए '+count.toLocaleString('en-IN')+' सवाल लोड नहीं हो पाए। इंटरनेट जाँचकर कम संख्या चुनें।');return}
 answers=Array(questions.length).fill(null);index=0;started=Date.now();
 $('category').textContent=(examGroups.find(x=>x.id===activeExam)?.name||'BPSC')+' · '+labels[selectedMode]+(source==='demo'?' · डेमो':source==='storage'?' · ऑनलाइन बैंक':' · डेटाबेस');
 deadline=isTimedTest?Date.now()+30*60*1000:0;clearInterval(timer);timer=setInterval(updateTimer,1000);updateTimer();render()
}
function updateTimer(){const elapsed=Math.floor((Date.now()-started)/1000);if(isTimedTest){const left=Math.max(0,Math.ceil((deadline-Date.now())/1000));$('timer').textContent=fmt(left);$('timerMode').textContent='समय शेष';if(left===0&&$('game').classList.contains('hide')===false)finish(true)}else{$('timer').textContent=fmt(elapsed);$('timerMode').textContent='समय बीता'}}
function fmt(n){return String(Math.floor(n/60)).padStart(2,'0')+':'+String(n%60).padStart(2,'0')}
function render(){const q=questions[index];$('prev').disabled=index===0;$('counter').textContent='सवाल '+(index+1)+' / '+questions.length;$('score').textContent='—';$('progress').style.width=(index/questions.length*100)+'%';$('question').textContent=q.q;$('feedback').className='hide';$('next').textContent=index===questions.length-1?'रिज़ल्ट देखें 🏆':'अगला सवाल →';$('next').classList.remove('hide');$('options').innerHTML='';q.o.forEach((v,i)=>{const b=document.createElement('button');b.className='option';b.textContent=String.fromCharCode(65+i)+'. '+v;if(answers[index]!==null){b.disabled=true;if(answers[index]===i){b.style.borderColor='var(--purple)';b.style.background='#f1edff';b.style.fontWeight='800'}}b.onclick=()=>choose(i);$('options').appendChild(b)})}
function choose(n){if(answers[index]!==null)return;answers[index]=n;[...document.querySelectorAll('.option')].forEach(b=>b.disabled=true);$('next').textContent=index===questions.length-1?'रिज़ल्ट देखें 🏆':'अगला सवाल →';$('next').classList.remove('hide')}
function prevQ(){if(index>0){index--;render()}}
function nextQ(){if(index<questions.length-1){index++;render()}else finish()}
function finish(timeExpired=false){if($('game').classList.contains('hide'))return;clearInterval(timer);const elapsed=Math.floor((Date.now()-started)/1000),score=questions.reduce((s,q,i)=>s+(answers[i]===q.a?1:0),0),unanswered=answers.filter(v=>v===null).length,wrong=questions.length-score-unanswered;stats.played++;stats.correct+=score;stats.best=Math.max(stats.best,score);localStorage.setItem('rmstats',JSON.stringify(stats));refresh();
 const shareExam=examGroups.find(x=>x.id===activeExam)||examGroups[0];
 lastResultShare='मैंने Reasoning Master Hindi में '+shareExam.name+' परीक्षा के '+score+'/'+questions.length+' सवाल सही किए! ऐप पर अपना स्कोर बनाएं: https://reasoning-master-hindi.vercel.app';
 saveExamScore({score,total:questions.length,wrong,unanswered,duration:elapsed}).then(()=>loadExamBoard('weekly')).catch(e=>{$('examBoardStatus').textContent='स्कोर अभी ऑनलाइन सिंक नहीं हुआ। इंटरनेट आने पर दोबारा कोशिश होगी।';});$('game').classList.add('hide');$('result').classList.remove('hide');$('finalScore').textContent=score+'/'+questions.length+' ('+Math.round(score/questions.length*100)+'%)';$('rightCount').textContent=score+'/'+questions.length;$('wrongCount').textContent=wrong;$('unansweredCount').textContent=unanswered;$('timeTaken').textContent=fmt(elapsed);$('resultEmoji').textContent=score>=8?'🏆':score>=5?'🌟':'💪';$('resultTitle').textContent=score>=8?'कमाल कर दिया!':score>=5?'बहुत अच्छा!':'अच्छी कोशिश!';$('resultText').textContent=(timeExpired?'समय सीमा पूरी हो गई। ':'')+questions.length+' सवालों में '+score+' सही, '+wrong+' गलत और '+unanswered+' बिना जवाब वाले सवाल। नीचे पूरा हल देखें।';$('review').innerHTML='';questions.forEach((q,i)=>{const ok=answers[i]===q.a,card=document.createElement('article');card.className='panel';const h=document.createElement('b');h.textContent=(i+1)+'. '+q.q;const your=document.createElement('p');your.textContent='आपका जवाब: '+(answers[i]===null?'नहीं दिया':q.o[answers[i]])+' '+(ok?'✓':'✗');your.style.color=ok?'#087a55':'#b62d58';const correct=document.createElement('p');correct.textContent='सही जवाब: '+q.o[q.a];correct.style.fontWeight='800';const exp=document.createElement('p');exp.textContent='व्याख्या: '+q.e;exp.style.color='var(--muted)';card.append(h,your,correct,exp);$('review').appendChild(card)})}
function quit(){clearInterval(timer);showHome()}
function showHome(){clearInterval(timer);$('game').classList.add('hide');$('result').classList.add('hide');$('home').classList.remove('hide');refresh()}

const examGroups=[
 {id:'bpsc',name:'BPSC',icon:'🏛️',desc:'बिहार लोक सेवा आयोग'},
 {id:'police',name:'Police',icon:'👮',desc:'पुलिस भर्ती परीक्षाएँ'},
 {id:'nsp',name:'NSP',icon:'🎓',desc:'NSP परीक्षा समूह'},
 {id:'navodaya',name:'Navodaya',icon:'🏫',desc:'जवाहर नवोदय विद्यालय'},
 {id:'ssc',name:'SSC',icon:'📋',desc:'SSC और CGL/CHSL'},
 {id:'railway',name:'Railway',icon:'🚆',desc:'रेलवे भर्ती'},
 {id:'banking',name:'Banking',icon:'🏦',desc:'बैंकिंग परीक्षाएँ'},
 {id:'upsc',name:'UPSC',icon:'🇮🇳',desc:'संघ लोक सेवा आयोग'},
 {id:'ctet',name:'CTET / TET',icon:'📚',desc:'शिक्षक पात्रता'},
 {id:'nda',name:'NDA',icon:'🛡️',desc:'राष्ट्रीय रक्षा अकादमी'},
 {id:'army',name:'Army',icon:'🎖️',desc:'सेना भर्ती'},
 {id:'other',name:'अन्य परीक्षाएँ',icon:'🏆',desc:'अन्य प्रतियोगी परीक्षाएँ'}
];
const avatarOptions=['👦','👧','🧒','👨','👩','🧔','👴','👵','👶','🧑‍🎓','🐦','🦜','🦉','🦅','🐧','🦚','🐯','🐼','🦊','🐰'];
let activeExam=localStorage.getItem('rm-exam')||'bpsc';
let lastResultShare='',currentPeriodRank=null,currentBatch='Bronze 0',selectedQuestionBoardCount=50,selectedQuestionBoardPeriod='weekly';
function renderExamGroups(){
 const grid=$('examGrid');if(!grid)return;grid.innerHTML='';
 examGroups.forEach(x=>{const b=document.createElement('button');b.className='exam-card'+(x.id===activeExam?' active':'');b.type='button';b.innerHTML='<span style="font-size:25px">'+x.icon+'</span><b>'+x.name+'</b><small>'+x.desc+'</small>';b.onclick=()=>{activeExam=x.id;localStorage.setItem('rm-exam',activeExam);renderExamGroups();$('selectedExamTitle').textContent=x.icon+' '+x.name;$('examBoardInfo').textContent=x.name+' के लिए अलग Weekly, Monthly और Yearly रैंकिंग समूह।';loadExamBoard('weekly');};grid.appendChild(b)});
 const selected=examGroups.find(x=>x.id===activeExam)||examGroups[0];$('selectedExamTitle').textContent=selected.icon+' '+selected.name;
}
async function showExamBoard(period){await loadExamBoard(period)}
async function ensurePlayerProfile(){
 if(!authClient||!currentAuthUser)return;
 const nick=localStorage.getItem('rm-nickname')||(currentAuthUser.is_anonymous?'Guest-'+currentAuthUser.id.slice(0,4).toUpperCase():'खिलाड़ी-'+currentAuthUser.id.slice(0,4).toUpperCase());
 const avatar=localStorage.getItem('rm-avatar')||'👦';
 const {error}=await authClient.from('player_profiles').upsert({user_id:currentAuthUser.id,nickname:nick,avatar},{onConflict:'user_id'});
 if(error)throw error;
 $('profileNickname').textContent=nick;
 loadExamBoard('weekly').catch(()=>{});loadPlayerProgress().catch(()=>{});
}
async function loadPlayerProgress(){
 if(!authClient||!currentAuthUser)return;
 const {data,error}=await authClient.rpc('get_my_lifetime_progress');if(error)throw error;
 const row=Array.isArray(data)?data[0]:data;if(!row)return;
 currentBatch=row.batch_name;$('playerBatch').textContent='बैच: '+row.batch_name+' · '+Number(row.total_correct).toLocaleString('en-IN')+' सही';
}
async function savePlayerProfile(){
 const nickname=$('nicknameInput').value.trim().slice(0,24)||'खिलाड़ी',avatar=localStorage.getItem('rm-avatar')||'👦';
 localStorage.setItem('rm-nickname',nickname);
 localStorage.setItem('rm-avatar',avatar);
 $('profileNickname').textContent=nickname;
 $('chosenAvatar').textContent=avatar;
 if(!authClient||!currentAuthUser){
  $('avatarSaved').textContent='नाम और आइकन इस डिवाइस पर सेव हो गए। Login करने पर ऑनलाइन प्रोफाइल से जुड़ जाएंगे।';
  return;
 }
 try{
  const {error}=await authClient.from('player_profiles').upsert({user_id:currentAuthUser.id,nickname,avatar},{onConflict:'user_id'});
  if(error)throw error;
  $('avatarSaved').textContent='नाम और प्रोफाइल आइकन सेव हो गए।';
 }catch(error){
  $('avatarSaved').textContent='इस डिवाइस पर सेव है। ऑनलाइन सिंक नहीं हुआ: '+error.message;
 }
}
async function saveExamScore(s){
 if(!authClient||!currentAuthUser)return;
 const payload={event_id:crypto.randomUUID(),user_id:currentAuthUser.id,exam_id:activeExam,question_count:s.total,correct_count:s.score,wrong_count:s.wrong,unanswered_count:s.unanswered,duration_seconds:s.duration};
 const {error}=await authClient.from('exam_score_events').upsert(payload,{onConflict:'event_id',ignoreDuplicates:true});
 if(error){const queue=JSON.parse(localStorage.getItem('rm-pending-scores')||'[]');queue.push(payload);localStorage.setItem('rm-pending-scores',JSON.stringify(queue));throw error;}
}
async function syncPendingScores(){
 if(!authClient||!currentAuthUser||!navigator.onLine)return;
 const queue=JSON.parse(localStorage.getItem('rm-pending-scores')||'[]');if(!queue.length)return;
 const keep=[];
 for(const item of queue){const {error}=await authClient.from('exam_score_events').upsert(item,{onConflict:'event_id',ignoreDuplicates:true});if(error)keep.push(item)}
 localStorage.setItem('rm-pending-scores',JSON.stringify(keep));
}
window.addEventListener('online',()=>syncPendingScores().then(()=>loadExamBoard('weekly')).catch(()=>{}));
async function loadExamBoard(period){
 const names={weekly:'साप्ताहिक',monthly:'मासिक',yearly:'वार्षिक'},target=$('examBoardStatus');
 target.textContent=names[period]+' लीडरबोर्ड लोड हो रहा है…';
 if(!authClient||!currentAuthUser){target.textContent='लीडरबोर्ड देखने के लिए Guest या Login करें।';return}
 try{
  const {data,error}=await authClient.rpc('get_exam_leaderboard',{p_exam_id:activeExam,p_period:period,p_limit:50});if(error)throw error;
  target.innerHTML='';
  if(!data?.length){target.textContent='इस अवधि में अभी कोई स्कोर नहीं है। पहला टेस्ट आप दें!';return}
  const list=document.createElement('div');list.style.cssText='display:grid;gap:7px;margin-top:8px';
  currentPeriodRank=data.find(row=>row.user_id===currentAuthUser.id)?.rank||null;data.forEach(row=>{const item=document.createElement('div');item.style.cssText='display:flex;align-items:center;gap:9px;padding:8px;background:#f7f5ff;border-radius:11px';const rank=document.createElement('b');rank.textContent='#'+row.rank;const av=document.createElement('span');av.textContent=row.avatar;av.style.fontSize='23px';const name=document.createElement('span');name.textContent=row.nickname;name.style.flex='1';const score=document.createElement('b');score.textContent=Number(row.correct_answers).toLocaleString('en-IN')+' सही';item.append(rank,av,name,score);list.append(item)});
  target.appendChild(list);loadPlayerProgress().catch(()=>{});
 }catch(e){target.textContent='लीडरबोर्ड लोड नहीं हुआ। '+e.message}
}
async function loadQuestionBoard(period=selectedQuestionBoardPeriod){
 selectedQuestionBoardPeriod=period;
 const target=$('questionBoardStatus'),names={weekly:'साप्ताहिक',monthly:'मासिक',yearly:'वार्षिक'};
 if(!target)return;
 target.textContent=selectedQuestionBoardCount.toLocaleString('en-IN')+' सवालों का '+names[period]+' Leaderboard लोड हो रहा है…';
 document.querySelectorAll('[data-qcount]').forEach(b=>b.classList.toggle('active',Number(b.dataset.qcount)===selectedQuestionBoardCount));
 if(!authClient||!currentAuthUser){target.textContent='Leaderboard देखने के लिए Guest या Login करें।';return}
 try{
  const {data,error}=await authClient.rpc('get_question_count_leaderboard',{p_question_count:selectedQuestionBoardCount,p_period:period,p_limit:50});
  if(error)throw error;
  target.innerHTML='';
  if(!data?.length){target.textContent=selectedQuestionBoardCount.toLocaleString('en-IN')+' सवालों वाले इस '+names[period]+' राउंड का अभी कोई स्कोर नहीं है।';return}
  const own=data.find(row=>row.user_id===currentAuthUser.id);
  const note=document.createElement('p');note.className='muted';note.textContent=own?'आपकी रैंक: #'+own.rank+' · '+Number(own.correct_answers).toLocaleString('en-IN')+' सही जवाब':'आपकी रैंक इस सूची में अभी नहीं है।';target.appendChild(note);
  const list=document.createElement('div');list.style.cssText='display:grid;gap:7px;margin-top:8px';
  data.forEach(row=>{
   const item=document.createElement('div');item.style.cssText='display:flex;align-items:center;gap:9px;padding:9px;background:#f7f5ff;border-radius:11px';
   const rank=document.createElement('b');rank.textContent='#'+row.rank;
   const avatar=document.createElement('span');avatar.textContent=row.avatar;avatar.style.fontSize='22px';
   const name=document.createElement('span');name.textContent=row.nickname;name.style.flex='1';
   const score=document.createElement('b');score.textContent=Number(row.correct_answers).toLocaleString('en-IN')+' सही';
   const tests=document.createElement('small');tests.className='muted';tests.textContent=Number(row.test_count)+' राउंड';
   item.append(rank,avatar,name,score,tests);list.append(item);
  });
  target.appendChild(list);
 }catch(e){target.textContent='Question Leaderboard लोड नहीं हुआ: '+e.message}
}
document.addEventListener('click',e=>{
 const button=e.target.closest('[data-qcount]');
 if(!button)return;
 selectedQuestionBoardCount=Number(button.dataset.qcount);
 loadQuestionBoard(selectedQuestionBoardPeriod);
});
async function shareResult(){
 const msg=(lastResultShare||'Reasoning Master Hindi पर अपना स्कोर बनाएं')+' मेरा बैच: '+currentBatch+(currentPeriodRank?' · इस अवधि की रैंक: #'+currentPeriodRank:'')+'. https://reasoning-master-hindi.vercel.app';
 if(navigator.share){try{await navigator.share({text:msg})}catch(e){if(e.name!=='AbortError')alert('शेयर नहीं हो पाया।')}}
 else{try{await navigator.clipboard.writeText(msg);alert('स्कोर शेयर टेक्स्ट कॉपी हो गया।')}catch{prompt('कॉपी करके शेयर करें:',msg)}}
}
function renderAvatars(){
 const grid=$('avatarGrid');if(!grid)return;
 const saved=localStorage.getItem('rm-avatar')||'👦';
 $('chosenAvatar').textContent=saved;
 $('profileNickname').textContent=localStorage.getItem('rm-nickname')||'आपका प्रोफाइल';
 if($('nicknameInput')&&!$('nicknameInput').value)$('nicknameInput').value=localStorage.getItem('rm-nickname')||'';
 grid.innerHTML='';
 avatarOptions.forEach(a=>{const b=document.createElement('button');b.type='button';b.className='avatar-choice'+(a===saved?' active':'');b.textContent=a;b.setAttribute('aria-label','प्रोफाइल आइकन '+a);b.onclick=()=>{localStorage.setItem('rm-avatar',a);$('chosenAvatar').textContent=a;document.querySelectorAll('.avatar-choice').forEach(z=>z.classList.toggle('active',z.textContent===a));$('avatarSaved').textContent='आइकन इस डिवाइस पर सेव हो गया। नाम के साथ स्थायी सेव करने के लिए नीचे बटन दबाएँ।';if(authClient&&currentAuthUser)savePlayerProfile();};grid.appendChild(b)});
}

renderExamGroups();
renderAvatars();
refresh();refreshCount();initAuth();
let selectedRating=0,reviewFormStartedAt=0;
$('reviewForm').addEventListener('input',()=>{if(!reviewFormStartedAt)reviewFormStartedAt=Date.now()});
function getReviewToken(){
 let token=localStorage.getItem('rm-review-token');
 if(!token){token=crypto.randomUUID?crypto.randomUUID():('xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g,c=>{const r=Math.random()*16|0;return(c==='x'?r:(r&3|8)).toString(16)}));localStorage.setItem('rm-review-token',token)}
 return token;
}
function setRating(n){if(!reviewFormStartedAt)reviewFormStartedAt=Date.now();selectedRating=n;document.querySelectorAll('.rate-star').forEach(b=>b.textContent=Number(b.dataset.rating)<=n?'★':'☆')}
async function loadReviews(){
 try{
  const data=await rpc('get_app_review_summary');
  $('reviewAverage').textContent=Number(data.average||0).toFixed(1)+'/5';
  $('reviewStars').textContent='★'.repeat(Math.round(Number(data.average||0)))+'☆'.repeat(5-Math.round(Number(data.average||0)));
  $('reviewCount').textContent=(data.count||0).toLocaleString('en-IN')+' रिव्यू';
  const list=$('reviewList');list.innerHTML='';
  if(!data.reviews||!data.reviews.length){list.textContent='अभी तक कोई रिव्यू नहीं। पहले रिव्यू आप दें!';return}
  data.reviews.forEach(item=>{
   const card=document.createElement('article');card.style.cssText='border-top:1px solid var(--line);padding:11px 0';
   const head=document.createElement('div');head.style.cssText='display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap';
   const name=document.createElement('strong');name.textContent=item.reviewer_name||'गुमनाम';
   const stars=document.createElement('span');stars.textContent='★'.repeat(item.rating)+'☆'.repeat(5-item.rating);stars.style.color='#e7a400';
   const body=document.createElement('p');body.textContent=item.review||'सिर्फ रेटिंग दी';body.style.cssText='margin:5px 0 0;color:var(--muted);white-space:pre-wrap';
   head.append(name,stars);card.append(head,body);list.appendChild(card);
  });
 }catch(e){$('reviewList').textContent='रिव्यू अभी लोड नहीं हो पाए। कृपया बाद में कोशिश करें।'}
}
document.querySelectorAll('.rate-star').forEach(b=>b.addEventListener('click',()=>setRating(Number(b.dataset.rating))));
$('reviewForm').addEventListener('submit',async e=>{
 e.preventDefault();
 const msg=$('reviewMessage'),btn=$('submitReview'),review=$('reviewText').value.trim(),name=$('reviewName').value.trim()||'गुमनाम';
 if(!selectedRating){msg.textContent='कृपया 1 से 5 स्टार चुनें।';return}
 if(!review&&selectedRating<1){msg.textContent='कृपया अपनी रेटिंग दें।';return}
 btn.disabled=true;btn.textContent='भेजा जा रहा है…';msg.textContent='';
 try{
  const res=await fetch(SUPABASE_URL+'/functions/v1/submit-app-review',{method:'POST',headers:{apikey:SUPABASE_KEY,'Content-Type':'application/json'},body:JSON.stringify({client_token:getReviewToken(),reviewer_name:name,rating:selectedRating,review,submitted_at:reviewFormStartedAt,website:$('reviewWebsite').value})});
  const payload=await res.json().catch(()=>({}));
  if(!res.ok)throw Error(payload.error||(res.status===429?'आज रिव्यू भेजने की सीमा पूरी हो गई।':'रिव्यू सेव नहीं हुआ। कृपया बाद में कोशिश करें।'));
  msg.textContent=payload.message||'धन्यवाद! आपका रिव्यू जाँच के बाद दिखेगा।';$('reviewForm').reset();reviewFormStartedAt=0;setRating(0);await loadReviews();
 }catch(err){msg.textContent=err.message||'रिव्यू भेजने में समस्या आई।'}
 finally{btn.disabled=false;btn.textContent='रेटिंग और रिव्यू भेजें'}
});
