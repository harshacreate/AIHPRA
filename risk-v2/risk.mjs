import {predict, assess, logit} from './risk-model.mjs';
import frozen from './results.mjs';
const $ = id => document.getElementById(id);
const percent = n => (100*n).toFixed(n < .001 ? 3 : 2) + '%';
const text = (tag, value) => { const el = document.createElement(tag); el.textContent = value; return el; };
let config = frozen, selected = 0, angle = -.55, tilt = .42, hits = [], pointer = null;
const canvas = $('plot'), ctx = canvas.getContext('2d');
const labels = ['Intercept', 'Current score', '30-day change'];
function renderStats() {
  const split = config.splits.test, m = config.test_metrics.trend_model;
  for (const [value, label] of [[split.n.toLocaleString(), 'Test CVEs'],[split.positives, 'Catalog additions'],[m.tp + ' / ' + m.positives, 'Detected at threshold']]) {
    const box = document.createElement('div'); box.append(text('strong',value),text('span',label)); $('stats').append(box);
  }
  for (const [key,label] of [['raw_epss','Raw EPSS'],['calibrated_epss','Calibrated EPSS'],['trend_model','Trend model']]) {
    const m = config.test_metrics[key], row = document.createElement('tr');
    for (const v of [label, m.average_precision.toFixed(5), m.roc_auc.toFixed(3), percent(m.precision), percent(m.recall), m.fp + ' / ' + m.fn]) row.append(text('td',v));
    $('metrics').append(row);
  }
}
function project(x,y,z) {
  const a = x*Math.cos(angle)-y*Math.sin(angle), b = x*Math.sin(angle)+y*Math.cos(angle);
  const c = b*Math.cos(tilt)-z*Math.sin(tilt), d = b*Math.sin(tilt)+z*Math.cos(tilt);
  const scale = 122/(1+c*.10);
  return [canvas.width/2 + a*scale, canvas.height*.48 - d*scale, c];
}
function line(a,b,color) {
  const p=project(...a), q=project(...b);
  ctx.strokeStyle=color; ctx.beginPath(); ctx.moveTo(p[0],p[1]); ctx.lineTo(q[0],q[1]); ctx.stroke();
}
function draw() {
  ctx.clearRect(0,0,canvas.width,canvas.height); ctx.lineWidth=1;
  for(let i=-1;i<=1.01;i+=.25) {
    line([i,-1,-1],[i,1,-1],'#354760'); line([-1,i,-1],[1,i,-1],'#354760');
  }
  line([-1,-1,-1],[1,-1,-1],'#87bbff'); line([-1,-1,-1],[-1,1,-1],'#87bbff'); line([-1,-1,-1],[-1,-1,1],'#87bbff');
  ctx.font='15px system-ui'; ctx.fillStyle='#c6d8ee';
  for(const [pos,label] of [[[1.12,-1,-1],'EPSS'],[[-1,1.15,-1],'Change'],[[-1,-1,1.15],'Prediction']]) {
    const p=project(...pos);ctx.fillText(label,p[0]-15,p[1]);
  }
  if(!config)return;
  hits = config.sample.map((r,i) => {
    const x=Math.max(-1,Math.min(1,(logit(r.epss)+3)/6));
    const y=Math.max(-1,Math.min(1,(logit(r.epss)-logit(r.prior))/5));
    const z=Math.max(-1,Math.min(1,(Math.log(r.probability/(1-r.probability))+8)/4));
    const p=project(x,y,z); return {i,x:p[0],y:p[1],depth:p[2],label:r.label};
  }).sort((a,b)=>b.depth-a.depth);
  for(const p of hits) {
    ctx.beginPath();ctx.arc(p.x,p.y,p.i===selected?7:4,0,Math.PI*2);
    ctx.fillStyle=p.label?'#5ce0ad':'#87bbff';ctx.globalAlpha=p.i===selected?1:.72;ctx.fill();ctx.globalAlpha=1;
    if(p.i===selected){ctx.strokeStyle='#fff';ctx.lineWidth=2;ctx.stroke();ctx.lineWidth=1;}
  }
}
function showExample(i) {
  selected=i; const r=config.sample[i], p=predict(r.epss,r.prior,config.weights.trend_model);
  $('example').value=String(i);$('example-title').textContent=r.cve;
  $('example-info').textContent='EPSS '+percent(r.epss)+' · earlier '+percent(r.prior)+' · model '+percent(p.probability)+' · '+(r.label?'later added to KEV':'no addition in window');
  $('contributions').replaceChildren();
  Object.values(p.contributions).forEach((v,j)=>{
    const row=document.createElement('div');row.className='contribution';
    row.append(text('span',labels[j]),text('b',(v>=0?'+':'')+v.toFixed(3)));$('contributions').append(row);
  });draw();
}
function updatePriority() {
  if(!config)return;
  const val=id=>$(id).value===''?null:Number($(id).value);
  const known=$('known').value===''?null:$('known').value==='yes';
  if (known !== false) { $('score').textContent = '—'; $('decision').textContent = known ? 'Already in CISA KEV: review known exploitation. The future-addition estimate does not apply.' : 'Check CISA KEV status before using the future-addition estimate.'; return; }
  try {
    const t=config.splits.train;
    const a=assess(val('current'),val('prior'),val('exposure'),val('impact'),known,config.weights.trend_model,t.positives/t.n);
    $('score').textContent=a.priority===null?a.range.map(x=>x.toFixed(1)).join('–'):a.priority.toFixed(1);
    $('decision').textContent=a.status+' · estimated catalog addition '+percent(a.prediction.probability);
  } catch(e) {$('score').textContent='—';$('decision').textContent=e.message;}
}
function rotate(delta) { angle+=delta;draw(); }
$('left').onclick=()=>rotate(-.25);$('right').onclick=()=>rotate(.25);
$('reset').onclick=()=>{angle=-.55;tilt=.42;draw();};
canvas.addEventListener('pointerdown',e=>{pointer={x:e.clientX,y:e.clientY,start:e.clientX};canvas.setPointerCapture(e.pointerId);});
canvas.addEventListener('pointermove',e=>{
  if(!pointer)return;
  angle+=(e.clientX-pointer.x)*.008;tilt=Math.max(-.9,Math.min(.9,tilt+(e.clientY-pointer.y)*.004));
  pointer.x=e.clientX;pointer.y=e.clientY;draw();
});
canvas.addEventListener('pointerup',e=>{
  if(pointer&&Math.abs(e.clientX-pointer.start)<5&&config){
    const rect=canvas.getBoundingClientRect(), x=(e.clientX-rect.left)*canvas.width/rect.width,y=(e.clientY-rect.top)*canvas.height/rect.height;
    const near=hits.map(p=>({...p,d:Math.hypot(p.x-x,p.y-y)})).sort((a,b)=>a.d-b.d)[0];
    if(near&&near.d<20)showExample(near.i);
  }pointer=null;
});
canvas.addEventListener('pointercancel',()=>{pointer=null;});
$('example').onchange=e=>showExample(Number(e.target.value));
$('controls').addEventListener('input',updatePriority);
$('controls').addEventListener('submit',e=>e.preventDefault());
try {
  renderStats();
  config.sample.forEach((r,i)=>{const o=text('option',r.cve);o.value=String(i);$('example').append(o);});
  showExample(0);updatePriority();$('load-status').textContent='Frozen study loaded · May 2024 test snapshot';
} catch(e) {$('load-status').textContent='Unable to load the study. Serve this directory over HTTP and try again.';}
