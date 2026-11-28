/* ── Theme toggle ───────────────────────────────────────── */
(function(){
  const t=(function(){try{return localStorage.getItem("theme")}catch(e){return null}}())||"dark";
  document.getElementById("themeBtn").textContent=t==="dark"?"☀️ Light":"🌙 Dark";
})();
function toggleTheme(){
  const curr=document.documentElement.getAttribute("data-theme")||"dark";
  const next=curr==="dark"?"light":"dark";
  document.documentElement.setAttribute("data-theme",next);
  try{localStorage.setItem("theme",next);}catch(e){}
  document.getElementById("themeBtn").textContent=next==="dark"?"☀️ Light":"🌙 Dark";
}

/* ── Collapsible sections ───────────────────────────────── */
function toggleSection(id){
  const el=document.getElementById(id);
  const btn=el.querySelector(".section-toggle");
  const isOpen=el.classList.contains("open");
  el.classList.toggle("open",!isOpen);
  btn.setAttribute("aria-expanded",String(!isOpen));
}
// open all by default already set via class

/* ── Table sort / filter ────────────────────────────────── */
let sortCol=@@status_col@@,sortAsc=true;
const STATUS_ORDER={NONE:0,PARTIAL:1,FULL:2};
function getStatus(row){return row.getAttribute("data-status")||"";}
(function defaultSort(){
  const tbody=document.getElementById("tableBody");
  const rows=Array.from(tbody.querySelectorAll("tr"));
  rows.sort((a,b)=>(STATUS_ORDER[getStatus(a)]??9)-(STATUS_ORDER[getStatus(b)]??9));
  rows.forEach(r=>tbody.appendChild(r));
  document.querySelectorAll("th")[@@status_col@@].classList.add("sorted-asc");
  updateCount();
})();
function sortTable(col){
  const tbody=document.getElementById("tableBody");
  const rows=Array.from(tbody.querySelectorAll("tr"));
  if(sortCol===col)sortAsc=!sortAsc;else{sortCol=col;sortAsc=true;}
  rows.sort((a,b)=>{
    if(col===@@status_col@@){const av=STATUS_ORDER[getStatus(a)]??9,bv=STATUS_ORDER[getStatus(b)]??9;return sortAsc?av-bv:bv-av;}
    const av=a.cells[col].innerText.trim(),bv=b.cells[col].innerText.trim();
    const an=parseFloat(av),bn=parseFloat(bv);
    const cmp=isNaN(an)||isNaN(bn)?av.localeCompare(bv):an-bn;
    return sortAsc?cmp:-cmp;
  });
  rows.forEach(r=>tbody.appendChild(r));
  document.querySelectorAll("th").forEach((th,i)=>{
    th.classList.remove("sorted-asc","sorted-desc");
    if(i===col)th.classList.add(sortAsc?"sorted-asc":"sorted-desc");
  });
  updateCount();
}
function applyFilters(){
  const search=document.getElementById("search").value.toLowerCase();
  const filter=document.getElementById("filter").value;
  const rows=document.querySelectorAll("#tableBody tr");
  let visible=0;
  rows.forEach(r=>{
    const text=r.innerText.toLowerCase();
    const status=r.getAttribute("data-status")||"";
    const ms=!search||text.includes(search);
    const mf=filter==="all"?true:filter==="uncovered"?status!=="FULL":status===filter;
    const show=ms&&mf;
    r.style.display=show?"":"none";
    if(show)visible++;
  });
  updateCount(visible);
}
function updateCount(n){
  const total=document.querySelectorAll("#tableBody tr").length;
  const shown=n!==undefined?n:total;
  document.getElementById("rowCount").textContent=
    shown===total?`Showing all ${total} decisions`:`Showing ${shown} of ${total} decisions`;
}
const HEADERS=@@headers_js@@;
function exportCSV(){
  const rows=Array.from(document.querySelectorAll("#tableBody tr")).filter(r=>r.style.display!=="none");
  const lines=[HEADERS.join(",")];
  rows.forEach(r=>{const cells=Array.from(r.cells).map(c=>JSON.stringify(c.innerText.trim()));lines.push(cells.join(","));});
  const blob=new Blob([lines.join("\n")],{type:"text/csv"});
  const a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download="coverage.csv";a.click();
}
