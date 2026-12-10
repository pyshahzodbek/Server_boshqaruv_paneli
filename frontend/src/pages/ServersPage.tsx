import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Alert, Badge, Button, Card, Empty, Input, PageHeader, Select, Spinner } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { api, ensureCsrf, getApiError } from "../lib/api";
import type { Group, Server } from "../lib/types";

function statusTone(status: Server["status"]) {
  return status === "running" ? "green" : status === "stopped" ? "red" : "amber";
}

export function ServersPage() {
  const { can, isAdmin } = useAuth();
  const qc = useQueryClient();
  const [error, setError] = useState("");
  const [showForm, setShowForm] = useState(false);
  const [name, setName] = useState("");
  const [ip, setIp] = useState("");
  const [groupId, setGroupId] = useState("");

  const serversQuery = useQuery({
    queryKey: ["servers"],
    queryFn: async () => (await api.get<Server[]>("/servers/")).data,
  });

  const groupsQuery = useQuery({
    queryKey: ["groups"],
    queryFn: async () => (await api.get<Group[]>("/groups/")).data,
  });

  const restartMutation = useMutation({
    mutationFn: async (id: number) => {
      await ensureCsrf();
      return api.post(`/servers/${id}/restart/`);
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ["servers"] }),
    onError: (err) => setError(getApiError(err)),
  });

  const createMutation = useMutation({
    mutationFn: async () => {
      await ensureCsrf();
      return api.post("/servers/", { name, ip_address: ip, group: Number(groupId) });
    },
    onSuccess: () => {
      setShowForm(false);
      setName("");
      setIp("");
      setGroupId("");
      qc.invalidateQueries({ queryKey: ["servers"] });
    },
    onError: (err) => setError(getApiError(err)),
  });

  const servers = serversQuery.data ?? [];
  const groups = groupsQuery.data ?? [];

  return (
    <div>
      <PageHeader
        title="Serverlar"
        subtitle="Guruh bo'yicha serverlar ro'yxati"
        actions={
          isAdmin && (
            <Button onClick={() => setShowForm((v) => !v)} variant="secondary">
              {showForm ? "Yopish" : "Yangi server"}
            </Button>
          )
        }
      />

      {error && (
        <div className="mb-4">
          <Alert kind="error">{error}</Alert>
        </div>
      )}

      {showForm && isAdmin && (
        <Card className="mb-4">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              createMutation.mutate();
            }}
            className="grid gap-3 sm:grid-cols-4"
          >
            <Input placeholder="Nomi" value={name} onChange={(e) => setName(e.target.value)} required />
            <Input placeholder="IP manzil" value={ip} onChange={(e) => setIp(e.target.value)} required />
            <Select value={groupId} onChange={(e) => setGroupId(e.target.value)} required>
              <option value="">Guruh tanlang</option>
              {groups.map((g) => (
                <option key={g.id} value={g.id}>
                  {g.name}
                </option>
              ))}
            </Select>
            <Button type="submit" disabled={createMutation.isPending}>
              {createMutation.isPending ? <Spinner /> : "Qo'shish"}
            </Button>
          </form>
        </Card>
      )}

      <Card className="p-0">
        {serversQuery.isLoading ? (
          <div className="p-6">
            <Spinner />
          </div>
        ) : servers.length === 0 ? (
          <div className="p-6">
            <Empty>Serverlar topilmadi.</Empty>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="border-b border-slate-200 text-left text-xs uppercase text-slate-400">
                <tr>
                  <th className="px-4 py-3">Nomi</th>
                  <th className="px-4 py-3">IP</th>
                  <th className="px-4 py-3">Guruh</th>
                  <th className="px-4 py-3">Holat</th>
                  <th className="px-4 py-3">Oxirgi restart</th>
                  <th className="px-4 py-3">Amal</th>
                </tr>
              </thead>
              <tbody>
                {servers.map((s) => (
                  <tr key={s.id} className="border-b border-slate-100 last:border-0">
                    <td className="px-4 py-3 font-medium text-slate-800">{s.name}</td>
                    <td className="px-4 py-3 text-slate-500">{s.ip_address}</td>
                    <td className="px-4 py-3">{s.group_name}</td>
                    <td className="px-4 py-3">
                      <Badge tone={statusTone(s.status) as any}>{s.status}</Badge>
                    </td>
                    <td className="px-4 py-3 text-slate-500">
                      {s.last_restarted_at ? new Date(s.last_restarted_at).toLocaleString() : "—"}
                    </td>
                    <td className="px-4 py-3">
                      <Button
                        size="sm"
                        variant="secondary"
                        disabled={!can(["operator", "admin"]) || restartMutation.isPending}
                        onClick={() => {
                          setError("");
                          restartMutation.mutate(s.id);
                        }}
                      >
                        Qayta ishga tushirish
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
      {!can(["operator", "admin"]) && (
        <p className="mt-3 text-xs text-slate-400">Ko'ruvchi faqat ko'rish huquqiga ega.</p>
      )}
    </div>
  );
}
