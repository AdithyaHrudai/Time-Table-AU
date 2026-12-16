import { Fragment, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, CheckCircle2, CircleAlert, FlaskConical, RotateCcw, Table2, Users, Clock3, FileText } from "lucide-react";
import "./university-home.css";

const sections = ["CSE · A", "CSE · B", "ECE · A", "ECE · B"];
const periods = ["09:00", "10:40", "13:30"];
// A small, illustrative Tuesday. The same teacher starts in two sections.
const classes = [
  ["Algorithms", "Rao", 0], ["Calculus", "Shah", 1], ["OS Lab", "Das", 2],
  ["Algorithms", "Rao", 0], ["Networks", "Roy", 3],
  ["Circuits", "Sen", 4], ["DSP Lab", "Lee", 2], ["Calculus", "Shah", 1],
  ["Signals", "Roy", 3], ["Circuits", "Sen", 4], ["DSP Lab", "Lee", 2]
];
const positions = [0,1,2,3,5,6,7,8,9,10,11];

function DayPlan() {
  const [stage, setStage] = useState(() =>
    window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "done" : "start");
  const [teacher, setTeacher] = useState(null);
  const solved = stage === "done";
  const load = classes.filter(c => c[1] === teacher).length;

  useEffect(() => {
    if (solved) return;
    const timer = setTimeout(() => setStage("done"), 3000);
    return () => clearTimeout(timer);
  }, [solved]);

  function replay() {
    setTeacher(null);
    setStage(solved ? "start" : "done");
  }

  return <section className="day-plan" aria-label="Interactive timetable example">
    <div className="day-title">
      <h2>Tuesday</h2><span>Sample timetable</span>
      <button onClick={replay} className="day-replay">
        {solved ? <RotateCcw size={15}/> : <ArrowRight size={16}/>}
        {solved ? "Replay clash" : "Resolve now"}
      </button>
    </div>
    <div className="day-stats">
      <span><Users/>4 sections</span><span><FlaskConical/>3 labs</span><span><Clock3/>3 periods</span>
    </div>
    <div className="day-matrix" aria-label="Select a class to highlight its teacher">
      <b>Section</b>{periods.map(time => <b key={time}>{time}</b>)}
      {sections.map((section,row) => <Fragment key={section}>
        <strong style={{gridRow:row+2,gridColumn:1}}>{section}</strong>
        {periods.map((time,col) => <i key={time} style={{gridRow:row+2,gridColumn:col+2}}/>)}
      </Fragment>)}
      {classes.map(([subject, name, color], i) => {
        const slot = positions[i];
        const moved = solved && i === 3;
        const clash = !solved && name === "Rao";
        const row = Math.floor(slot / 3);
        return <button key={i} style={{gridRow:row+2,gridColumn:slot%3+2,"--delay":i*42+"ms"}}
          aria-label={sections[row]+", "+periods[slot%3+Number(moved)]+", "+subject+", Dr. "+name}
          className={["course", "course-"+color, moved && "rescheduled", clash && "overlap",
            teacher && teacher !== name && "faded"].filter(Boolean).join(" ")}
          aria-pressed={teacher === name}
          onClick={() => setTeacher(teacher === name ? null : name)}>
          <span>{subject}</span><small>Dr. {name}</small>
        </button>;
      })}
    </div>
    <div className={"day-result " + (solved ? "clear" : "clashed")} role="status">
      {solved ? <CheckCircle2/> : <CircleAlert/>}
      <div key={stage}><strong>{solved ? "Clash resolved" : "Double booking at 09:00"}</strong>
      <p>{solved ? "CSE B moves to 10:40. Dr. Rao can teach both sections." : "Dr. Rao is due to teach CSE A and CSE B at the same time."}</p></div>
    </div>
    <div className="day-hint">{teacher ?
      <button onClick={() => setTeacher(null)}>Dr. {teacher} · {load} {load === 1 ? "class" : "classes"} · Show everyone ×</button>
      : "Select a class to highlight that lecturer’s day."}</div>
  </section>;
}

