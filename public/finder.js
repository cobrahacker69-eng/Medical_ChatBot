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
    for(const link of links){
      const title=link.textContent.trim();
      if(!(title+" "+(keywords[link.pathname]||"")).toLowerCase().includes(query))continue;
      const entry=element("a",title);
      entry.href=link.href;
      entry.onclick=()=>dialog.close();
      results.append(entry);
    }
    byId("find-status").textContent=results.childElementCount?
      results.childElementCount+" pages · Use ↑ ↓ and Enter":"No matching pages. Try chat or care.";
  }
  function open(){
    if(document.querySelector("dialog[open]"))return;
    field.value="";
    render();
    dialog.showModal();
    field.focus();
  }
  byId("find-pages").onclick=open;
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
    if(e.key==="Enter"&&e.target===field)results.firstElementChild?.click();
    if(!["ArrowUp","ArrowDown"].includes(e.key))return;
    e.preventDefault();
    const choices=[field,...results.children];
    choices[(choices.indexOf(e.target)+(e.key==="ArrowUp"?-1:1)+choices.length)%choices.length].focus();
  };
})();
