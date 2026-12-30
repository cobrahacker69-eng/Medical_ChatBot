/* Transient DOM only. No document text in chat, URLs, logs or storage. */
window.showComparison=(root,items,categoryFor)=>{
  root.replaceChildren();
  function add(parent,tag,text="",style=""){
    const el=document.createElement(tag);
    el.textContent=text;
    el.className=style;
    parent.append(el);
    return el;
  }
  if(!items.length){
    add(root,"p","No eligible rows yet. Open a document, review a result against its source and confirm it.");
    return;
  }
  const groups=new Map();
  for(const item of items){
    const key=JSON.stringify([item.name,item.unit]);
    if(!groups.has(key))groups.set(key,[]);
    groups.get(key).push(item);
  }
  const choose=add(add(root,"label","Measurement"),"select");
  for(const [key,rows] of groups){
    const {name,unit}=rows[0];
    choose.add(new Option(categoryFor(name)+" · "+name+" ("+unit+") · "+rows.length,key));
  }
  const view=add(root,"div");
  const number=s=>Number(String(s).replace("−","-"));
  function draw(){
    view.replaceChildren();
    const rows=groups.get(choose.value);
    add(view,"p","Enter source dates to plot a trend. Verify that both reports measure the same thing. This view closes after one minute or when you leave.");
    const cards=add(view,"div","","study-cards");
    const trend=add(view,"div");
    const dates=[];
    for(const [i,r] of rows.entries()){
      const card=add(cards,"article");
      add(card,"small","Report "+r.report.slice(0,8)+(r.page?" · p. "+r.page:"")+" · "+(r.method==="manual"?"Manual":r.corrected?"Corrected":"Reviewed"));
      add(card,"h3",r.value+" "+r.unit);
      add(card,"div","Lab interval · "+(r.interval||"Unavailable"));
      add(card,"div","Lab flag · "+(r.flag||"None recorded"));
      const v=number(r.value), lo=number(r.lower), hi=number(r.upper);
      if(Number.isFinite(lo)&&Number.isFinite(hi)&&hi>lo){
        const min=Math.min(lo,v), max=Math.max(hi,v);
        const x=n=>10+80*(n-min)/(max-min);
        const scale=add(card,"div","","study-scale");
        const band=add(scale,"span");
        band.style.left=x(lo)+"%";
        band.style.width=x(hi)-x(lo)+"%";
        const dot=add(scale,"i");
        dot.style.left=x(v)+"%";
        const details=add(card,"details");
        add(details,"summary","Inspect interval");
        add(details,"p","Lower "+r.lower+" · Reviewed "+r.value+" · Upper "+r.upper+" "+r.unit);
        add(card,"small","Band = interval · Dot = reviewed value");
      }
      const date=add(add(card,"label","Source date "+(i+1)),"input");
      date.type="date";
      date.autocomplete="off";
      dates.push(date);
      date.onchange=plot;
    }
    function plot(){
      trend.replaceChildren();
      const points=dates.map((date,i)=>({date:date.value,time:date.valueAsNumber,
        v:number(rows[i].value),row:rows[i]})).filter(p=>Number.isFinite(p.time)).sort((a,b)=>a.time-b.time);
      if(points.length<2 || new Set(points.map(p=>p.time)).size!==points.length){
        add(trend,"p","A trend needs at least two distinct dates. Leave unrelated rows undated.");
        return;
      }
      add(trend,"h3","By source date · "+points.length+" selected");
      const chart=add(trend,"div","","study-plot");
      const tip=add(trend,"p");
      tip.setAttribute("role","status");
      const values=points.map(p=>p.v), low=Math.min(...values), high=Math.max(...values);
      const list=add(trend,"ol");
      const line=document.createElementNS("http://www.w3.org/2000/svg","svg");
      line.setAttribute("viewBox","0 0 100 100");
      line.setAttribute("preserveAspectRatio","none");
      line.setAttribute("aria-hidden","true");
      const path=document.createElementNS(line.namespaceURI,"polyline");
      const positions=[];
      path.setAttribute("vector-effect","non-scaling-stroke");
      line.append(path);
      chart.append(line);
      add(trend,"small",points[0].date+" → "+points.at(-1).date+" · Axis "+low+" – "+high+" "+points[0].row.unit);
      chart.onkeydown=e=>{
        if(!["ArrowRight","ArrowLeft","Home","End"].includes(e.key))return;
        e.preventDefault();
        const dots=[...chart.querySelectorAll("button")];
        const next=dots.indexOf(e.target)+(e.key==="ArrowRight"?1:-1);
        dots[e.key==="Home"?0:e.key==="End"?dots.length-1:Math.max(0,Math.min(dots.length-1,next))].focus();
      };
      for(const p of points){
        const label=p.date+" · "+p.row.value+" "+p.row.unit+" · "+p.row.report.slice(0,8);
        add(list,"li",label);
        const mark=add(chart,"button","●");
        const x=6+88*(p.time-points[0].time)/(points.at(-1).time-points[0].time);
        const y=low===high?50:12+76*(p.v-low)/(high-low);
        positions.push(x+","+(100-y));
        mark.style.left=x+"%";
        mark.style.bottom=y+"%";
        mark.title=label;
        mark.setAttribute("aria-label",label);
        mark.onfocus=mark.onmouseenter=mark.onclick=()=>{tip.textContent=label;};
      }
      path.setAttribute("points",positions.join(" "));
      add(trend,"small","Dashed lines connect reviewed entries only. No measurements between dates are inferred.");
      tip.textContent="Focus or tap a point for its date and value. Scale spans selected values.";
    }
    plot();
  }
  choose.onchange=draw;
  draw();
};
