// The lesson URL carries a fixed sample ID and bounded distance only. Keep
// scratch examples separate from the general workbench's last edited geometry.
const query = new URL(location.href).searchParams;
const key = query.get("sample");
const id = query.get("lang");
export const requestedLanguage = ["en","zh"].includes(id) ? id : null;
const parsed = Math.round(Number(query.get("r")) * 100);
const r = parsed >= 60 && parsed <= 800 ? parsed/100 : 1.4;
// Inverse of examples/web/bridge.cpp's angstrom -> Bohr factor.
const z = (r / (2 * 1.8897261259077822)).toFixed(14);
const xyz = {
  h2: ["2","Hydrogen / "+r.toFixed(2)+" bohr","H 0 0 -"+z,"H 0 0 "+z],
  water: ["3","Water / Angstrom","O 0 0.1173 0","H -0.7572 -0.4692 0","H 0.7572 -0.4692 0"],
  oh: ["2","Hydroxyl radical / Angstrom","O 0 0 0","H 0.970 0 0"],
  normal: ["2","Hydrogen / displaced","H -0.55 0 0","H 0.55 0 0"]
};
export const lesson = Object.hasOwn(xyz,key) ? {
  xyz:xyz[key].join("\n")+"\n", charge:0, multiplicity:key==="oh"?2:1,
  method:"hf",basis:"sto-3g",grid:3,vibrations:key==="normal"
} : null;
const panel = document.getElementById("tutorial");
function render(){
  const en=document.documentElement.lang==="en";
  const t=(zh,eng)=>en?eng:zh;
  const home=en?"../index_en.html":"../index.html";
  const dist=lesson&&key==="h2"?"?r="+r.toFixed(2):"";
  const root="https://github.com/FelixJiashengFu/generativeqc";
  const nav=document.createElement("nav");
  nav.setAttribute("aria-label",t("学习版导航","Study navigation"));
  const a=(href,text)=>{
    const link=document.createElement("a");
    link.textContent=text;link.href=href;return link;
  };
  nav.append(a(home+(r<=4?dist:"")+"#lab",t("← 学习首页","← Study guide")),
    a((en?"../correlation_en.html":"../correlation.html")+dist,t("解离与振动","Dissociation lab")),
    a("#xyz",t("编辑输入","Edit input")),
    a("#result-title",t("看结果","Results")));
  if (lesson) nav.append(a("index.html?lang="+t("zh","en"),t("返回自由编辑","Free editor")));
  const tip=document.createElement("p");
  tip.textContent=lesson ? ({
    h2:t("H₂ · 初始核间距 "+r.toFixed(2)+" bohr，已换算成 Å。运行单点，比较两个核的受力方向。再点 HOMO 和 LUMO，观察节点。","H₂ · Initial separation "+r.toFixed(2)+" bohr, converted to Å. Run a single point and compare the forces. Select the HOMO and LUMO to find the node."),
    water:t("水 · 先运行 HF/STO-3G，记录能量。保持几何不变，再换成 PBE，看看能量和力分别改变多少。","Water · Run HF/STO-3G. Keep the geometry fixed, switch to PBE and compare the energies and forces."),
    oh:t("羟基自由基 · 电荷为零，9 个电子，多重度为 2。运行单点，比较两个自旋通道的轨道占据。","Hydroxyl radical · Neutral, nine electrons, multiplicity two. Run a single point and compare occupations across spin channels."),
    normal:t("振动 · 先做单点，观察非平衡构型的投影曲率。再选择优化结构，待收敛后查看频率并播放伸缩振动。","Vibration · Run a single point to see projected curvature away from equilibrium. Optimize the geometry, then play the stretching mode.")
  })[key] : t("自由编辑模式会在当前浏览器保存最近的结构。也可以从下列独立练习开始。","Free editing remembers the latest geometry in this browser. Try a separate guided example below.");
  const picks=document.createElement("div");
  for(const [value,label] of [["h2","H₂"],["water","H₂O"],["oh","OH·"],["normal",t("优化与振动","Optimization & modes")]]){
    const link=a("index.html?sample="+value+"&lang="+t("zh","en"),label);
    if(lesson && key===value) link.setAttribute("aria-current","page");
    picks.append(link);
  }
  if(lesson) picks.append(document.createTextNode(t("练习中的编辑不会覆盖自由编辑的结构。","Lesson edits stay separate from the free editor.")));
  const footer=document.createElement("footer");
  footer.append(a(root+"/tree/"+panel.dataset.revision,t("对应源码","Source")),a("LICENSE","GPL-3.0+"),
    a("THIRD_PARTY_NOTICES.md",t("第三方声明","Notices")),a("eigen/COPYING.MPL2","Eigen"),
    a("openchemlib-9.21.0/LICENSE","OpenChemLib"),a("basis-data/LICENSE","BSE"));
  panel.replaceChildren(nav,tip,picks);
  document.getElementById("study-licenses")?.remove();
  footer.id="study-licenses";document.querySelector("main").append(footer);
}
new MutationObserver(render).observe(document.documentElement,{attributes:true,attributeFilter:["lang"]});
render();
