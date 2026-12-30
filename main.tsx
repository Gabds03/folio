import {useState, useEffect, FormEvent} from "react"
import {createRoot} from "react-dom/client"
import "./main.css"

type Item = {sku:string, title:string, stock:number, cents:number}
type Report = {orders:number, units:number, revenue:number}
const money = (n:number) => "$" + (n/100).toFixed(2)

async function api(path:string, body?:object) {
  const response = await fetch("/api/"+path, body && {
    method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(body)
  })
  const data = await response.json()
  if (!response.ok) {
    if (response.status===401 && path!=="login") window.dispatchEvent(new Event("expired"))
    throw Error(typeof data.detail==="string" ? data.detail : "Check your input")
  }
  return data
}

function App(){
  const [role, setRole] = useState("")
  const [items,setItems] = useState<Item[]>([])
  const [report,setReport] = useState<Report>()
  const [query,setQuery] = useState("")
  const [revision,refresh] = useState(0)
  const [message,say] = useState("")
  const [busy,setBusy] = useState(false)

  function clear(){
    setRole(""); setItems([]); setReport(undefined); setQuery(""); say("")
  }
  useEffect(()=>{
    window.addEventListener("expired",clear)
    api("me").then(setRole).catch(()=>{})
    return ()=>window.removeEventListener("expired",clear)
  },[])
  useEffect(()=>{
    if(!role) return
    let current=true
    api("items?q="+encodeURIComponent(query)).then(rows=>current && setItems(rows))
      .catch(e=>current && say(e.message))
    return ()=>{current=false}
  },[query,revision,role])
  useEffect(()=>{
    if(role==="manager") api("report").then(setReport).catch(e=>say(e.message))
  },[role,revision])

  async function submit(event:FormEvent<HTMLFormElement>,sku?:string){
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    setBusy(true); say("")
    try{
      if(sku){
        const order = await api("orders",{sku,qty:Number(data.get("qty"))})
        say("Order #"+order.id+" saved · "+sku)
      } else setRole(await api("login",{name:data.get("name"),password:data.get("password")}))
    } catch(e){say((e as Error).message)}
    finally {setBusy(false); refresh(n=>n+1)}
  }

  return <main>
    <header><strong>◩ Folio</strong> / Stationery supply
      {role && <button disabled={busy} onClick={()=>api("logout",{}).then(clear).catch(e=>say(e.message))}>Sign out</button>}
    </header>
    {!role ? <form className="login" onSubmit={e=>submit(e)}>
      <small>LOCAL DEMO</small><h1>Stock desk</h1>
      <label>Staff name<input required name="name" autoComplete="username"/></label>
      <label>Password<input required type="password" name="password" autoComplete="current-password"/></label>
      <button disabled={busy}>Sign in</button>
      <p>clerk / clerk-demo<br/>manager / manager-demo</p>
      <output>{message}</output>
    </form> : <>
    <small>{role.toUpperCase()} WORKSPACE</small><h1>Inventory</h1>
    {role==="manager" && report && <aside>All time · {report.orders} {report.orders===1?"order":"orders"} · {report.units} {report.units===1?"unit":"units"} · {money(report.revenue)} sales</aside>}
    <input type="search" aria-label="Search" placeholder="Search by name or SKU" value={query} onChange={e=>setQuery(e.target.value)}/>
    <output>{message}</output>
    {items.map(i=><form key={i.sku} onSubmit={e=>submit(e,i.sku)}>
      <div><b>{i.title}</b><br/><small>{i.sku} · {money(i.cents)}</small></div>
      <span className={i.stock<=5?"low":""}>{i.stock} left</span>
      <input aria-label={i.title+" quantity"} name="qty" type="number" min="1" max={i.stock} defaultValue="1" required disabled={!i.stock}/>
      <button disabled={!i.stock || busy}>Order</button>
    </form>)}
    {!items.length && <p>No items found.</p>}
    </>}
  </main>
}
createRoot(document.getElementById("root")!).render(<App/>)
