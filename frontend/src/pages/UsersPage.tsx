import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Alert, Badge, Button, Card, Empty, PageHeader, Select, Spinner } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { api, ensureCsrf, getApiError } from "../lib/api";
import type { Group, Paginated, Role, User } from "../lib/types";

interface SessionInfo {
  id: number;
  session_key: string;
  ip_address: string | null;
  user_agent: string;
  created_at: string;
  last_seen: string;
}

export function UsersPage() {
  const { user: me } = useAuth();
  const qc = useQueryClient();
  const [error, setError] = useState("");
  const [sessionsFor, setSessionsFor] = useState<number | null>(null);

  const usersQuery = useQuery({
    queryKey: ["users"],
    queryFn: async () => {
      const data = (await api.get<Paginated<User> | User[]>("/users/")).data;
      return Array.isArray(data) ? data : data.results;
    },
  });

  const rolesQuery = useQuery({
    queryKey: ["roles"],
    queryFn: async () => (await api.get<Role[]>("/roles/")).data,
  });

  const groupsQuery = useQuery({
    queryKey: ["groups"],
    queryFn: async () => {
      const data = (await api.get<Paginated<Group> | Group[]>("/groups/")).data;
      return Array.isArray(data) ? data : data.results;
    },
  });

  const sessionsQuery = useQuery({
    queryKey: ["sessions", sessionsFor],
    enabled: sessionsFor !== null,
    queryFn: async () =>
      (await api.get<{ sessions: SessionInfo[] }>(`/users/${sessionsFor}/sessions/`)).data.sessions,
  });

  const roleMutation = useMutation({
    mutationFn: async ({ id, role }: { id: number; role: string }) => {
      await ensureCsrf();
      return api.patch(`/users/${id}/role/`, { role });
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ["users"] }),
    onError: (err) => setError(getApiError(err)),
  });

  const groupMutation = useMutation({
    mutationFn: async ({ id, group }: { id: number; group: number | null }) => {
      await ensureCsrf();
      return api.patch(`/users/${id}/group/`, { group });
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ["users"] }),
    onError: (err) => setError(getApiError(err)),
  });

  const blockMutation = useMutation({
    mutationFn: async ({ id, is_active }: { id: number; is_active: boolean }) => {
      await ensureCsrf();
      return api.post(`/users/${id}/block/`, { is_active });
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ["users"] }),
    onError: (err) => setError(getApiError(err)),
  });

  const users = usersQuery.data ?? [];
  const roles = rolesQuery.data ?? [];
  const groups = groupsQuery.data ?? [];

  return (
    <div>
      <PageHeader title="Foydalanuvchilar" subtitle="Rol/guruh berish, bloklash, faol sessiyalar (C5)" />
      {error && (
        <div className="mb-4">
          <Alert kind="error">{error}</Alert>
        </div>
      )}

      <Card className="p-0">
        {usersQuery.isLoading ? (
          <div className="p-6">
            <Spinner />
          </div>
        ) : users.length === 0 ? (
          <div className="p-6">
            <Empty>Foydalanuvchilar yo'q.</Empty>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="border-b border-slate-200 text-left text-xs uppercase text-slate-400">
                <tr>
                  <th className="px-4 py-3">Email</th>
                  <th className="px-4 py-3">Guruh</th>
                  <th className="px-4 py-3">Rol</th>
                  <th className="px-4 py-3">Holat</th>
                  <th className="px-4 py-3">Amallar</th>
                </tr>
              </thead>
              <tbody>
                {users.map((u) => {
                  const isSelf = u.id === me?.id;
                  return (
                    <tr key={u.id} className="border-b border-slate-100 last:border-0">
                      <td className="px-4 py-3">
                        <div className="font-medium">{u.email}</div>
                        <div className="text-xs text-slate-400">{u.full_name || "-"}</div>
                      </td>
                      <td className="px-4 py-3">
                        <Select
                          value={u.group == null ? "" : String(u.group)}
                          onChange={(e) => {
                            setError("");
                            const v = e.target.value;
                            groupMutation.mutate({ id: u.id, group: v === "" ? null : Number(v) });
                          }}
                          className="w-40"
                        >
                          <option value="">-</option>
                          {groups.map((g) => (
                            <option key={g.id} value={g.id}>
                              {g.name}
                            </option>
                          ))}
                        </Select>
                      </td>
                      <td className="px-4 py-3">
                        <Select
                          value={u.role ?? ""}
                          disabled={isSelf}
                          onChange={(e) => {
                            setError("");
                            roleMutation.mutate({ id: u.id, role: e.target.value });
                          }}
                          className="w-32"
                        >
                          <option value="" disabled>
                            Tanlang
                          </option>
                          {roles.map((r) => (
                            <option key={r.slug} value={r.slug}>
                              {r.slug}
                            </option>
                          ))}
                        </Select>
                      </td>
                      <td className="px-4 py-3">
                        {u.is_active ? <Badge tone="green">faol</Badge> : <Badge tone="red">bloklangan</Badge>}
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex flex-wrap gap-2">
                          <Button
                            size="sm"
                            variant="secondary"
                            onClick={() => setSessionsFor(sessionsFor === u.id ? null : u.id)}
                          >
                            Sessiyalar
                          </Button>
                          <Button
                            size="sm"
                            variant={u.is_active ? "danger" : "secondary"}
                            disabled={isSelf}
                            onClick={() => {
                              setError("");
                              blockMutation.mutate({ id: u.id, is_active: !u.is_active });
                            }}
                          >
                            {u.is_active ? "Bloklash" : "Ochish"}
                          </Button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      {sessionsFor !== null && (
        <Card className="mt-4">
          <div className="mb-2 font-semibold">Faol sessiyalar</div>
          {sessionsQuery.isLoading ? (
            <Spinner />
          ) : (sessionsQuery.data ?? []).length === 0 ? (
            <Empty>Faol sessiya yo'q.</Empty>
          ) : (
            <ul className="space-y-2 text-sm">
              {(sessionsQuery.data ?? []).map((s) => (
                <li key={s.id} className="rounded-lg border border-slate-200 p-2">
                  <div className="font-mono text-xs">{s.session_key}</div>
                  <div className="text-slate-500">
                    IP: {s.ip_address || "-"} | Oxirgi: {new Date(s.last_seen).toLocaleString()}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </Card>
      )}
    </div>
  );
}
