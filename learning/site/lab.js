"use strict";
(() => {
  const $ = id => document.getElementById(id);
  const t = (zh, en) => document.documentElement.lang === "en" ? en : zh;
  const {shell, points} = JSON.parse($("samples").textContent);
  const input = $("distance");
  const minimum = points.reduce((a, b) => a[1] < b[1] ? a : b);
  const params = new URL(location.href).searchParams;
  const initial = Math.round(Number(params.get("r"))*100);
  if(initial>=60 && initial<=400) input.value=initial;
  const compareBase = $("compare-link").getAttribute("href");
  const other = $("language").getAttribute("href");
  let phase = params.get("orbital")==="u" ? -1 : 1;

  // Normalized 1s primitives on the two centres. Evaluate the overlap in 3D
  // before taking the signed MO slice at y = 0. The horizontal axis is z.
  function overlap(r) {
    let total = 0;
    for (const [a, c] of shell) for (const [b, d] of shell) {
      total += c*d * (2*Math.sqrt(a*b)/(a+b))**1.5 * Math.exp(-a*b*r*r/(a+b));
    }
    return total;
  }
  const self = overlap(0);
  const canvas = $("field");
  const ctx = canvas.getContext("2d");
  const {width:w, height:h} = canvas;
  const scale = w/7.2;
  const frame = ctx.createImageData(w,h);
  const amplitudes = new Float32Array(w*h);
  const vertical = shell.map(([a,c]) => Float64Array.from({length:h}, (_, y) =>
    c * (2*a/Math.PI)**0.75 * Math.exp(-a*((y-h/2)/scale)**2)));

  function orbit(r) {
    const s = overlap(r)/self;
    $("overlap").textContent = "S = " + s.toFixed(5);
    const norm = Math.sqrt(2*self*(1+phase*s));
    const axial = shell.map(([a]) => Float64Array.from({length:w}, (_, x) => {
      const z = (x - w/2)/scale;
      return (Math.exp(-a*(z+r/2)**2) + phase*Math.exp(-a*(z-r/2)**2))/norm;
    }));
    // Separability makes it inexpensive to redraw each real 2D section.
    for (let y=0; y<h; y++) {
      const a=vertical[0][y], b=vertical[1][y], c=vertical[2][y];
      for (let x=0; x<w; x++) {
        amplitudes[y*w+x] = a*axial[0][x] + b*axial[1][x] + c*axial[2][x];
      }
    }
    const levels = [0.009,0.016,0.027,0.042,0.063,0.091,0.129,0.18,0.245,0.322,0.409,0.51,0.63];
    for (let i=0; i<w*h; i++) {
      const value = amplitudes[i], v = Math.abs(value);
      const dx = value - (amplitudes[i+1] ?? value);
      const dy = value - (amplitudes[i+w] ?? value);
      const slope = Math.sqrt(dx*dx + dy*dy) + 1e-9;
      let line = 0;
      for (let j=0; j<levels.length; j++) {
        if (levels[j] > v+2*slope) break;
        line = Math.max(line, 1 - Math.abs(v-levels[j])/(1.5*slope));
      }
      const glow = Math.min(1, Math.sqrt(v*1.7));
      const positive = value >= 0;
      frame.data[4*i]   = 8  + (positive?25:243)*glow + 125*line;
      frame.data[4*i+1] = 36 + (positive?180:118)*glow + 125*line;
      frame.data[4*i+2] = 42 + (positive?144:44)*glow + 125*line;
      frame.data[4*i+3] = 255;
    }
    ctx.putImageData(frame,0,0);
    ctx.lineWidth=2;
    ctx.strokeStyle="rgba(218,255,243,.45)";
    ctx.setLineDash([7,9]);
    ctx.beginPath(); ctx.moveTo(45,h/2); ctx.lineTo(w-45,h/2); ctx.stroke();
    if (phase<0) {
      ctx.beginPath(); ctx.moveTo(w/2,20); ctx.lineTo(w/2,h-20); ctx.stroke();
    }
    ctx.setLineDash([]);
    const half = r*scale/2;
    ctx.textAlign="center"; ctx.textBaseline="middle";
    for (const sign of [-1,1]) {
      const x = w/2+sign*half;
      ctx.beginPath(); ctx.arc(x,h/2,10,0,2*Math.PI);
      ctx.fillStyle="#faffea"; ctx.fill();
      ctx.strokeStyle="#123c3f"; ctx.stroke();
      ctx.font="bold 40px system-ui";
      ctx.fillText(sign<0 || phase===1 ? "+" : "−",x,h/2-51);
    }
    ctx.font="26px monospace"; ctx.fillStyle="#e3fff2";
    ctx.fillText("z →",w-50,h/2-28);
    $("state").textContent = phase===1 ? t("成键 · 2 个电子","Bonding · 2 electrons") : t("反键 · 空轨道","Antibonding · empty");
  }

  const X = r => 56+(r-0.6)/3.4*465;
  const Y = e => 12+(-0.65-e)/0.50*108;
  const curve = $("curve");
  function draw(tag, attrs, text) {
    const el = document.createElementNS(curve.namespaceURI,tag);
    for (const [key,value] of Object.entries(attrs)) el.setAttribute(key,value);
    if (text) el.textContent=text;
    curve.append(el);
    return el;
  }
  for (const e of [-0.7,-0.9,-1.1]) {
    draw("line",{x1:56,x2:521,y1:Y(e),y2:Y(e),stroke:"#c3d6d0"});
    draw("text",{x:49,y:Y(e)+5,"text-anchor":"end"},e.toFixed(1));
  }
  for (const x of [0.6,1.4,2.2,3,4]) {
    draw("text",{x:X(x),y:146,"text-anchor":"middle"}, x.toFixed(1));
  }
  draw("text",{x:288,y:173},"R / bohr");
  const d = points.map(([r,e],i) => (i ? "L" : "M")+X(r)+" "+Y(e)).join(" ");
  draw("path",{d,stroke:"#00796b","stroke-width":3,fill:"none"});
  const marker = draw("line",{y1:8,y2:123,stroke:"#b14724","stroke-dasharray":"5 4","stroke-width":1.5});
  const dot = draw("circle",{r:6,fill:"#bc471e",stroke:"white","stroke-width":2});
  let pending;
  function update() {
    const [r,e,f] = points[+input.value-60];
    const dist = r.toFixed(2)+" bohr";
    $("r").textContent=dist;
    const query="?r="+r.toFixed(2);
    $("compare-link").href=compareBase+query;
    $("language").href=other+query+(phase<0?"&orbital=u":"")+location.hash;
    $("bond").setAttribute("aria-pressed",String(phase===1));
    $("anti").setAttribute("aria-pressed",String(phase===-1));
    if ($("open-current")) $("open-current").href="workbench/index.html"+query+"&sample=h2&lang="+t("zh","en");
    input.setAttribute("aria-valuetext",dist);
    $("angstrom").textContent="≈ "+(r*0.529177210903).toFixed(4)+" Å";
    $("energy").textContent=e.toFixed(8);
    $("force").textContent=(f>0?"+":"")+f.toFixed(7);
    marker.setAttribute("x1",X(r)); marker.setAttribute("x2",X(r));
    dot.setAttribute("cx",X(r)); dot.setAttribute("cy",Y(e));
    $("response").textContent= r===minimum[0] ?
      t("这是网格上能量最低的一点。步长为 0.01 bohr，所以这里的力仍略小于零。",
        "This is the grid minimum. At 0.01 bohr spacing the force here is still slightly negative.") :
      f<0 ? t("右核受力指向左侧。缩短一点键长，能量会下降。","The right nucleus is pulled to the left. Shortening the bond slightly lowers the energy.") :
      t("右核受力指向右侧。增大一点核间距，能量会下降。","The right nucleus is pushed to the right. Increasing the separation slightly lowers the energy.");
    cancelAnimationFrame(pending);
    pending=requestAnimationFrame(()=>orbit(r));
  }
  input.addEventListener("input",update);
  window.addEventListener("hashchange", update);
  function choosePoint(event) {
    const rect=curve.getBoundingClientRect();
    const x=(event.clientX-rect.left)*540/rect.width;
    input.value=Math.round(60+(x-56)*340/465);
    input.dispatchEvent(new Event("input"));
  }
  curve.addEventListener("pointerdown",e=>{
    if(e.button!==0)return;
    curve.setPointerCapture(e.pointerId); choosePoint(e);
  });
  curve.addEventListener("pointermove",e=>{if(curve.hasPointerCapture(e.pointerId))choosePoint(e);});
  $("lowest").dataset.r=Math.round(minimum[0]*100);
  for (const b of document.querySelectorAll("[data-r]")) b.onclick=()=>{
    input.value=b.dataset.r; input.dispatchEvent(new Event("input"));
  };
  for (const id of ["bond","anti"]) $(id).onclick=()=>{
    phase=id==="bond"?1:-1;
    update();
  };
  update();
})();
