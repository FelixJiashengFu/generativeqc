"use strict";
(() => {
  const $ = id => document.getElementById(id);
  const t = (zh,en) => document.documentElement.lang === "en" ? en : zh;
  const run=$("run-live"), stop=$("stop-live"), status=$("live-status"), progress=$("native-progress");
  const samples = JSON.parse($("samples").textContent).points;
  const results=$("native-results");
  let worker, ready=false, job, seq=0, timer;
  function clearWorker() {
    worker?.terminate();
    worker=undefined;
    ready=false;
  }
  function finish(message,error=false) {
    clearTimeout(timer);
    job=undefined;
    run.disabled=false;
    stop.hidden=progress.hidden=true;
    status.textContent=message;
    status.dataset.error=String(error);
  }
  function failed(message) {
    clearWorker();
    results.hidden=true;
    finish(t("复算未完成，请重试。","Calculation incomplete. Retry. ")+message,true);
  }
  function armTimer(ms) {
    clearTimeout(timer);
    timer=setTimeout(()=>failed(t("等待超时。","Timed out.")),ms);
  }
  function calculate() {
    if(!job)return;
    progress.hidden=true;
    status.textContent=t("正在计算 RHF 和解析力…","Computing RHF and analytic forces…");
    armTimer(45000);
    // Use the inverse of the workbench bridge conversion to hit the exact Bohr geometry.
    const z=job.r/(2*1.8897261259077822);
    worker.postMessage({id:job.id,type:"run",job:{
      numbers:[1,1], coordinates:[0,0,-z,0,0,z],
      charge:0,multiplicity:1,basis:"sto-3g",method:"rhf",withForces:true,
      optimize:false,integralScratch:false,
    }});
  }
  function report(result) {
    const energy=result?.energy, force=result?.forces?.[5];
    if(!Number.isFinite(energy) || !Number.isFinite(force) ||
       result.forces.length!==6 || !result.forces.every(Number.isFinite)) {
      failed(t("引擎没有返回完整的能量和力。","Energy or forces missing."));return;
    }
    const de=Math.abs(job.e-energy), df=Math.abs(job.f-force);
    $("actual-e").textContent=energy.toFixed(11);
    $("actual-f").textContent=force.toFixed(10);
    $("delta-e").textContent=de.toExponential(3);
    $("delta-f").textContent=df.toExponential(3);
    const pass=de<=2e-9 && df<=2e-8 && Math.abs(result.forces[2]+force)<=2e-9;
    const label=pass?t("通过对照","Within tolerance"):t("偏差超限","Check failed");
    results.hidden=false;
    finish(label+" · "+job.r.toFixed(2)+" bohr · "+t("容差","Tolerances")+" 2 × 10⁻⁹ Eₕ / 2 × 10⁻⁸ Eₕ a₀⁻¹",!pass);
  }
  function begin() {
    if(job)return;
    const [r,e,f]=samples[Number($("distance").value)-60];
    job={r,e,f,id:++seq};
    run.disabled=true; stop.hidden=false; results.hidden=true;
    status.dataset.error="false";
    if(ready){calculate();return;}
    status.textContent=t("正在准备计算引擎…","Preparing the engine…");
    progress.removeAttribute("value");progress.hidden=false;
    armTimer(120000);
    let current;
    try {
      current=new Worker("workbench/worker.mjs?threads=0",{type:"module"});
      worker=current;
    } catch(e) {failed(e.message);return;}
    current.onerror = e => {
      if(current===worker) failed(e.message || t("浏览器无法加载计算引擎。","The browser could not load the engine."));
    };
    current.onmessage=({data})=>{
      if(current!==worker || !job)return;
      if(data.type==="startup") {
        armTimer(120000);
        if(data.stage==="download" && data.total) {
          progress.value=data.bytes/data.total;
          status.textContent=t("下载并校验计算引擎 ","Downloading and verifying ")+Math.floor(progress.value*100)+"%";
        } else {
          progress.removeAttribute("value");
          status.textContent=t("正在初始化…","Initializing…");
        }
      } else if(data.type==="startup-error") failed(data.message);
      else if(data.type==="ready"){ready=true;calculate();}
      else if(data.id===job.id) {
        if(data.type==="result")report(data.result);
        if(data.type==="error") failed(data.message);
      }
    };
  }
  function cancel(message) {
    if(job) clearWorker();
    results.hidden=true;
    finish(message);
  }
  run.addEventListener("click",begin);
  stop.addEventListener("click",()=>cancel(t("已停止，当前输入已保留。","Stopped. Input retained.")));
  $("distance").addEventListener("input",()=>{
    if(job || !results.hidden || status.textContent)
      cancel(t("核间距已变化。请重新运行当前点。","Distance changed. Run again for this geometry."));
  });
  window.addEventListener("pagehide",()=>{if(job) cancel("");clearWorker();});
})();
