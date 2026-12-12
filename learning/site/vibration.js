"use strict";
(() => {
  const {wells, masses} = JSON.parse(document.getElementById("model").textContent);
  const t = (zh, en) => document.documentElement.lang === "en" ? en : zh;
  const play = document.getElementById("play-vib");
  const rows = [...document.querySelectorAll(".isotope")];
  let model = 2;
  let playing = false;
  let elapsed = 0, origin, frame;
  const ref = wells[2].isotopes[0].wavenumber_cm1;
  // Use one time scale and the exact two-body mass fractions, fixing the COM.
  function draw() {
    const well = wells[model];
    rows.forEach((row,i) => {
      const {isotope, wavenumber_cm1: freq} = well.isotopes[i];
      const [a,b] = [...isotope].map(s => masses[s]);
      const r = 132 * well.r_bohr + 30*Math.sin(2*Math.PI*elapsed*freq/ref/1900);
      const x = [200-r*b/(a+b), 200+r*a/(a+b)];
      row.querySelectorAll(".nucleus").forEach((atom,j) => atom.setAttribute("transform","translate("+x[j]+" 0)"));
      const line = row.querySelector(".spring");
      line.setAttribute("x1",x[0]);
      line.setAttribute("x2",x[1]);
    });
  }
  function refresh() {
    const well = wells[model];
    document.getElementById("well-values").textContent =
      "Rₑ = "+well.r_bohr.toFixed(6)+" bohr   ·   k = "+well.curvature_au.toFixed(6)+" Eₕ / a₀²";
    rows.forEach((row,i) => {
      const item = well.isotopes[i];
      row.querySelector(".mu").textContent = item.reduced_mass_u.toFixed(5)+" u";
      row.querySelector(".wavenumber").textContent = item.wavenumber_cm1.toFixed(2)+" cm⁻¹";
      row.querySelector(".zpe").textContent = (item.zpe_eh*1000).toFixed(4)+" mEₕ";
    });
    draw();
  }
  function animate(now) {
    elapsed += now - (origin ?? now);
    origin = now;
    draw();
    frame = requestAnimationFrame(animate);
  }
  function toggle(active) {
    playing = active;
    origin = undefined;
    cancelAnimationFrame(frame);
    play.setAttribute("aria-pressed",String(active));
    play.textContent=active?t("暂停振动 Ⅱ","Pause Ⅱ"):t("播放振动 ▷","Play vibrations ▷");
    if(active) frame=requestAnimationFrame(animate);
  }
  const buttons = document.querySelectorAll("[data-well]");
  buttons.forEach(button => button.addEventListener("click", ()=>{
    model=Number(button.dataset.well);
    buttons.forEach(b=>b.setAttribute("aria-pressed",String(b===button)));
    elapsed=0; origin=undefined;
    refresh();
  }));
  play.addEventListener("click",()=>toggle(!playing));
  document.addEventListener("visibilitychange",()=>{ if(document.hidden) toggle(false); });
  refresh();
})();
