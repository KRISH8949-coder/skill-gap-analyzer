import { useState, useEffect } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";

const SAMPLE = "We are hiring a software engineering intern with Python, FastAPI, React, PostgreSQL, Docker, AWS, Git and data structures. CI/CD and REST API design are a plus.";
const get = k => { try { return JSON.parse(localStorage.getItem(k)); } catch { return null; } };
const put = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch {} };
const Logo = ({ size = 32 }) => <svg width={size} height={size} viewBox="0 0 40 40" aria-hidden="true"><rect width="40" height="40" rx="11" fill="#4f46e5"/><circle cx="18" cy="18" r="9" fill="none" stroke="#fff" strokeWidth="3"/><path d="M25 25l7 7M14 20l3-4 3 2 3-5" fill="none" stroke="#fff" strokeWidth="3" strokeLinecap="round"/></svg>;
const Chips = ({ items, kind }) => <div className="chips">{items.length ? items.map(s => <span key={s} className={kind}>{s}</span>) : <em>None</em>}</div>;

function App() {
  const [user, setUser] = useState(() => get("user")), [tab, setTab] = useState("Analyze"), [mode, setMode] = useState("login");
  const [out, setOut] = useState(null), [hist, setHist] = useState([]), [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false), [job, setJob] = useState(""), [file, setFile] = useState(null), [done, setDone] = useState({});

  const signOut = () => { put("user", null); setUser(null); setOut(null); setHist([]); setFile(null); setJob(""); setTab("Analyze"); };
  async function api(path, options = {}) {
    const r = await fetch("/api/" + path, { ...options, headers: { ...options.headers, ...(user && { Authorization: "Bearer " + user.token }) } }).catch(() => { throw Error("Server not reachable"); });
    const d = await r.json().catch(() => ({}));
    if (r.status === 401 && user) signOut();
    if (!r.ok) throw Error(typeof d.detail === "string" ? d.detail : "Check your inputs (password needs 8+ characters)");
    return d;
  }
  const run = async fn => { setBusy(true); setMsg(""); try { await fn(); } catch (e) { setMsg(e.message); } setBusy(false); };
  const go = t => { setTab(t); setMsg(""); if (t === "History") run(async () => setHist(await api("history"))); };
  useEffect(() => setDone(user ? get("done:" + user.email) || {} : {}), [user]);

  const auth = e => { e.preventDefault(); const body = JSON.stringify(Object.fromEntries(new FormData(e.target)));
    run(async () => { const u = await api(mode, { method: "POST", headers: { "Content-Type": "application/json" }, body }); put("user", u); setUser(u); }); };
  const submit = e => { e.preventDefault(); if (!file) return setMsg("Please upload your resume");
    const body = new FormData(); body.append("resume", file); body.append("job", job); setOut(null);
    run(async () => setOut(await api("analyze", { method: "POST", body }))); };
  const toggle = (s, v) => { const d = { ...done, [s]: v }; setDone(d); put("done:" + user.email, d); };
  const report = h => run(async () => {
    const r = await fetch(`/api/history/${h.id}/pdf`, { headers: { Authorization: "Bearer " + user.token } });
    if (r.status === 401) signOut();
    if (!r.ok) throw Error(r.status === 401 ? "Please log in to download" : "Download failed. Restart the backend and try again.");
    const url = URL.createObjectURL(await r.blob()), a = document.createElement("a");
    a.href = url; a.download = `analyze.it-${(h.name || "report").replace(/\s+/g, "-")}.pdf`;
    document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(url), 10000);
  });
  return <>
    <nav><b onClick={() => go("Analyze")}><Logo /> analyze.it</b><div>
      {(user ? ["Analyze", "History", "Account", "Privacy"] : ["Analyze", "Privacy"]).map(t => <button key={t} className={tab === t ? "on" : ""} onClick={() => go(t)}>{t}</button>)}
    </div></nav>
    <main key={tab}>
      {tab === "Analyze" && <header><Logo size={76} /><h1>Land the interview with a <span>sharper resume</span></h1><p>Upload your resume, paste a job description and get your match score, skill gaps and a plan to close them.</p></header>}
      {msg && <p role="alert" className="alert">{msg}</p>}
      {tab === "Privacy" ? <section className="card"><h2>Privacy</h2><p>We store your email, a hashed password and your reports (your name as read from the resume, file name, score, skills and checks). Your resume file and job descriptions are not saved. Delete single reports in History, or everything in Account. Your login and roadmap ticks are kept in this browser.</p></section>
      : !user ? <form className="card auth" onSubmit={auth}>
        <h2>{mode === "login" ? "Welcome back" : "Create your account"}</h2>
        <input name="email" type="email" placeholder="Email" autoComplete="email" required />
        <input name="password" type="password" placeholder="Password (8+ characters)" minLength="8" required />
        <button className="primary" disabled={busy}>{mode === "login" ? "Log in" : "Sign up"}</button>
        <button type="button" onClick={() => setMode(mode === "login" ? "register" : "login")}>{mode === "login" ? "New here? Create an account" : "Have an account? Log in"}</button>
      </form>
      : tab === "Account" ? <section className="card"><h2>Account</h2><p>{user.email}</p><div className="row">
        <button onClick={() => run(async () => { await api("logout", { method: "POST" }); signOut(); })}>Log out</button>
        <button onClick={e => e.target.dataset.sure ? run(async () => { await api("account", { method: "DELETE" }); signOut(); }) : (e.target.dataset.sure = 1, e.target.textContent = "Click again to delete everything")}>Delete account</button></div></section>
      : tab === "History" ? <section className="card"><h2>Your history</h2>{!hist.length && <p>No reports yet.</p>}
        {hist.map(h => <div className="step" key={h.id}><span><b>{h.score}%</b> · {h.file} · {h.date}</span><span>
          <button onClick={() => { setOut(h); go("Analyze"); }}>Open</button> <button onClick={() => report(h)}>PDF</button> <button onClick={() => run(async () => { await api("history/" + h.id, { method: "DELETE" }); setHist(hist.filter(x => x.id !== h.id)); if (out?.id === h.id) setOut(null); })}>Delete</button></span></div>)}</section>
      : <>
        <form className="card" onSubmit={submit}>
          <label className={"drop" + (busy ? " scan" : "")} onDragOver={e => e.preventDefault()} onDrop={e => { e.preventDefault(); setFile(e.dataTransfer.files[0]); }}>
            <i>{file ? "✅" : "⬆"}</i>{file ? file.name : "Drop your resume (PDF, up to 5 MB) or click to browse"}
            <input type="file" accept=".pdf" hidden onChange={e => setFile(e.target.files[0])} /></label>
          <textarea rows="6" required minLength="30" maxLength="10000" value={job} onChange={e => setJob(e.target.value)} placeholder="Paste the job description" />
          <div className="row"><button className="primary" disabled={busy}>{busy ? "Analyzing…" : "Analyze resume"}</button><button type="button" onClick={() => setJob(SAMPLE)}>Use sample job</button></div>
        </form>
        {out && <>
          <div className="grid"><section className="card center"><div className="ring" style={{ "--p": out.score }}><b>{out.score}%</b></div><p>Match score</p></section>
            <section className="card"><h3>Matched skills</h3><Chips items={out.matched} kind="good" /><h3>Missing skills</h3><Chips items={out.missing} kind="bad" /></section></div>
          <section className="card"><h3>Resume health check</h3>{out.checks.map(([n, ok]) => <div className="step" key={n}><span>{n}</span><b>{ok ? "✅" : "❌"}</b></div>)}</section>
          <section className="card"><h3>Learning roadmap and interview practice</h3>
            {out.missing.map((s, i) => <details key={s}><summary><input type="checkbox" aria-label={"Done " + s} checked={!!done[s]} onChange={e => toggle(s, e.target.checked)} /> Week {i + 1}: {s}</summary>
              <p>Practise: What problem does {s} solve? Where have you used it? What is one trade-off?</p>
              <a href={"https://www.youtube.com/results?search_query=" + encodeURIComponent(s + " tutorial")} target="_blank" rel="noreferrer">Find tutorials ↗</a></details>)}
            <p><button className="primary" disabled={busy} onClick={() => report(out)}>Download PDF report</button></p></section>
        </>}
      </>}
    </main>
    <footer>Built by Krish · <a href="https://x.com/KrishDevX" target="_blank" rel="noreferrer">DM me on X @KrishDevX</a><br />© 2026 Krish Chotia. All rights reserved.</footer>
  </>;
}
createRoot(document.getElementById("root")).render(<App />);
