import fs from 'node:fs/promises';
const root = new URL('./', import.meta.url);
const load = async name => JSON.parse(await fs.readFile(new URL(name, root), 'utf8'));
const manufactured = await load('FlyingProbeTesting.json');
const schematic = await load('LM317.enet');
const tracks = await load('pcb-traces.json');
const expected = new Map();
for (const c of Object.values(schematic.components)) {
  if (!c.props.Designator || c.props['Convert to PCB'] !== 'yes') continue;
  for (const p of Object.values(c.pinInfoMap)) expected.set(`${c.props.Designator}_${p.number}`, p.net);
}
const unique = new Map();
for (const row of manufactured.pins.rows) {
  if (!expected.has(row[1])) continue;
  if (!unique.has(row[1])) unique.set(row[1], { key: row[1], x: row[2], y: row[3], layer: row[5] === 'DIP' ? 12 : 1, net: row[6] });
}
if (unique.size !== expected.size) throw new Error('Schematic/PCB pin counts differ');
for (const [key, net] of expected) if (unique.get(key)?.net !== net) throw new Error(`Pin/net mismatch: ${key}`);
function distance(p, a, b) {
  const dx = b.x-a.x, dy = b.y-a.y;
  const t = Math.max(0, Math.min(1, ((p.x-a.x)*dx+(p.y-a.y)*dy)/(dx*dx+dy*dy || 1)));
  return Math.hypot(p.x-a.x-t*dx, p.y-a.y-t*dy);
}
function intersects(a,b,c,d) {
  const cross = (p,q,r) => (q.x-p.x)*(r.y-p.y)-(q.y-p.y)*(r.x-p.x);
  if (Math.min(distance(a,c,d),distance(b,c,d),distance(c,a,b),distance(d,a,b)) < 1) return true;
  return cross(a,b,c)*cross(a,b,d)<0 && cross(c,d,a)*cross(c,d,b)<0;
}
const results = [];
for (const net of new Set(expected.values())) {
  const pads = [...unique.values()].filter(p=>p.net===net);
  const lines = tracks.filter(t=>t.net===net).map(t=>({...t,a:{x:t.x1,y:t.y1},b:{x:t.x2,y:t.y2}}));
  const parent = Array.from({length:pads.length+lines.length},(_,i)=>i);
  const find = i => parent[i]===i?i:(parent[i]=find(parent[i]));
  const join = (i,j)=>{parent[find(i)]=find(j);};
  pads.forEach((p,i)=>lines.forEach((l,j)=>{if((p.layer===12||p.layer===l.layer)&&distance(p,l.a,l.b)<1)join(i,pads.length+j);}));
  lines.forEach((l,i)=>lines.forEach((m,j)=>{if(j>i&&l.layer===m.layer&&intersects(l.a,l.b,m.a,m.b))join(pads.length+i,pads.length+j);}));
  const connected = new Set(pads.map((_,i)=>find(i))).size===1;
  results.push({net,pins:pads.length,trackSegments:lines.length,connected});
  if(!connected)throw new Error(`Disconnected net: ${net}`);
}
const report = {uniquePins:unique.size,netCount:results.length,schematicPcbPinNetsMatch:true,nets:results};
await fs.writeFile(new URL('connectivity-validation.json',root),JSON.stringify(report,null,2));
console.log(JSON.stringify(report,null,2));
