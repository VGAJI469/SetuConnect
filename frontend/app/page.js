"use client";
import {useState} from "react";
import {useRouter} from "next/navigation";
import {post} from "./lib";

const initial = {owner_name: "", business_name: "", address: "", food_category: ""};
const fields = [
  ["owner_name", "Owner name", "Riya Example"],
  ["business_name", "Business name", "Example Tea Kitchen"],
  ["address", "Business address", "12 Demo Street"],
  ["food_category", "Food category", "Tea and snacks"]
];
export default function Home() {
  const router = useRouter();
  const [form, setForm] = useState(initial);
  const [ref, setRef] = useState("");
  const [id, setId] = useState(null);
  const [recipients, setRecipients] = useState(null);
  const [approved, setApproved] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function review(e) {
    e.preventDefault(); setError(""); setBusy(true);
    try {
      let applicationId = id;
      if (!applicationId) {
        const draft = await post("/applications", {business_ref: ref, form});
        applicationId = draft.id; setId(draft.id);
      } else {
        const {api} = await import("./lib");
        await api("/applications/" + applicationId, {method: "PUT", body: JSON.stringify(form)});
      }
      const {api} = await import("./lib");
      const result = await api("/applications/" + applicationId + "/consent-preview");
      setRecipients(result.recipients); setApproved(false);
    } catch (e) {setError(e.message)} finally {setBusy(false)}
  }
  async function submit() {
    setError(""); setBusy(true);
    try {
      await post("/applications/" + id + "/consent", {approved, recipients});
      await post("/applications/" + id + "/submit");
      router.push("/applications/" + id);
    } catch (e) {setError(e.message)} finally {setBusy(false)}
  }
  return <>
    <div className="eyebrow">BUSINESS SERVICES / FOOD BUSINESS</div>
    <h1>Open a food business</h1>
    <p className="lead">Enter fictional business details once, review what each department receives, and track the journey.</p>
    <div className="steps"><span className={!recipients ? "active" : ""}>01 · Business form</span><span className={recipients ? "active" : ""}>02 · Consent review</span><span>03 · Tracking</span></div>
    <section className="card">
      {error && <div role="alert" className="error">{error}</div>}
      {!recipients ? <form onSubmit={review}>
        <h2>Business details</h2><p className="muted">Use fictional information only.</p>
        <label>Business reference<input required disabled={!!id} value={ref} onChange={e=>setRef(e.target.value)} placeholder="DEMO-001" /></label>
        {fields.map(([key, label, placeholder])=><label key={key}>{label}<input required value={form[key]} placeholder={placeholder} onChange={e=>setForm({...form, [key]: e.target.value})}/></label>)}
        <button disabled={busy}>Review data sharing →</button>
      </form> : <div>
        <h2>Review data sharing</h2><p className="muted">Each department receives only the details shown below.</p>
        {Object.entries(recipients).map(([dept, values])=><div className="recipient" key={dept}>
          <h3>{dept} department</h3>
          {Object.entries(values).map(([key, value])=><div className="fieldrow" key={key}><span>{key.replaceAll("_"," ")}</span><strong>{value}</strong></div>)}
        </div>)}
        <label className="check"><input type="checkbox" checked={approved} onChange={e=>setApproved(e.target.checked)}/> I approve sharing these details with the listed departments.</label>
        <div className="actions"><button className="secondary" onClick={()=>{setRecipients(null);setError("")}}>Edit details</button><button disabled={!approved || busy} onClick={submit}>Approve and submit →</button></div>
      </div>}
    </section>
  </>;
}
