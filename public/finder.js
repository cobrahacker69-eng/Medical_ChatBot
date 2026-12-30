(() => {
  const dialog=byId("page-search"), field=byId("page-query"), results=byId("destinations");
  const keywords={
    "/":"conversation assistant symptoms",
    "/reports":"documents review lab pdf compare measurements",
    "/care":"hospital clinic directory location",
    "/emergency":"urgent help assistance",
    "/assessment":"symptoms check",
    "/settings":"privacy profile appearance theme accessibility password",
    "/preferences":"privacy appearance theme accessibility"
  };
  // Only static, authorized links. Never index titles, account labels or report fields.
  const links=[...document.querySelectorAll('#rail nav a')];
  if(document.querySelector('.rail-account[href="/preferences"]')){
    const prefs=element("a","Preferences");
    prefs.href="/preferences";
    links.push(prefs);
  }
  function render(){
    const query=field.value.toLowerCase().trim();
    results.replaceChildren();
    const groups=new Map();
    for(const link of links){
      const title=link.textContent.trim();
      if(!(title+" "+(keywords[link.pathname]||"")).toLowerCase().includes(query))continue;
      const entry=element("a",title);
      if(query&&title.toLowerCase().includes(query)){
        const i=title.toLowerCase().indexOf(query);
        entry.replaceChildren(title.slice(0,i),element("mark",title.slice(i,i+query.length)),title.slice(i+query.length));
      }
      entry.href=link.href;
      entry.onclick=()=>dialog.close();
      const section=["/settings","/preferences","/dashboard"].includes(link.pathname)?"Workspace":"Health tools";
      if(!groups.has(section)){
        const group=element("section","");
        group.append(element("small",section,"overline"));
        groups.set(section,group);
        results.append(group);
      }
      groups.get(section).append(entry);
    }
    const count=results.querySelectorAll("a").length;
    byId("find-status").textContent=count?
      count+(count===1?" page":" pages")+" · ↑ ↓ Navigate · Enter Open · Esc Close":"No matching pages. Try chat or care.";
  }
  function open(){
    if(document.querySelector("dialog[open]"))return;
    field.value="";
    render();
    dialog.showModal();
    field.focus();
    const cap=document.querySelector("#search-top kbd");
    if(cap&&!document.documentElement.classList.contains("reduce")&&!matchMedia("(prefers-reduced-motion:reduce)").matches)
      cap.animate([{transform:"translateY(3px)"},{transform:"none"}],{duration:180});
  }
  byId("find-pages").onclick=open;
  byId("search-top").onclick=open;
  byId("close-search").onclick=()=>dialog.close();
  field.oninput=render;
  document.addEventListener("keydown",e=>{
    if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==="k"){
      e.preventDefault();
      open();
    }
  });
  dialog.onkeydown=e=>{
    if(e.target===byId("close-search"))return;
    if(e.key==="Enter"&&e.target===field)results.querySelector("a")?.click();
    if(!["ArrowUp","ArrowDown"].includes(e.key))return;
    e.preventDefault();
    const choices=[field,...results.querySelectorAll("a")];
    choices[(choices.indexOf(e.target)+(e.key==="ArrowUp"?-1:1)+choices.length)%choices.length].focus();
  };
})();
