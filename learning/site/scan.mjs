import {paths, methods, coordinates, xyzText} from "./geometry.mjs";
import {moleculeView} from "./workbench/molecule.mjs";
import {drawSeries, palette} from "./scan-plot.mjs";

const en = document.documentElement.lang==="en";
const t = (zh,eng)=>en?eng:zh;
const $=id=>document.getElementById(id);
const field = key=>$("scan-"+key);
const status=field("status"),form=field("settings"),index=field("index"),output=field("output");
const src=document.querySelector(".series").dataset.revision;
const view=moleculeView(field("geometry"),()=>{},()=>1);
view.setMode("rotate");
const descriptions={
  water:t("只改变 H–O–H 夹角，两条 O–H 键固定在 0.9572 Å。","Vary the H–O–H angle with both O–H bonds fixed at 0.9572 Å."),
  hydrogen:t("两核沿 x 轴对称移动，输入单位为 bohr。","Move both nuclei symmetrically along x. Distances are in bohr."),
  umbrella:t("改变 N 相对三个 H 所在平面的有符号高度。三条 N–H 键均固定在 1.012 Å。","Vary the signed height of N above the H plane. All three N–H bonds stay at 1.012 Å."),
};
const hints={
  water:t("先找最低点，再缩小角度范围重新扫描。O–H 键长被固定，因而这里得到的是约束下的弯曲势能剖面。","Locate the lowest sample, then narrow the angular range and repeat. Fixed O–H lengths give a constrained bending profile."),
  hydrogen:t("比较 RHF 和 MP2 的最低点。两条曲线的零点分别平移过，请从表格读取绝对总能量。解离实验还可加入这个基组内的 FCI 参考。","Compare the RHF and MP2 minima. Use the table for absolute energies. The dissociation lab also includes FCI in this basis."),
  umbrella:t("氨分子在 h 和 −h 处互为镜像，能量应该相同。h = 0 是平面构型。它与采样谷底的能量差只代表固定 N–H 键长下的反转剖面。","The geometries at h and −h are mirror images and should have equal energies. The h = 0 structure is planar. The difference from the sampled minimum applies only to this fixed N–H path."),
};
const selection = () => [field("method").value,field("compare").value].filter(Boolean);
let path, grid=[], orders=[], finished=false, worker, busy=false, ready=false, timeout, pending, serial=0;
function setStatus(text,error=false) {status.textContent=text;status.dataset.error=String(error);}
function selectGrid() {
  const spec=paths[path], start=field("start"), end=field("end");
  for(const input of [start,end]){
    input.min=spec.lo;input.max=spec.hi;input.step="any";
  }
  start.value=spec.start;end.value=spec.end;
  $("start-label").textContent=t("起点","Start")+" / "+spec.unit;
  $("end-label").textContent=t("终点","End")+" / "+spec.unit;
  $("path-note").textContent=descriptions[path]+"  ["+spec.lo+", "+spec.hi+"] "+spec.unit;
  field("hint").textContent=hints[path];
  $("mol-name").textContent=spec.formula+" · "+spec.axis;
  view.reset();
  view.studyPose(-.23,1.7);
}
function setup(reset=false){
  if (busy)return;
  if(path!==field("path").value){
    path=field("path").value;
    selectGrid();
  }
  finished=false;output.hidden=true;
  const primary=field("method").value;
  for(const option of field("compare").options)option.disabled=option.value===primary;
  if(field("compare").value===primary)field("compare").value="";
  orders=selection();
  const n=Number(field("count").value);
  field("work").textContent=n+" × "+orders.length+" = "+n*orders.length+t(" 次单点"," single points");
  try {
    grid=coordinates(path,field("start").valueAsNumber,field("end").valueAsNumber,n);
    if(grid.some((row,i)=>i&&row.q<=grid[i-1].q))throw new RangeError();
  } catch {
    grid=[];index.disabled=field("run").disabled=$("save-one").disabled=true;
    $("inspect-one").hidden=true;
    field("selected").textContent="—";$("mol-value").textContent="—";
    view.set(null);
    setStatus(t("请检查范围，起点必须小于终点，并留出足够的采样间隔。","Check the bounds. Start must be less than end, with distinct sample points."),true);
    return;
  }
  index.disabled=field("run").disabled=$("save-one").disabled=false;
  $("inspect-one").hidden=false;
  index.max=n-1;index.value=(n-1)/2;
  if(reset)setStatus(t("设置已更新，请运行新的扫描。","Settings changed. Run a new scan."));
  preview();
}
function preview(){
  const i=Number(index.value), point=grid[i];
  if(!point)return;
  view.set(point);
  $("mol-value").textContent=point.q+" "+paths[path].unit;
  field("selected").textContent=(i+1)+" / "+grid.length;
  index.setAttribute("aria-valuetext",$("mol-value").textContent);
  const params=new URLSearchParams({sample:"scan",path,q:point.q,method:orders[0],lang:en?"en":"zh"});
  $("inspect-one").href="workbench/index.html?"+params.toString();
  if(finished){
    drawSeries(field("plot"),grid,i);
    for(const row of field("table").tBodies[0].rows)row.setAttribute("aria-current",String(row.sectionRowIndex===i));
  }
}
function lock(value) {
  busy=value;
  field("inputs").disabled=field("run").disabled=busy;
  field("stop").hidden=field("progress").hidden=!busy;
}
function abort(reason,failed=true) {
  clearTimeout(timeout);
  worker?.terminate();worker=undefined;ready=false;pending=undefined;
  finished=false;output.hidden=true;
  for(const p of grid){delete p.energies;delete p.relative;}
  lock(false);setStatus(reason,failed);
}
function arm(ms) {
  clearTimeout(timeout);
  timeout=setTimeout(()=>abort(t("超时。本次未完成的曲线已清除，可减少点数重试。","Timed out. Incomplete curves discarded. Try fewer points.")),ms);
}
function sendNext(){
  const i=grid.findIndex(row=>row.energies.length<orders.length);
  if(i<0){complete();return;}
  const row=grid[i],m=row.energies.length,method=orders[m];
  const n=i*orders.length+m,total=grid.length*orders.length;
  index.value=i;preview();
  field("progress").value=n/total;
  setStatus(methods[method]+" · "+(n+1)+" / "+total+" · "+row.q+" "+paths[path].unit);
  pending={i,id:++serial};
  arm(60000);
  worker.postMessage({id:serial,type:"run",job:{numbers:row.numbers, coordinates:row.coordinates,
    method,basis:"sto-3g",charge:0,multiplicity:1,grid:3,withForces:false,optimize:false,integralScratch:false}});
}
function begin(){
  if(busy || !grid.length)return;
  lock(true);output.hidden=true;finished=false;
  for(const point of grid)point.energies=[];
  if(ready){sendNext();return;}
  setStatus(t("准备计算引擎…","Preparing the engine…"));
  field("progress").removeAttribute("value");
  arm(120000);
  try {
    const current=worker=new Worker("workbench/worker.mjs?threads=0",{type:"module"});
    current.onerror=event=>{if(current===worker)abort(event.message||t("计算引擎无法启动。","Engine failed to start."));};
    current.onmessage=({data})=>{
      if(current!==worker||!busy)return;
      if(data.type==="startup"){
        arm(120000);
        if(data.stage==="download"&&data.total){
          field("progress").value=data.bytes/data.total;
          setStatus(t("下载与校验 ","Downloading and checking ")+Math.floor(field("progress").value*100)+"%");
        }
      } else if(data.type==="ready"){ready=true;sendNext();}
      else if(data.type==="startup-error"){abort(data.message);}
      else if(data.id===pending?.id && data.type==="error")abort(t("计算未完成。","Calculation stopped. ")+data.message);
      else if(pending && data.id===pending.id && data.type==="result"){
        if(!Number.isFinite(data.result?.energy)){abort(t("无有效能量。","Invalid energy."));return;}
        grid[pending.i].energies.push(data.result.energy);
        sendNext();
      }
    };
  } catch(e) {abort(e.message);}
}
function node(tag,content) {const el=document.createElement(tag);el.textContent=content;return el;}
function complete(){
  clearTimeout(timeout);pending=undefined;
  const minima=orders.map((_,m)=>Math.min(...grid.map(row=>row.energies[m])));
  // CODATA Hartree to molar kJ. Reference each trace independently.
  for(const row of grid)row.relative=row.energies.map((e,j)=>(e-minima[j])*2625.499639);
  const picks=orders.map((_,m)=>grid.filter(r=>Math.abs(r.energies[m]-minima[m])<1e-9));
  const spec=paths[path];
  const summary=field("minima");summary.replaceChildren();
  orders.forEach((method,m)=>{
    const best=picks[m],values=best.map(r=>r.q).join(" / ");
    const boundary=best.includes(grid[0])||best.includes(grid.at(-1));
    const label=node("span",(m?"▲ ":"● ")+methods[method]+t(" 最低点 "," minimum ")+values+" "+spec.unit+
      (boundary?t("（含端点）"," (boundary)"):""));
    label.style.color=palette[m];summary.append(label);
  });
  field("axis").textContent=spec.axis+" / "+spec.unit;
  const table=field("table");table.replaceChildren();
  const head=table.createTHead().insertRow();
  head.append(node("th",spec.axis+" / "+spec.unit));
  orders.forEach(name=>head.append(node("th",methods[name]+" / Eₕ"),node("th","ΔE / kJ mol⁻¹")));
  const body=table.createTBody();
  grid.forEach((point,i)=>{
    const row=body.insertRow(),button=node("button",point.q);
    button.type="button";button.onclick=()=>{index.value=i;preview();field("geometry").scrollIntoView({block:"center"});};
    row.insertCell().append(button);
    point.energies.forEach((e,j)=>{
      row.insertCell().textContent=e.toFixed(10);
      row.insertCell().textContent=point.relative[j].toFixed(5);
    });
  });
  lock(false);finished=true;output.hidden=false;
  index.value=grid.indexOf(picks[0][0]);preview();
  setStatus((grid.length*orders.length)+t(" 次单点已完成。"," single points finished."));
}
function save(text,name,mime){
  const link=document.createElement("a");
  link.href=URL.createObjectURL(new Blob([text],{type:mime}));
  link.download="generativeqc-"+name;link.click();setTimeout(()=>URL.revokeObjectURL(link.href),5000);
}
const xyz=point=>xyzText(point,[path,paths[path].axis,point.q,paths[path].unit,"XYZ in Angstrom"].join(" "));
$("save-one").onclick=()=>{if(grid.length)save(xyz(grid[Number(index.value)]),path+"-"+grid[Number(index.value)].q+".xyz","chemical/x-xyz");};
$("save-frames").onclick=()=>{if(finished)save(grid.map(xyz).join(""),path+"-trajectory.xyz","chemical/x-xyz");};
$("save-scan").onclick=()=>{
  if(!finished)return;
  const columns=["revision","path","coordinate","unit","basis","method","charge","multiplicity","grid","energy_eh","relative_kj_per_mol"];
  const rows=grid.flatMap(row=>orders.map((method,m)=>[src,path,row.q,paths[path].unit,"STO-3G",method,0,1,method==="pbe-rks"?3:"",row.energies[m],row.relative[m]]));
  save([columns,...rows].map(row=>row.join(",")).join("\n")+"\n",path+".csv","text/csv;charset=utf-8");
};
field("inputs").addEventListener("input",()=>setup(true));
form.onsubmit=e=>{e.preventDefault();begin();};
field("stop").onclick=()=>abort(t("已停止。未完成的点不会作为完整曲线导出。","Stopped. Incomplete results cannot be exported."),false);
index.oninput=preview;
let narrow=false;
new ResizeObserver(()=>{const next=field("plot").clientWidth<500;if(finished&&next!==narrow){narrow=next;preview();}}).observe(field("plot"));
window.addEventListener("pagehide",()=>{if(busy)abort(t("计算已停止。","Calculation stopped."),false);worker?.terminate();worker=undefined;ready=false;});
const requested=new URL(location.href).searchParams.get("path");
if(Object.hasOwn(paths,requested))field("path").value=requested;
setup();
