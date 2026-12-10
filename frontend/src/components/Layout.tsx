import { NavLink, Outlet, useNavigate } from "react-router-dom";
import type { ReactNode } from "react";
import { useAuth } from "../context/AuthContext";
import { Badge, Button, cn } from "./ui";

function NavItem({ to, children, end }: { to: string; children: ReactNode; end?: boolean }) {
  return (
    <NavLink
      to={to}
      end={end}
      className={({ isActive }) =>
        cn(
          "flex items-center gap-2 rounded-lg px-3 py-2 text-sm font-medium transition",
          isActive ? "bg-brand-600 text-white" : "text-slate-600 hover:bg-slate-100"
        )
      }
    >
      {children}
    </NavLink>
  );
}

export function Layout() {
  const { user, logout, isAdmin, can } = useAuth();
  const navigate = useNavigate();

  const onLogout = async () => {
    await logout();
    navigate("/login");
  };

  const roleLabel = user?.effective_role ?? user?.role ?? "—";
  const roleTone = roleLabel === "admin" ? "red" : roleLabel === "operator" ? "blue" : "slate";

  return (
    <div className="flex min-h-screen">
      <aside className="hidden w-64 shrink-0 flex-col border-r border-slate-200 bg-white p-4 md:flex">
        <div className="mb-6 flex items-center gap-2 px-2">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-brand-600 text-white">S</div>
          <div>
            <div className="text-sm font-semibold text-slate-900">Server Panel</div>
            <div className="text-xs text-slate-400">Foydalanishlar boshqaruvi</div>
          </div>
        </div>

        <nav className="flex flex-col gap-1">
          <NavItem to="/dashboard">Boshqaruv paneli</NavItem>
          <NavItem to="/servers">Serverlar</NavItem>
          {can(["operator", "admin"]) && <NavItem to="/access-requests">JIT so'rovlar</NavItem>}
          {isAdmin && <NavItem to="/users">Foydalanuvchilar</NavItem>}
          {isAdmin && <NavItem to="/groups">Guruhlar</NavItem>}
          {isAdmin && <NavItem to="/audit">Audit jurnali</NavItem>}
          <NavItem to="/profile">Profil</NavItem>
        </nav>

        <div className="mt-auto rounded-lg bg-slate-50 p-3 text-xs text-slate-500">
          <div className="mb-1 font-medium text-slate-700">{user?.full_name || user?.email}</div>
          <div className="mb-2 break-all">{user?.email}</div>
          <Badge tone={roleTone as any}>{roleLabel}</Badge>
          {user?.group_name && <div className="mt-2">Guruh: {user.group_name}</div>}
        </div>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center justify-between border-b border-slate-200 bg-white px-6 py-3">
          <div className="text-sm text-slate-500 md:hidden">Server Panel</div>
          <div className="ml-auto flex items-center gap-3">
            <span className="hidden text-sm text-slate-500 sm:inline">{user?.email}</span>
            <Button variant="secondary" size="sm" onClick={onLogout}>
              Chiqish
            </Button>
          </div>
        </header>
        <main className="flex-1 p-6">
          <div className="mx-auto max-w-6xl">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  );
}
