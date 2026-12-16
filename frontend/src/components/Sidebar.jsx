import { useState } from "react";
import { Link, useLocation, useParams } from "react-router-dom";
import {
  Menu, X, LogOut, LayoutDashboard, Users, BookOpen,
  GraduationCap, ListChecks, Table2, Settings, ChevronRight
} from "lucide-react";
import { cn } from "@/lib/utils";

export const Sidebar = ({ sessionName, user, logout }) => {
  const [open, setOpen] = useState(false);
  const location = useLocation();
  const { sessionId } = useParams();

  const mainNavItems = [
    { icon: LayoutDashboard, label: "Dashboard", path: "/dashboard" }
  ];

  const sessionNavItems = sessionId ? [
    { icon: Settings, label: "Session Setup", path: `/session/${sessionId}/setup` },
    { icon: GraduationCap, label: "Sections", path: `/session/${sessionId}/sections` },
    { icon: BookOpen, label: "Subjects", path: `/session/${sessionId}/subjects` },
    { icon: Users, label: "Faculty", path: `/session/${sessionId}/faculty` },
    { icon: ListChecks, label: "Faculty Choices", path: `/session/${sessionId}/faculty-choices` },
    { icon: Table2, label: "Timetable", path: `/session/${sessionId}/timetable` }
  ] : [];

  const isActive = (path) => location.pathname === path;

  return (
    <>
    <button className="nav-toggle" aria-expanded={open} onClick={() => setOpen(!open)}>{open ? <X/> : <Menu/>} TimetableGenius</button>
    {open && <button className="shade" aria-label="Close navigation" onClick={() => setOpen(false)} />}
    <aside data-open={open} className="sidebar w-64 flex flex-col fixed left-0 top-0 bottom-0 z-40">
      <div className="p-6 border-b border-white/10">
        <Link to="/" className="flex items-center gap-2">
          <Table2 className="w-7 h-7 text-amber-200" />
          <span className="font-serif text-xl font-bold text-white">TimetableGenius</span>
        </Link>
      </div>

      <nav className="flex-1 p-4 space-y-2 overflow-y-auto">
        {mainNavItems.map((item) => (
          <Link
            key={item.path}
            to={item.path}
            className={cn("sidebar-link", isActive(item.path) && "active")}
            data-testid={`nav-${item.label.toLowerCase().replace(' ', '-')}`}
          >
            <item.icon className="w-5 h-5" />
            <span>{item.label}</span>
          </Link>
        ))}

        {sessionId && (
          <>
            <div className="pt-4 pb-2">
              <div className="flex items-center gap-2 px-3 py-2">
                <ChevronRight className="w-4 h-4 text-slate-400" />
                <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">
                  {sessionName || "Current Session"}
                </span>
              </div>
            </div>
            {sessionNavItems.map((item, index) => (
              <Link
                key={item.path}
                to={item.path}
                className={cn("sidebar-link", isActive(item.path) && "active")}
                data-testid={`nav-${item.label.toLowerCase().replace(/ /g, '-')}`}
              >
                <item.icon className="w-5 h-5" />
                <span>{item.label}</span><small className="ml-auto opacity-60">0{index+1}</small>
              </Link>
            ))}
          </>
        )}
      </nav>

      <div className="p-4 border-t border-white/10">
        <div className="account">
          <strong className="truncate">{user.name}</strong>
          {user.guest && <Link to="/register">Create account to keep work →</Link>}
          <button onClick={logout}><LogOut size={16}/>{user.guest ? "Leave guest workspace" : "Log out"}</button>
        </div>
      </div>
    </aside>
    </>
  );
};

export default Sidebar;
