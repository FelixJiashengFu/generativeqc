"use strict";
(() => {
  const $ = id => document.getElementById(id);
  const {rows, wells} = JSON.parse($("model").textContent);
  const en = document.documentElement.lang === "en";
  const t = (a,b) => en ? b : a;
  const slider = $("compare-distance");
  const lambda = $("mix");
  const svg = $("comparison-curve");
  const zoom = $("well-zoom");
  const colors = ["#096fa1","#c05324","#006b56"];
  const names = ["RHF","MP2","FCI"];
  const signed = (x, digits=7) => (x>0?"+":"") + x.toFixed(digits);
  const modes = document.querySelectorAll("[data-mode]");
  const url = new URL(location.href);
  const initial = Math.round(Number(url.searchParams.get("r"))*100);
  const scale = url.searchParams.get("mix");
  if (initial >= 60 && initial <= 800) slider.value = initial;
  if (scale !== null && /^([0-9]{1,2}|100)$/.test(scale)) lambda.value = scale;
  let mode = ["force","difference"].includes(url.searchParams.get("mode")) ? url.searchParams.get("mode") : "energy";
  let W, H, x, y, marks, line, mapBack;
  const series = row => {
    if (mode === "force") return row.slice(4,7);
    if (mode === "difference") return row.slice(1,4).map(v=>1000*(v-row[3]));
    return row.slice(1,4);
  };
  function draw(tag,attrs,text) {
    const n = document.createElementNS(svg.namespaceURI,tag);
    for (const [k,v] of Object.entries(attrs)) n.setAttribute(k,v);
    if(text!=null) n.textContent = text;
    svg.append(n);
    return n;
  }
  function plot() {
    const narrow = svg.clientWidth < 510;
    W = narrow ? 380 : 680;
    H = narrow ? 312 : 348;
    const left=narrow?66:72, right=W-22, bottom=H-54, top=15;
    const lo=zoom.checked ? 100 : 60, hi=zoom.checked ? 190 : 800;
    const idx=Number(slider.value);
    slider.min=lo; slider.max=hi;
    slider.value = idx>=lo && idx<=hi ? idx : 140;
    $("xmin").textContent=(lo/100).toFixed(2);
    $("xmax").textContent=(hi/100).toFixed(2);
    const part = rows.slice(lo-60,hi-59);
    const vals = part.flatMap(series);
    const min=Math.min(...vals), max=Math.max(...vals);
    const delta=(max-min)/5;
    const power=10**Math.floor(Math.log10(delta));
    const step=[1,1.5,2,2.5,3,4,5,6,8,10].find(i=>i*power>=delta)*power;
    const floor = Math.floor((min-0.025*delta)/step)*step;
    const ceil = Math.ceil((max+0.025*delta)/step)*step;
    x = r => left+(100*r-lo)*(right-left)/(hi-lo);
    y = v => bottom-(v-floor)*(bottom-top)/(ceil-floor);
    mapBack = localX => lo + Math.round((localX-left)*(hi-lo)/(right-left));
    svg.setAttribute("viewBox","0 0 "+W+" "+H);
    svg.replaceChildren();
    $("y-label").textContent = {energy:"E / Eₕ",force:"Fᶻ / Eₕ a₀⁻¹",difference:"E − E(FCI) / mEₕ"}[mode];
    modes.forEach(b=>b.setAttribute("aria-pressed",String(mode===b.dataset.mode)));
    const precision = step>=1 ? 0 : (step<0.1 ? 3:2);
    for(let j=0;j<=Math.round((ceil-floor)/step);j++) {
      const v = floor+j*step;
      draw("line",{x1:left,x2:right,y1:y(v),y2:y(v),stroke:Math.abs(v)<1e-10?"#829f98":"#d8e3dd"});
      draw("text",{x:left-9,y:y(v)+5,"text-anchor":"end"},Math.abs(v)<1e-10?"0":v.toFixed(precision));
    }
    for(const v of (zoom.checked?[1,1.3,1.6,1.9]:[.6,2,4,6,8])) {
      draw("text",{x:x(v),y:bottom+22,"text-anchor":"middle"},v.toFixed(1));
    }
    draw("text",{x:(left+right)/2,y:H-4,"text-anchor":"middle"},"R / bohr");
    const limit=wells[0].two_atoms_eh;
    const showLimit = mode==="energy" && limit>=floor && limit<=ceil;
    $("atom-legend").hidden=!showLimit;
    if(showLimit) draw("line",{x1:left,x2:right,y1:y(limit),y2:y(limit),stroke:"#666b6f","stroke-dasharray":"4 5","stroke-width":1.6});
    colors.forEach((color,k)=>{
      const d=part.map((row,j)=>(j?"L":"M")+x(row[0]).toFixed(2)+","+y(series(row)[k]).toFixed(2)).join(" ");
      const path = draw("path",{d,fill:"none",stroke:color,"stroke-width":k===2?3:2.5,
        "stroke-linejoin":"round","stroke-dasharray":["none","9 4","none"][k]});
      const title = document.createElementNS(svg.namespaceURI,"title");
      title.textContent=names[k];
      path.append(title);
    });
    line=draw("line",{y1:top,y2:bottom,stroke:"#284944","stroke-width":1.3,"stroke-dasharray":"3 3"});
    marks=colors.map((fill,k)=>draw(["rect","polygon","circle"][k],{fill,stroke:"white","stroke-width":1.5}));
    update();
  }
  function matrix() {
    const row=rows[Number(slider.value)-60];
    const a=row[1], b=row[7], k=row[8]*Number(lambda.value)/100;
    const split=Math.hypot(b-a, 2*k);
    const e=(a+b-split)/2, n=1-(b-a)/split;
    $("hgg").textContent=a.toFixed(6);
    $("huu").textContent=b.toFixed(6);
    $("hgu").textContent=$("hug").textContent=k.toFixed(6);
    $("eigenvalue").textContent=e.toFixed(8);
    $("mix-r").textContent="R = "+row[0].toFixed(2)+" bohr";
    $("coupling").textContent=lambda.value+"%";
    const physical=lambda.value==="100";
    $("matrix-status").textContent=physical?t("原始 FCI 矩阵","Full FCI matrix"):t("演示用矩阵","Modified matrix");
    $("meter-g").value=2-n; $("meter-u").value=n;
    $("occ-g").textContent=(2-n).toFixed(5);
    $("occ-u").textContent=n.toFixed(5);
    $("mix-note").textContent = physical ?
      t("右上角的耦合使能量比 RHF 降低 ","Mixing lowers the energy from RHF by ")+((a-e)*1000).toFixed(3)+" mEₕ." :
      t("此处人为改变了耦合，恢复到 100% 才对应上图的 FCI 能量。","Only 100% restores the physical coupling used by the FCI curve.");
    syncUrl();
  }
  function syncUrl() {
    const params = new URLSearchParams({r:(Number(slider.value)/100).toFixed(2),mix:lambda.value,mode});
    if(zoom.checked)params.set("zoom","1");
    const suffix="?"+params.toString()+location.hash;
    $("language").href=$("language").getAttribute("href").split("?")[0]+suffix;
  }
  function update() {
    const row=rows[Number(slider.value)-60];
    const r=row[0], px=x(r);
    const pos=r.toFixed(2)+" bohr";
    $("compare-r").textContent=pos;
    slider.setAttribute("aria-valuetext",pos);
    $("active-x").textContent="R = "+pos;
    $("compare-angstrom").textContent=(r*0.529177210903).toFixed(4)+" Å";
    line.setAttribute("x1",px); line.setAttribute("x2",px);
    series(row).forEach((v,i)=>{
      const py=y(v), n=marks[i];
      if(i===0){
        n.setAttribute("x",px-5); n.setAttribute("y",py-5); n.setAttribute("width",10); n.setAttribute("height",10);
      }else if(i===1){
        n.setAttribute("points",[[px,py-7],[px+7,py+6],[px-7,py+6]].map(p=>p.join(",")).join(" "));
      }else{
        n.setAttribute("cx",px); n.setAttribute("cy",py); n.setAttribute("r",5);
      }
      $("e-"+i).textContent=row[1+i].toFixed(7);
      $("f-"+i).textContent=signed(row[4+i]);
    });
    const below=row[2]<row[3];
    const desc=below?t("MP2 低于 FCI，二阶修正已经过大。","MP2 falls below FCI. Its second-order correction overshoots."):
       row[5]*row[6]<0?t("MP2 和 FCI 预测的力方向相反。","MP2 and FCI predict opposite force directions."):
       row[4]*row[6]<0?t("RHF 和 FCI 对力的方向判断不同。","RHF and FCI predict different force directions."):
       t("这个构型下，三种方法的力方向一致。","All three forces point the same way here.");
    $("interpret").textContent=desc+t(" MP2 相对 FCI 的偏差为 "," MP2 minus FCI is ")+signed((row[2]-row[3])*1000,3)+" mEₕ.";
    $("see-orbital").hidden=r>4;
    $("see-orbital").href=(en?"index_en.html":"index.html")+"?r="+r.toFixed(2)+"#lab";
    if($("send-workbench")) $("send-workbench").href="workbench/index.html?sample=h2&r="+r.toFixed(2)+"&lang="+(en?"en":"zh");
    matrix();
  }
  function move(e){
    const rect=svg.getBoundingClientRect();
    slider.value=mapBack((e.clientX-rect.left)*W/rect.width);
    update();
  }
  svg.addEventListener("pointerdown",e=>{
    if(e.button!==0)return;
    svg.setPointerCapture(e.pointerId);
    move(e);
  });
  svg.addEventListener("pointermove",e=>{if(svg.hasPointerCapture(e.pointerId))move(e);});
  slider.addEventListener("input",update);
  lambda.addEventListener("input",matrix);
  zoom.addEventListener("change",plot);
  document.querySelectorAll("[data-mix]").forEach(b=>b.addEventListener("click",()=>{lambda.value=b.dataset.mix;matrix();}));
  document.querySelectorAll("[data-choose]").forEach(b=>b.addEventListener("click",()=>{
    const n=Number(b.dataset.choose);
    if(zoom.checked && (n<100 || n>190)){zoom.checked=false;plot();}
    slider.value=n; update();
  }));
  modes.forEach(b=>b.addEventListener("click",()=>{mode=b.dataset.mode;plot();}));
  zoom.checked=url.searchParams.get("zoom")==="1";
  plot();
  let narrow=svg.clientWidth<510;
  new ResizeObserver(()=>{
    if(narrow!==(svg.clientWidth<510)){narrow=!narrow;plot();}
  }).observe(svg);
  window.addEventListener("hashchange", syncUrl);
})();
