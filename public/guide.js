(() => {
  const guide=document.getElementById("lab-guide");
  const topic=document.getElementById("guide-topic");
  function update(){
    guide.querySelectorAll("section").forEach((el,i)=>el.hidden=i!==topic.selectedIndex);
    const link=document.getElementById("continue-guide");
    if(link)link.href="/#lab-"+topic.value;
  }
  topic.onchange=update;
  document.getElementById("open-guide").onclick=()=>guide.showModal();
  const match=/^#lab-(\d)$/.exec(location.hash);
  if(match){
    topic.value=match[1];
    history.replaceState(history.state,"",location.pathname+location.search);
    guide.showModal();
  }
  update();
})();
