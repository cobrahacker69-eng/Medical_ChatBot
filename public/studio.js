(() => {
  "use strict";
  const root=document.documentElement;
  const media=matchMedia("(hover:hover) and (pointer:fine) and (prefers-reduced-motion:no-preference)");
  const modes=document.querySelector(".modes"), theme=document.querySelector("#theme");
  if(modes&&theme){
    function sync(){
      for(const b of modes.querySelectorAll("button"))b.setAttribute("aria-pressed",String(b.dataset.mode===theme.value));
      modes.dataset.current=theme.value;
    }
    theme.closest("label").hidden=true;
    modes.hidden=false;
    modes.onclick=e=>{
      const button=e.target.closest("[data-mode]");
      if(!button)return;
      theme.value=button.dataset.mode;
      theme.dispatchEvent(new Event("change"));
      sync();
    };
    theme.addEventListener("change",sync);
    theme.addEventListener("appearance",sync);
    window.addEventListener("storage",sync);
    window.addEventListener("pageshow",sync);
    sync();
  }
  const latest=document.querySelector("#latest"), scroller=document.querySelector("#scroll");
  if(latest&&scroller){
    const update=()=>latest.hidden=!document.querySelector("#thread")?.childElementCount||
      scroller.scrollHeight-scroller.scrollTop-scroller.clientHeight<100;
    latest.onclick=()=>{scroller.scrollTop=scroller.scrollHeight;document.querySelector("#message").focus({preventScroll:true});};
    scroller.addEventListener("scroll",update,{passive:true});
    new ResizeObserver(update).observe(document.querySelector("#thread"));
    update();
  }
  const compare=document.querySelector("#trend-open");
  if(compare)compare.onclick=()=>document.querySelector("#compare-open").click();

  const code=document.querySelector("#code[autocomplete=one-time-code]");
  if(code)code.addEventListener("paste",e=>{
    const value=e.clipboardData?.getData("text").replace(/[\s-]/g,"");
    if(/^[0-9]{6}$/.test(value)){
      e.preventDefault();
      code.value=value;
      code.dispatchEvent(new Event("input",{bubbles:true}));
    }
  });
  // Both visual layers share a single pointer listener and frame budget.
  const spot=".atelier-spot,.hub .surface,.preferences-grid .panel,#welcome .suggestions button,.tour .grid article";
  const hit="[data-motion],[data-magnet],"+spot;
  const targets=document.querySelectorAll(hit+",.front-stage,.orb");
  if(!targets.length)return;
  let pending=0, active=null;
  const observer=new IntersectionObserver(entries=>{
    for(const entry of entries)entry.target.classList.toggle("in-view",entry.isIntersecting);
  });
  function reset(){
    cancelAnimationFrame(pending);
    if(active){
      for(const prop of ["--px","--py","--tilt","--raise","--drift","--spot-x","--spot-y","--mag-x","--mag-y"])active.style.removeProperty(prop);
      active.classList.remove("lit","pointer-lit");
      active=null;
    }
  }
  function move(e){
    if(e.pointerType!=="mouse")return;
    const target=e.target.closest(hit);
    if(target!==active)reset();
    if(!target)return;
    active=target;
    cancelAnimationFrame(pending);
    pending=requestAnimationFrame(()=>{
      const box=target.getBoundingClientRect();
      if(!box.width||!box.height)return;
      const x=(e.clientX-box.left)/box.width,y=(e.clientY-box.top)/box.height;
      if(target.matches(spot)){
        target.style.setProperty("--spot-x",Math.max(0,Math.min(100,x*100))+"%");
        target.style.setProperty("--spot-y",Math.max(0,Math.min(100,y*100))+"%");
        target.style.setProperty("--mag-x",((x-.5)*5)+"px");
        target.style.setProperty("--mag-y",((y-.5)*5)+"px");
        target.classList.add("pointer-lit");
      }
      if(!target.matches("[data-motion],[data-magnet]"))return;
      target.style.setProperty("--px",x*100+"%");
      target.style.setProperty("--py",y*100+"%");
      target.style.setProperty("--tilt",(x-.5)*4+"deg");
      target.style.setProperty("--raise",(.5-y)*4+"deg");
      target.style.setProperty("--drift",(x-.5)*8+"px");
      target.classList.add("lit");
    });
  }
  function refresh(){
    const enabled=media.matches&&!root.classList.contains("reduce")&&root.dataset.pointer!=="off"&&!document.hidden;
    document.removeEventListener("pointermove",move);
    root.classList.toggle("effects",enabled);
    if(enabled)document.addEventListener("pointermove",move,{passive:true});
    else reset();
  }
  const watch=new MutationObserver(refresh);
  function connect(){
    for(const el of targets)observer.observe(el);
    media.addEventListener("change",refresh);
    document.addEventListener("visibilitychange",refresh);
    document.addEventListener("pointerleave",reset);
    watch.observe(root,{attributes:true,attributeFilter:["class","data-pointer"]});
    refresh();
  }
  window.addEventListener("pagehide",()=>{
    watch.disconnect();
    observer.disconnect();
    media.removeEventListener("change",refresh);
    document.removeEventListener("visibilitychange",refresh);
    document.removeEventListener("pointerleave",reset);
    document.removeEventListener("pointermove",move);
    reset();
  });
  window.addEventListener("pageshow",e=>{if(e.persisted)connect();});
  connect();
})();
