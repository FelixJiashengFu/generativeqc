(() => {
  "use strict";
  const root = document.getElementById("bench");
  if (!root) return;
  const get = (id) => document.getElementById("bench-" + id);
  const controls = get("controls");
  const cohorts = {
    rtx5090: ["RTX 5090", "2026-11-15", "paper-hfdft-cold3-rtx5090.svg"],
    h100: ["H100", "2026-11-20", "paper-hfdft-cold3-20261120-h100.svg"],
  };
  const ratio = (n) => n.toFixed(2) + "×";

  const t=(a,b)=>document.documentElement.lang==="en"?b:a;
  const keys = [
    ["energy_abs_per_atom_hartree",t("每原子能量","Energy / atom")],
    ["force_max_abs_hartree_per_bohr",t("最大力误差","Max |ΔF|")],
    ["force_rms_hartree_per_bohr",t("力均方根","RMS ΔF")],
  ];
  function node(tag,text) {
    const n=document.createElement(tag);
    n.textContent=text;
    return n;
  }
  function accuracy(item,cohort) {
    const warning=get("alert"), ok=get("good");
    warning.hidden=item.qualified;
    ok.hidden=!item.qualified;
    ok.textContent=t("6 / 6 个进程通过数值检查。","6 / 6 processes passed numerical checks.");
    warning.textContent=item.passed+t(" / 6 个进程通过数值检查。计时只供排查。"," / 6 processes passed. Treat these timings as diagnostic.");
    const table=node("table","");
    const heads=table.createTHead().insertRow();
    for(const label of [t("指标","Metric"),t("阈值","Limit"),"GQC","GPU4PySCF"])heads.append(node("th",label));
    const body=table.createTBody();
    const location=node("p",t("选择任意误差值。","Select an error value."));
    location.className="bench-meta";
    location.setAttribute("role","status");
    for(const [key,label] of keys) {
      const row=body.insertRow(),limit=cohort.gates[key];
      const th=node("th",label); th.scope="row"; row.append(th);
      row.insertCell().textContent=limit.toExponential(0);
      for(const arm of ["standard","gpu4pyscf"]) {
        const peak=item.checks[arm].peaks[key];
        const brand=arm==="standard"?"GenerativeQC":"GPU4PySCF";
        const desc=brand+" · "+label+" · "+t("进程 ","Process ")+peak.process+" · "+
          (peak.phase==="cold"?t("冷启动","Cold"):t("热运行 ","Warm ")+peak.call)+" · "+
          peak.error.toExponential(6)+" / "+limit.toExponential(0);
        const fail=peak.error>limit;
        const b=node("button",peak.error.toExponential(1)+(fail?" !":""));
        b.type="button"; b.className=fail?"error-high":"";
        b.setAttribute("aria-label",desc);
        b.onclick=()=>{location.textContent=desc;};
        row.insertCell().append(b);
      }
    }
    get("errors").replaceChildren(table,location);
  }
  function matrix(data) {
    const cohort=data[get("gpu").value];
    const phase=get("phase").value;
    const safe=cohort.cases.filter(c=>c.qualified).map(c=>c[phase][1]/c[phase][0]).sort((a,b)=>a-b);
    const n=safe.length;
    const median=n?(safe[Math.floor((n-1)/2)]+safe[Math.floor(n/2)])/2:NaN;
    get("qualified-median").textContent=n+" / "+cohort.cases.length+t(" 组合全部合格，子集中位数 "," fully qualified, subset median ")+(n?ratio(median):"—");
    const frag=document.createDocumentFragment();
    for(const mode of ["direct","df"]){
      const tab=node("table","");
      const caption=node("caption",get("gpu").selectedOptions[0].text+" · "+(mode==="direct"?"Direct":"DF"));
      tab.append(caption);
      const head=tab.createTHead().insertRow();
      for(const label of [t("方法","Method"),"3","12","48","96"])head.append(node("th",label));
      const body=tab.createTBody();
      for(const method of get("method").options) {
        const tr=body.insertRow();
        const th=node("th",method.text); th.scope="row"; tr.append(th);
        for(const n of [3,12,48,96]){
          const item=cohort.cases.find(c=>c.method===method.value&&c.mode===mode&&c.atoms===n);
          const speed=item[phase][1]/item[phase][0];
          const b=node("button",speed.toFixed(2)+(item.qualified?"":" !"));
          b.type="button";
          b.setAttribute("aria-label",[caption.textContent,method.text,n,ratio(speed),item.qualified?t("合格","passed"):t("未通过","failed")].join(" · "));
          b.setAttribute("aria-pressed",String(mode===get("mode").value&&method.selected&&n===Number(get("atoms").value)));
          if(!item.qualified) b.className="error-high";
          else b.style.setProperty("--shade", Math.min(.45,.06+Math.log2(speed)*.12));
          b.onclick=()=>{
            get("mode").value=mode;get("method").value=method.value;get("atoms").value=n;
            update(data);
            get("details").open=true;
            get("gpu").focus({preventScroll:true});
            get("controls").scrollIntoView({block:"start"});
          };
          tr.insertCell().append(b);
        }
      }
      frag.append(tab);
    }
    get("matrices").replaceChildren(frag);
  }
  function update(data) {
    const gpu = get("gpu").value;
    const method = get("method").value;
    const mode = get("mode").value;
    const atoms = Number(get("atoms").value);
    const cohort = data[gpu];
    const item = cohort.cases.find((c) =>
      c.method === method && c.mode === mode && c.atoms === atoms
    );
    for (const phase of ["cold", "warm"]) {
      const [native, reference] = item[phase];
      const longest = Math.max(native, reference);
      for (const [arm, seconds] of [["gqc", native], ["ref", reference]]) {
        const cell = get(phase + "-" + arm);
        cell.textContent = seconds.toFixed(3);
        cell.nextElementSibling.style.width = (100 * seconds / longest) + "%";
      }
      get(phase + "-ratio").textContent = ratio(reference / native);
      get(phase + "-median").textContent = ratio(cohort[phase]);
    }
    get("qualified").textContent = cohort.passed + " / " + cohort.total;
    accuracy(item,cohort);
    if(get("map").open)matrix(data);

    const [label, date, file] = cohorts[gpu];
    const figure = get("figure");
    const src = "assets/" + file;
    if (figure.getAttribute("src") !== src) figure.src = src;
    figure.alt = label + " · " + figure.dataset.label;
    get("caption").textContent = label + " · " + date;
    get("original").href = src;
    const base = root.dataset.archive + "paper-hfdft-cold3-" +
                 date.replaceAll("-", "") + "/";
    get("report").href = base + "README.md";
    get("timings").href = base + gpu + "/timings.csv";
    get("evidence").href = base + gpu + "/evidence.json";
  }

  async function start() {
    try {
      const response = await fetch("benchmarks.json");
      if (!response.ok) throw new Error("Benchmark HTTP " + response.status);
      const data = await response.json();
      update(data);
      controls.addEventListener("change", () => update(data));
      get("phase").addEventListener("change",()=>matrix(data));
      get("map").addEventListener("toggle",()=>{if(get("map").open)matrix(data);});
      controls.disabled = false;
    } catch {
      get("error").hidden = false;
    }
  }
  start();
})();
