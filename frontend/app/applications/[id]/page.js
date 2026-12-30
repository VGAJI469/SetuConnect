"use client";
import {useEffect, useState} from "react";
import {useParams} from "next/navigation";
import {api} from "../../lib";

export default function Tracking() {
  const {id} = useParams();
  const [record, setRecord] = useState(null);
  const [events, setEvents] = useState([]);
  const [error, setError] = useState("");
  useEffect(()=>{
    let active = true;
    async function refresh() {
      try {
        const [r, a] = await Promise.all([api("/applications/" + id), api("/applications/" + id + "/audit")]);
        if (active) {setRecord(r); setEvents(a); setError("")}
      } catch(e) {if(active) setError(e.message)}
    }
    refresh(); const timer = setInterval(refresh, 5000);
    return ()=>{active=false; clearInterval(timer)};
  }, [id]);
  return <>
    <div className="eyebrow">BUSINESS SERVICES / TRACKING</div>
    <h1>Application status</h1>
    <p className="lead">Follow department decisions and the activity history in one place.</p>
    {error && <div className="error" role="alert">{error}</div>}
    {!record ? <p>Loading application…</p> : <>
      <section className="card">
        <div className="eyebrow">{record.business_ref}</div>
        <h2>{record.form.business_name}</h2><span className="badge">{record.status.replaceAll("_", " ")}</span>
        <div className="departments">{Object.entries(record.departments).map(([name, value])=><div className="recipient" key={name}>
          <h3>{name} department</h3><span className="badge">{value.status.replaceAll("_", " ")}</span>
          <p className="muted">Attempts: {value.attempts}</p>
          {value.demo_invoice && <p className="muted">Demo invoice · ₹{value.demo_invoice.amount}</p>}
        </div>)}</div>
      </section>
      <section className="card"><h2>Activity and data access</h2>
        {events.map((event, i)=><div className="fieldrow" key={i}><div><strong>{event.event.replaceAll("_", " ")}</strong>
          {event.details.department && <div className="muted">{event.details.department} department</div>}</div>
          <time>{new Date(event.created_at).toLocaleString()}</time></div>)}
      </section>
    </>}
    <a className="back" href="/">← Start another application</a>
  </>;
}
