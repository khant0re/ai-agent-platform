"use strict";
const $ = id => document.getElementById(id);
const fmt = value => new Intl.NumberFormat("en-US").format(value);
const money = value => "₸" + fmt(value);
const compact = value => "₸" + (value >= 1000000 ? (value / 1000000).toFixed(2) + "M" : fmt(value));
function elem(tag, text, className) {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  if (className) el.className = className;
  return el;
}
async function jsonRequest(url, options) {
  const res = await fetch(url, options);
  const data = await res.json();
  if (!res.ok) throw new Error(typeof data.detail === "string" ? data.detail : "Request failed. Check your input.");
  return data;
}
async function init() {
  try {
    const health = await jsonRequest("/api/health");
    $("connection").textContent = "API online";
    if (health.llm_enabled) {
      const opt = $("mode").querySelector('[value="llm"]'); opt.disabled = false; opt.textContent = "LLM agent";
    }
    const data = await jsonRequest("/api/overview");
    const s = data.summary;
    $("revenue").textContent = compact(s.revenue); $("revenue").title = money(s.revenue);
    $("orders").textContent = fmt(s.orders); $("average").textContent = money(s.average_order);
    $("units").textContent = fmt(s.units);
    const max = Math.max(...data.monthly.map(r => r.revenue));
    const first = data.monthly[0], last = data.monthly.at(-1);
    const delta = (last.revenue / first.revenue - 1) * 100;
    $("trend").textContent = (delta >= 0 ? "+" : "") + delta.toFixed(1) + "% Jan→Jun";
    $("chart").setAttribute("aria-label", data.monthly.map(r => r.month + ": " + money(r.revenue)).join("; "));
    data.monthly.forEach(r => {
      const col = elem("div", undefined, "bar-col"), track = elem("div", undefined, "bar-track"), bar = elem("div", undefined, "bar");
      bar.style.height = (r.revenue / max * 95) + "%";
      col.title = r.month + ": " + money(r.revenue);
      track.append(bar); col.append(track, elem("small", new Date(r.month + "-01T00:00:00Z").toLocaleDateString("en", { month:"short",timeZone:"UTC"})));
      $("chart").append(col);
    });
    data.products.slice(0, 3).forEach((p,i) => {
      const row=elem("div",undefined,"rank-row");
      row.append(elem("span",String(i+1),"rank-number"),elem("strong",p.name),elem("span",compact(p.revenue)));
      $("ranking").append(row);
    });
  } catch(e) {
    $("connection").textContent = "Unavailable";
    $("overview-error").textContent = e.message;
  }
}
let busy=false; const initialIntro=$("intro").cloneNode(true);
function addMessage(type,text) {
  const div=elem("div",undefined,"message "+type);
  div.append(elem("p",type==="user"?"You":"Atlas","tag"),elem("p",text));
  $("conversation").append(div); $("conversation").scrollTop=$("conversation").scrollHeight;
  return div;
}
function renderTrace(parent, item) {
  const details=elem("details",undefined,"trace");
  details.append(elem("summary","MCP · "+item.tool),elem("pre",JSON.stringify({arguments:item.arguments,result:item.result},null,2)));
  parent.append(details);
  if (Array.isArray(item.result.rows) && item.result.rows.length) {
    const wrapper=elem("div",undefined,"table-wrap"), table=elem("table"), head=elem("thead"), hr=elem("tr");
    const group=item.result.group || "month";
    [group,"Revenue","Orders"].forEach(t=>hr.append(elem("th",t))); head.append(hr); table.append(head);
    const body=elem("tbody");
    item.result.rows.forEach(r=>{const tr=elem("tr");tr.append(elem("td",r.name||r.month),elem("td",money(r.revenue),"num"),elem("td",fmt(r.orders),"num"));body.append(tr);});
    table.append(body);wrapper.append(table);parent.append(wrapper);
  }
}
async function ask(q) {
  q=q.trim();
  if(!q||busy)return;
  busy=true; $("send").disabled=true; $("clear").disabled=true; $("mode").disabled=true;
  $("intro")?.remove(); addMessage("user",q); $("question").value="";
  const pending=addMessage("agent","Running analytics tools…");
  pending.classList.add("pending");
  try {
    const result=await jsonRequest("/api/ask",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({question:q,mode:$("mode").value})});
    pending.remove();
    const message=addMessage("agent",result.answer);
    result.trace.forEach(item=>renderTrace(message,item));
  } catch(e) {
    pending.remove(); const msg=addMessage("agent",e.message); msg.classList.add("error");
  } finally {
    busy=false;$("send").disabled=false;$("clear").disabled=false;$("mode").disabled=false;
    $("conversation").scrollTop=$("conversation").scrollHeight;
  }
}
$("ask-form").addEventListener("submit",e=>{e.preventDefault();ask($("question").value);});
$("question").addEventListener("keydown",e=>{if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();ask($("question").value);}});
$("conversation").addEventListener("click",e=>{const b=e.target.closest("[data-question]");if(b)ask(b.dataset.question);});
$("clear").addEventListener("click",()=>{if(!busy){$("conversation").replaceChildren(initialIntro.cloneNode(true));$("question").value="";}});
$("mode").addEventListener("change",()=>{$("mode-description").textContent=$("mode").value==="llm"?"Configured LLM · bounded MCP tool calls":"Deterministic demo · no API key required";});
init();