function Campus() {
  return <svg className="campus" aria-hidden="true" viewBox="0 0 1440 132" preserveAspectRatio="xMidYMax slice" fill="none" stroke="currentColor">
    <defs>
      <pattern id="colonnade" width="36" height="76" y="56" patternUnits="userSpaceOnUse">
        <path d="M2 76V10H34V76M7 76V34a11 11 0 0 1 22 0V76M0 4H36M0 14H36M7 39H29M18 23V76M7 58H29"/>
      </pattern>
      <g id="elm"><path d="M0 130V79m0 29-12-13m12 4 8-12M-5 116C-31 111-26 87-18 78Q-18 55 0 49Q18 55 18 78C26 87 31 111 5 116"/></g>
      <g id="quad"><path d="M0 132V53H475V132Z" fill="url(#colonnade)"/><path d="M-4 53H480L449 38H28ZM0 56H475M35 38V30H47V38M402 38V30H414V38"/></g>
    </defs>
    <g strokeWidth="1.25">
      <use href="#quad" x="119" y="16"/><use href="#quad" x="846" y="16"/>
      <path d="M594 132V59H846V132M581 59 720 18 859 59ZM612 54H828L720 24ZM584 64H856M594 71H846M594 124H846M590 129H850"/>
      <circle cx="720" cy="42" r="9"/><path d="M720 36V42L725 45M720 18V0L744 5 720 11"/>
      {[607,639,671,759,791,823].map(x=><path key={x} transform={"translate("+x+" 71)"} d="M0 0H10V4H8V49H10V53H0V49H2V4H0Z"/>)}
      <path d="M700 123V98A20 20 0 0 1 740 98V123M700 99H740M720 78V124"/>
      {[17,72,102,1372,1404,1436].map(x=><use key={x} x={x} href="#elm"/>)}
      <path d="M0 131H1440"/>
    </g>
    <g className="birds"><path d="M448 19q7-2 11 4 1-7 10-8m-47 14q5-2 8 3 2-6 8-6m33 5q5-2 8 3 2-6 8-6"/></g>
  </svg>;
}

const steps = [
  [Table2, "Set up the department", "Choose teaching days, years and section sizes. Add the lectures and lab periods each subject needs."],
  [Users, "Match classes to faculty", "Record who teaches each subject, when they’re available and which sections they prefer."],
  [FileText, "Review and share", "Generate a draft, check teaching loads and see what couldn’t fit. Export PDFs for faculty and sections."]
];

export default function UniversityHome({user, themes, guest, error}) {
  return <div className="uni-home">
    <div className="uni-cover">
      <header className="uni-wrap uni-header">
        <Link to="/" className="brand"><Table2/>TimetableGenius</Link>
        <a href="#workflow" className="uni-how">How it works</a>
        {themes}
        <Link className="uni-login" to={user ? "/dashboard" : "/login"}>{user ? "Workspace" : "Log in"} <ArrowRight size={16}/></Link>
      </header>
      <main className="uni-wrap uni-hero">
        <div className="uni-copy">
          <div className="uni-label">University timetable generator</div>
          <h1>Every section.<br/>Every lab.<br/><em>One timetable.</em></h1>
          <p>Turn subject requirements, lab batches and faculty availability into a weekly timetable for your department. Check faculty workloads and catch clashes before sharing the schedule.</p>
          <div className="uni-actions">
            <Link className="uni-go" to={user ? "/dashboard" : "/register"}>{user ? "Open workspace" : "Create account"} <ArrowRight size={19}/></Link>
            {!user && guest}
          </div>
          {error && <p role="alert">{error}</p>}
          {!user && <small>Guest access lasts up to 7 days in this browser.</small>}
        </div>
        <DayPlan/>
      </main>
      <Campus/>
    </div>
    <section id="workflow" className="uni-wrap uni-guide">
      <div className="uni-label">How it works</div>
      <h2>From course lists to a teaching week</h2>
      <p>Keep a separate session for each department or term. Each one has its own faculty, subjects and timetable.</p>
      <ol>{steps.map(([Icon, heading, copy],i) => <li key={heading}>
        <div><Icon size={28} strokeWidth={1.6}/><span>0{i+1}</span></div>
        <h3>{heading}</h3><p>{copy}</p>
      </li>)}</ol>
    </section>
  </div>;
}
