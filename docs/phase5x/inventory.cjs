const fs=require("node:fs");
const lines=["# Browser control inventory", "", "Chromium collected these visible controls across screen widths and themes. Repeated controls with the same label are grouped. See AUDIT.md for interactions and expected outcomes. Member labels come only from disposable data.", ""];
for(const suite of ["auth","guest","member","standard","focus","digits"]){
 const data=JSON.parse(fs.readFileSync(__dirname+"/"+suite+".json","utf8"));
 for(const [page,controls] of Object.entries(data.controls)){
  const labels={
    assessment:{"button.BUTTON":"button.Expanded sample case"},
    health:{"button.BUTTON":"button.Save entry","form.[object HTMLInputElement]":"form.Health entry"},
    library:{"form.FORM":"form.Pagination (conditional)"}
  };
  lines.push("## "+page,"",...controls.map(c=>"- "+(labels[page]?.[c]||c).replaceAll("\n"," ").trim()),"");
 }
}
fs.writeFileSync(__dirname+"/CONTROLS.md",lines.join("\n"));
