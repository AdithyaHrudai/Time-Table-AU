import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { ArrowRight, ArrowLeft, Table2, Eye, EyeOff } from "lucide-react";
import axios from "axios";

const courses = [
  ["MTH", "Mathematics", "A12", "R. Shah"],
  ["PHY", "Physics", "B04", "A. Roy"],
  ["LAB", "Physics lab", "L02", "A. Roy"],
  ["ENG", "English", "A12", "N. Rao"],
  ["DES", "Design", "Studio", "K. Das"]
];
const week = [0, 3, 1, 4, 2, 1, 4, 0, 3, 2, 3, null, 4, 1, 0];
const days = ["Mon", "Tue", "Wed", "Thu", "Fri"];
const times = ["09:00", "10:40", "13:30"];

function Preview() {
  const [selected, select] = useState(0);
  const [view, change] = useState(0);
  const course = courses[week[selected]];
  return <section className="sample" aria-label="Interactive sample timetable">
    <div className="sample-head">
      <span className="kicker">Sample week</span>
      <div className="switcher">{["Section", "Faculty"].map((label, i) =>
        <button key={label} aria-pressed={view === i} onClick={() => change(i)}>{label}</button>)}</div>
    </div>
    <div className="week-grid">
      <span />{days.map(d => <b key={d}>{d}</b>)}
      {times.map((time, row) => <div key={time} className="contents">
        <b>{time}</b>
        {week.slice(row*5, row*5+5).map((id, col) => {
          const index = row*5+col;
          if (id === null || (view && courses[id][3] !== course[3])) return <span key={col} className="free" />;
          return <button key={col} style={{ animationDelay: index*35+"ms" }}
            className={"tile tile-"+id} aria-pressed={selected === index}
            aria-label={days[col]+" "+time+" "+courses[id][1]}
            onClick={() => select(index)}>{courses[id][0]}<small>{courses[id][2]}</small></button>;
        })}
      </div>)}
    </div>
    <div className="sample-detail" aria-live="polite">
      <strong>{course[1]} · {course[3]}</strong>
      <span>{days[selected%5]} {times[Math.floor(selected/5)]} · {course[2]}</span>
    </div>
    <p>Choose a class, then switch to Faculty to see that teacher’s week.</p>
  </section>;
}

export default function LandingPage({ user, onAccess, themes }) {
  const path = useLocation().pathname;
  const register = path === "/register";
  const navigate = useNavigate();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [visible, show] = useState(false);

  async function access(action, body) {
    setBusy(true);
    setError("");
    try {
      const result = await axios.post("/api/auth/" + action, body);
      onAccess(result.data);
      navigate("/dashboard", { replace: true });
    } catch (e) {
      setError(e.response?.data?.detail || "Couldn’t open your workspace. Please try again.");
    } finally {
      setBusy(false);
    }
  }

  const guest = <button className="guest" disabled={busy} onClick={() => access("guest")}>Continue without account?</button>;
  return <div className="front">
    <header>
      <Link to="/" className="brand"><Table2 />TimetableGenius</Link>
      {themes}
      {user ? <Link to="/dashboard">My workspace →</Link> : <Link className="outline-link" to={path === "/login" ? "/register" : "/login"}>{path === "/login" ? "Create account" : "Log in"}</Link>}
    </header>
    <main>
      <div className="intro">
        {path === "/" ? <>
          <p className="kicker">University scheduling</p>
          <h1>Plan the week.<br/><em>See it fit.</em></h1>
          <p className="lead">Build a timetable around your faculty, labs and sections. Check what fits, resolve clashes and print a copy for every class.</p>
          <div className="actions">
            <Link className="solid" to={user ? "/dashboard" : "/register"}>{user ? "Open workspace" : "Create account"} <ArrowRight size={18}/></Link>
            {!user && guest}
          </div>
        </> : <form key={path} onSubmit={e => {
          e.preventDefault();
          access(register ? "register" : "login", Object.fromEntries(new FormData(e.currentTarget)));
        }}>
          <Link to={user ? "/dashboard" : "/"} className="back"><ArrowLeft size={16}/> Back</Link>
          <h1>{register ? "Create account" : "Welcome back"}</h1>
          <p>{user ? "Keep this guest workspace and access it on other devices." : register ? "Save your sessions and return from any device." : "Log in to open your saved timetables."}</p>
          <label>Username<input name="username" autoComplete="username" required pattern="[A-Za-z0-9_.\-]{3,32}" maxLength={32}/></label>
          {register && <small>3–32 letters, numbers, dots, underscores or hyphens.</small>}
          <label htmlFor="pw">Password</label>
          <div className="pw"><input id="pw" name="password" type={visible ? "text" : "password"} autoComplete={register ? "new-password" : "current-password"} required minLength={12} maxLength={128} />
          <button type="button" aria-label={visible ? "Hide password" : "Show password"} onClick={() => show(!visible)}>{visible ? <EyeOff size={18}/> : <Eye size={18}/>}</button></div>
          {register && <small>Use 12–128 characters. Save your password. There’s no email reset.</small>}
          <button disabled={busy} className="solid">{busy ? "Opening…" : register ? "Create account" : "Log in"} <ArrowRight size={18}/></button>
          {!user && guest}
        </form>}
        {error && <p role="alert">{error}</p>}
        {!user && <p className="guest-note">Guest access lasts up to 7 days in this browser. Create an account before leaving to keep your work.</p>}
      </div>
      <Preview />
    </main>
    <footer>{[["Set the week","Choose teaching days and section sizes."],["Match the faculty","Set availability, preferences and lab loads."],["Review the result","See unplaced classes before exporting PDFs."]].map(([title, desc],i) =>
      <div key={title}><span>0{i+1}</span><div><strong>{title}</strong><p>{desc}</p></div></div>)}</footer>
  </div>;
}
