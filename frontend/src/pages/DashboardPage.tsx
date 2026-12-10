import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { Badge, Card, PageHeader } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { api } from "../lib/api";
import type { AccessRequest, Paginated, Server } from "../lib/types";

export function DashboardPage() {
  const { user, isAdmin } = useAuth();

  const serversQuery = useQuery({
    queryKey: ["servers"],
    queryFn: async () => (await api.get<Server[]>("/servers/")).data,
  });

  const jitQuery = useQuery({
    queryKey: ["access-requests"],
    queryFn: async () => (await api.get<Paginated<AccessRequest> | AccessRequest[]>("/access-requests/")).data,
  });

  const servers = serversQuery.data ?? [];
  const jitRaw = jitQuery.data;
  const jitList: AccessRequest[] = Array.isArray(jitRaw) ? jitRaw : jitRaw?.results ?? [];
  const activeJit = jitList.find((r) => r.is_currently_active);

  return (
    <div>
      <PageHeader title={`Salom, ${user?.full_name || user?.email}`} subtitle="Server boshqaruv paneli umumiy ko'rinishi" />

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <div className="text-xs uppercase tracking-wide text-slate-400">Rol</div>
          <div className="mt-2 text-xl font-semibold capitalize">{user?.effective_role}</div>
          {activeJit && <Badge tone="amber">JIT faol</Badge>}
        </Card>
        <Card>
          <div className="text-xs uppercase tracking-wide text-slate-400">Guruh</div>
          <div className="mt-2 text-xl font-semibold">{user?.group_name ?? "—"}</div>
        </Card>
        <Card>
          <div className="text-xs uppercase tracking-wide text-slate-400">Serverlar</div>
          <div className="mt-2 text-xl font-semibold">{servers.length}</div>
        </Card>
        <Card>
          <div className="text-xs uppercase tracking-wide text-slate-400">2FA</div>
          <div className="mt-2 text-xl font-semibold">{user?.totp_enabled ? "Yoqilgan" : "O'chirilgan"}</div>
        </Card>
      </div>

      {activeJit && (
        <div className="mt-4">
          <Card className="border-amber-200 bg-amber-50">
            <div className="text-sm text-amber-800">
              Sizda <b>JIT admin huquqi</b> faol. Tugash vaqti:{" "}
              {activeJit.expires_at ? new Date(activeJit.expires_at).toLocaleString() : "—"}
            </div>
          </Card>
        </div>
      )}

      <div className="mt-6 grid gap-4 sm:grid-cols-2">
        <Card>
          <div className="mb-2 font-semibold">Tezkor havolalar</div>
          <ul className="space-y-1 text-sm">
            <li>
              <Link to="/servers" className="text-brand-600 hover:underline">
                Serverlar ro'yxati
              </Link>
            </li>
            {!isAdmin && (
              <li>
                <Link to="/access-requests" className="text-brand-600 hover:underline">
                  JIT admin huquqi so'rash
                </Link>
              </li>
            )}
            <li>
              <Link to="/profile" className="text-brand-600 hover:underline">
                Profil va 2FA sozlamalari
              </Link>
            </li>
          </ul>
        </Card>
        <Card>
          <div className="mb-2 font-semibold">Ruxsat eslatmasi</div>
          <p className="text-sm text-slate-500">
            Operator faqat o'z guruhidagi serverlarni qayta ishga tushira oladi. Ruxsatlar har doim server
            tomonida majburiy tekshiriladi.
          </p>
        </Card>
      </div>
    </div>
  );
}
