// Only these coordinates and domains can be passed between public pages.
// Workbench inputs are in Å. The H2 control in the guide is in bohr.
export const paths = {
  water: {formula:"H₂O", axis:"∠HOH", unit:"°", start:75, end:135, lo:55, hi:170, step:0.5},
  hydrogen: {formula:"H₂", axis:"R",unit:"bohr",start:1,end:1.8,lo:0.6,hi:4,step:0.01},
  umbrella: {formula:"NH₃",axis:"h",unit:"Å",start:-0.6,end:0.6,lo:-0.7,hi:0.7,step:0.01},
};
export const methods = {rhf:"RHF",mp2:"MP2","pbe-rks":"PBE"};
export const bohrPerAngstrom = 1.8897261259077822;
export function geometry(path,q) {
  const spec = paths[path];
  if(!Object.hasOwn(paths,path) || !Number.isFinite(q) || q<spec.lo || q>spec.hi)
    throw new RangeError("Coordinate outside the scan domain.");
  if (path==="hydrogen") {
    const x=q/(2*bohrPerAngstrom);
    return {numbers:[1,1],coordinates:[-x,0,0,x,0,0]};
  }
  if (path==="water") {
    const half = q*Math.PI/360;
    const x=.9572*Math.sin(half), y=.9572*Math.cos(half);
    return {numbers:[8,1,1],coordinates:[0,0,0,-x,-y,0,x,-y,0]};
  }
  // h is the signed distance of N above the three-H plane. The hydrogen
  // triangle changes radius to keep all N-H distances fixed at 1.012 Å.
  const rho=Math.sqrt(1.012**2-q*q);
  const h=[0,1,2].flatMap(j=>[rho*Math.cos(j*2*Math.PI/3),0,rho*Math.sin(j*2*Math.PI/3)]);
  return {numbers:[7,1,1,1],coordinates:[0,q,0,...h]};
}
export function coordinates(path,start,end,n) {
  if(![5,9,17,33].includes(n) || !Number.isFinite(start) || !Number.isFinite(end) || !(end>start))
    throw new RangeError("Invalid scan grid.");
  // Check both supplied endpoints before rounding grid points.
  geometry(path,start);
  geometry(path,end);
  return Array.from({length:n},(_,i)=>{
    const q=Number((start+i*(end-start)/(n-1)).toFixed(8));
    return {q,...geometry(path,q)};
  });
}
export function xyzText({numbers,coordinates},comment) {
  const symbols={1:"H",7:"N",8:"O"};
  const lines=numbers.map((n,i)=>symbols[n]+" "+coordinates.slice(3*i,3*i+3).map(v=>v.toFixed(14)).join(" "));
  return [numbers.length,comment,...lines,""].join("\n");
}
export function fromLink(query) {
  if(query.get("sample")!=="scan")return null;
  const path=query.get("path"), raw=query.get("q"), method=query.get("method");
  if(!Object.hasOwn(paths,path) || !raw || !/^-?\d+(?:\.\d+)?$/.test(raw) || !Object.hasOwn(methods,method))return null;
  try {
    const point=geometry(path,Number(raw));
    return {xyz:xyzText(point,[paths[path].formula,paths[path].axis,raw,paths[path].unit].join(" ")),
      charge:0,multiplicity:1,method:({rhf:"hf",mp2:"mp2","pbe-rks":"pbe"})[method],
      basis:"sto-3g",grid:3,vibrations:false};
  } catch { return null; }
}
