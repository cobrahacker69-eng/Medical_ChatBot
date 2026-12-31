(() => {
  "use strict";
  const search=document.getElementById("settings-query");
  if(search){
    const links=[...document.querySelectorAll(".settings-nav a")];
    const panels=[...document.querySelectorAll("[data-settings-panel]")];
    const supplement=document.querySelector(".settings-supplement");
    const sectionScroller=document.querySelector(".page-scroll");
    const note=document.getElementById("settings-matches");
    const filter=()=>{
      const query=search.value.trim().toLowerCase();
      let count=0;
      for(const link of links){
        const match=query.split(/\s+/).every(word=>(link.textContent+" "+link.dataset.keywords).toLowerCase().includes(word));
        link.hidden=!match;
        if(match) count++;
      }
      note.hidden=!query;
      note.textContent=count?count+" matching sections":"No matching setting. Try theme, chat or privacy.";
    };
    function active(resetScroll=false){
      const requested=location.hash.slice(1);
      const key=links.some(link=>link.hash==="#"+requested)?requested:"account";
      links.forEach(link=>{
        if(link.hash==="#"+key)link.setAttribute("aria-current","location");
        else link.removeAttribute("aria-current");
      });
      panels.forEach(panel=>panel.hidden=panel.dataset.settingsPanel!==key);
      if(supplement) supplement.hidden=![...supplement.querySelectorAll("[data-settings-panel]")].some(panel=>!panel.hidden);
      if(resetScroll&&sectionScroller)sectionScroller.scrollTop=0;
    }
    search.addEventListener("input",filter);
    search.addEventListener("keydown",e=>{
      if(e.key==="Enter"){
        e.preventDefault();
        links.find(link=>!link.hidden)?.click();
      }
    });
    links.forEach(link=>link.addEventListener("click",e=>{
      if(e.ctrlKey||e.metaKey||e.shiftKey||e.altKey||e.button>0)return;
      e.preventDefault();
      if(location.hash!==link.hash)history.pushState(null,"",link.hash);
      active(true);
    }));
    window.addEventListener("hashchange",()=>active(true));
    window.addEventListener("pageshow",()=>{filter();active();});
    filter();active();
    // The existing preference select is authoritative; the preview mirrors it.
    const preview=document.getElementById("appearance-preview-dialog");
    const previewTheme=document.getElementById("preview-theme");
    const theme=document.getElementById("theme");
    const syncPreviewTheme=()=>{if(previewTheme&&theme)previewTheme.value=theme.value;};
    document.getElementById("open-appearance-preview")?.addEventListener("click",()=>{
      syncPreviewTheme();
      if(!preview.open)preview.showModal();
    });
    previewTheme?.addEventListener("change",()=>{
      theme.value=previewTheme.value;
      theme.dispatchEvent(new Event("change",{bubbles:true}));
    });
    theme?.addEventListener("appearance",syncPreviewTheme);
    theme?.addEventListener("change",syncPreviewTheme);
    document.querySelectorAll("[data-preview-screen]").forEach(button=>button.addEventListener("click",()=>{
      const screen=button.dataset.previewScreen;
      document.querySelectorAll("[data-preview-screen]").forEach(item=>item.setAttribute("aria-pressed",String(item.dataset.previewScreen===screen)));
      document.querySelectorAll("[data-preview-view]").forEach(view=>view.hidden=view.dataset.previewView!==screen);
    }));
    // Reuse the real session-owned history component and existing authenticated APIs.
    const manager=document.getElementById("temporary-manager");
    const managerContent=document.getElementById("temporary-manager-content");
    const historyEl=document.querySelector("#rail .history");
    const manageButton=document.getElementById("manage-temporary");
    if(manager&&managerContent&&historyEl&&manageButton){
      let marker=null,wasOpen=false;
      manageButton.addEventListener("click",()=>{
        if(manager.open||historyEl.hidden)return;
        manager.showModal();
        marker=document.createComment("temporary history position");
        historyEl.before(marker);
        wasOpen=historyEl.open;
        managerContent.append(historyEl);
        if(wasOpen){
          if(typeof listHistory==="function")listHistory();
        }else historyEl.open=true;
      });
      manager.addEventListener("close",()=>{
        if(marker){
          marker.replaceWith(historyEl);
          marker=null;
          historyEl.open=wasOpen;
        }
      });
    }
    const safety=document.getElementById("safety-info");
    document.getElementById("open-safety-info")?.addEventListener("click",()=>{if(safety&&!safety.open)safety.showModal();});
  }
  document.querySelectorAll(".ask-now,.overview-link").forEach(el=>el.classList.add("atelier-spot"));
})();
