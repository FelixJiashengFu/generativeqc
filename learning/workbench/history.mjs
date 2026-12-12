// Tab-local notebook. Keep only small structured observables, never wavefunction
// arrays, raw logs, user input files, or solver state. Reloading clears it.
const rows = [];
const $ = id => document.getElementById(id);
const node = (tag, text) => { const el=document.createElement(tag);el.textContent=text;return el; };
const t = (zh,en)=>document.documentElement.lang==="en"?en:zh;
const tray = document.createElement("details");
tray.id="study-history";tray.hidden=true;
document.querySelector(".output").append(tray);
let serial=0;

function save() {
  const payload={revision:$("tutorial").dataset.revision, units:{
    coordinates:"angstrom",energy:"hartree",maxAtomicForce:"hartree/bohr",frequencies:"cm^-1"
  },jobs:rows};
  const a=document.createElement("a");
  a.href=URL.createObjectURL(new Blob([JSON.stringify(payload,null,2)],{type:"application/json"}));
  a.download="generativeqc-calculations.json";
  a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000);
}
function render(){
  tray.hidden=rows.length===0;
  const head=node("summary",t("本页计算记录","Recent calculations")+" · "+rows.length);
  const tools=node("div","");
  const saveBtn=node("button",t("导出记录 JSON","Save history JSON"));
  saveBtn.id="save-study-history";saveBtn.type="button";saveBtn.onclick=save;
  const clear=node("button",t("清空记录","Clear history"));
  clear.type="button";clear.onclick=()=>{rows.length=0;render();};
  tools.append(saveBtn,clear);
  const caption=node("p",t("仅保留本页最近 24 次成功计算，刷新即清空。不同体系、方法或基组的总能量不能直接相减来求反应能。","The last 24 successful runs stay in this tab until reload. Total energies from different systems, methods or bases cannot be subtracted directly to infer reaction energies."));
  const wrap=node("div","");wrap.className="summary-table";wrap.tabIndex=0;
  const table=document.createElement("table");
  const labels=["#",t("原子数","Atoms"),t("自旋多重度","Multiplicity"),t("方法","Method"),t("基组","Basis"),"E / Eₕ",t("最大原子力 / a.u.","Max |F| / a.u.")];
  const tr=table.createTHead().insertRow();
  labels.forEach(text=>tr.append(node("th",text)));
  const body=table.createTBody();
  for(const item of [...rows].reverse()){
    const row=body.insertRow();
    for(const val of [item.id,item.numbers.length,item.multiplicity,item.method.toUpperCase()+(item.optimized?" · opt":""),item.basis??"—",
          item.energy.toFixed(10),item.maxAtomicForce?.toExponential(4)??"—"]) row.insertCell().textContent=val;
  }
  wrap.append(table);
  tray.replaceChildren(head,caption,wrap,tools);
}
export function recordLesson(job,result) {
  let maximum=null;
  if(result.forces) {
    maximum=0;
    for(let i=0;i<result.forces.length;i+=3)maximum=Math.max(maximum,Math.hypot(...result.forces.slice(i,i+3)));
  }
  if(rows.length>=24)rows.shift();
  rows.push({id:++serial,method:result.method,basis:result.basis,charge:job.charge,
    multiplicity:job.multiplicity,grid:job.grid,auxiliaryBasis:job.auxiliaryBasis,scfDensityFitting:job.scfDensityFitting,
    solverOptions:job.solverOptions,optimized:Boolean(result.optimized),numbers:[...job.numbers],
    initial:[...job.coordinates],coordinates:[...result.coordinates],energy:result.energy,
    maxAtomicForce:maximum, frequencies:result.vibrations?.modes?.map(mode=>mode.frequencyCm1),
    stationary:result.vibrations?.stationary, vibrationError:result.vibrationError});
  render();
}
new MutationObserver(render).observe(document.documentElement,{attributes:true,attributeFilter:["lang"]});
