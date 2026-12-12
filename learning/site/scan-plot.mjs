// All curves are relative to their own sampled minima. Return a mapping for
// selecting the nearest geometry with the mouse or a touch pointer.
export const palette=["#00685c","#ac4218"];
export function drawSeries(svg,values,active) {
  const narrow=svg.clientWidth<500;
  const W=narrow?370:950, H=narrow?270:330;
  const L=narrow?60:75,R=W-34,B=H-32,T=25;
  svg.setAttribute("viewBox","0 0 "+W+" "+H);
  svg.replaceChildren();
  function add(name,attrs,label){
    const node=document.createElementNS(svg.namespaceURI,name);
    for(const [k,v] of Object.entries(attrs))node.setAttribute(k,v);
    if(label!=null)node.textContent=label;
    svg.append(node);
    return node;
  }
  const max=Math.max(...values.flatMap(row=>row.relative),1e-7);
  const order=10**Math.floor(Math.log10(max));
  const peak=order*Math.ceil(max/order*2)/2;
  const x=i=>L+i/(values.length-1)*(R-L), y=e=>B-e/peak*(B-T);
  for(let j=0;j<=4;j++){
    const v=peak*j/4;
    add("line",{x1:L,x2:R,y1:y(v),y2:y(v),stroke:"#d4e5df"});
    add("text",{x:L-8,y:y(v)+5,"text-anchor":"end"},
        peak<.01&&j?v.toExponential(0):String(+v.toFixed(peak>100?1:3)));
    const i=(values.length-1)*j/4;
    add("text",{x:x(i),y:B+23,"text-anchor":"middle"},String(+values[i].q.toFixed(3)));
  }
  add("text",{x:L,y:15},"ΔE / kJ mol⁻¹");
  add("line",{x1:x(active),x2:x(active),y1:T,y2:B,stroke:"#49635b","stroke-dasharray":"5 4"});
  values[0].relative.forEach((_,m)=>{
    const fill=palette[m];
    const d=values.map((row,i)=>(i?"L":"M")+x(i)+" "+y(row.relative[m])).join(" ");
    add("path",{d,fill:"none",stroke:fill,"stroke-width":2.5,"stroke-dasharray":m?"7 4":"none"});
    values.forEach((row,i)=>{
      const r=i===active?6:3.5;
      const px=x(i),py=y(row.relative[m]);
      if(m)add("polygon",{points:[[px,py-r],[px+r,py+r],[px-r,py+r]].map(p=>p.join(",")).join(" "),fill,stroke:"white"});
      else add("circle",{cx:px,cy:py,r,fill,stroke:"white"});
    });
  });
  svg.onclick=e=>{
    const bounds=svg.getBoundingClientRect();
    const index=Math.round(((e.clientX-bounds.left)*W/bounds.width-L)/(R-L)*(values.length-1));
    const input=document.getElementById("scan-index");
    input.value=index;
    input.dispatchEvent(new Event("input"));
  };
}
