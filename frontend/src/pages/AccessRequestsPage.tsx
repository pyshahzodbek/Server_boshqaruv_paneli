import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Alert, Badge, Button, Card, Empty, Input, PageHeader, Spinner } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { api, ensureCsrf, getApiError } from "../lib/api";
import type { AccessRequest, Paginated } from "../lib/types";

function statusTone(status: AccessRequest["status"]) {
  return status === "approved" ? "green" : status === "pending" ? "amber" : status === "rejected" ? "red" : "slate";
}

export function AccessRequestsPage() {
  const { isAdmin, can } = useAuth();
  const canRequestJit = can("operator");
  const qc = useQueryClient();
  const [reason, setReason] = useState("");
  const [error, setError] = useState("");

  const listQuery = useQuery({
    queryKey: ["access-requests"],
    queryFn: async () => {
      const data = (await api.get<Paginated<AccessRequest> | AccessRequest[]>("/access-requests/")).data;
      return Array.isArray(data) ? data : data.results;
    },
    refetchInterval: 10000,
  });

  const createMutation = useMutation({
    mutationFn: async () => {
      await ensureCsrf();
      return api.post("/access-requests/", { reason });
    },
    onSuccess: () => {
      setReason("");
      qc.invalidateQueries({ queryKey: ["access-requests"] });
    },
    onError: (err) => setError(getApiError(err)),
  });

  const actionMutation = useMutation({
    mutationFn: async ({ id, action }: { id: number; action: "approve" | "reject" }) => {
      await ensureCsrf();
      return api.post(`/access-requests/${id}/${action}/`);
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ["access-requests"] }),
    onError: (err) => setError(getApiError(err)),
  });

  const requests = listQuery.data ?? [];

  return (
    <div>
      <PageHeader
        title="JIT so'rovlar"
        subtitle="Just-in-time kirish: admin huquqi so'rov asosida 1 soatga beriladi"
      />
      {error && (
        <div className="mb-4">
          <Alert kind="error">{error}</Alert>
        </div>
      )}

      {!isAdmin && canRequestJit && (
        <Card className="mb-4">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              setError("");
              createMutation.mutate();
            }}
            className="flex flex-col gap-3 sm:flex-row"
          >
            <Input
              placeholder="Sabab (masalan: favqulodda restart)"
              value={reason}
              onChange={(e) => setReason(e.target.value)}
            />
            <Button type="submit" disabled={createMutation.isPending}>
              {createMutation.isPending ? <Spinner /> : "Admin huquqi so'rash"}
            </Button>
          </form>
        </Card>
      )}
      {!isAdmin && !canRequestJit && (
        <div className="mb-4">
          <Alert kind="info">
            JIT admin huquqini so'rash faqat operator roliga berilgan. Admin sizga operator rolini
            biriktirsa, so'rov yuborishingiz mumkin.
          </Alert>
        </div>
      )}

      <Card className="p-0">
        {listQuery.isLoading ? (
          <div className="p-6">
            <Spinner />
          </div>
        ) : requests.length === 0 ? (
          <div className="p-6">
            <Empty>So'rovlar yo'q.</Empty>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="border-b border-slate-200 text-left text-xs uppercase text-slate-400">
                <tr>
                  <th className="px-4 py-3">#</th>
                  <th className="px-4 py-3">Foydalanuvchi</th>
                  <th className="px-4 py-3">Sabab</th>
                  <th className="px-4 py-3">Holat</th>
                  <th className="px-4 py-3">Tugash</th>
                  {isAdmin && <th className="px-4 py-3">Amal</th>}
                </tr>
              </thead>
              <tbody>
                {requests.map((r) => (
                  <tr key={r.id} className="border-b border-slate-100 last:border-0">
                    <td className="px-4 py-3 text-slate-400">{r.id}</td>
                    <td className="px-4 py-3">{r.user_email}</td>
                    <td className="px-4 py-3 text-slate-500">{r.reason || "—"}</td>
                    <td className="px-4 py-3">
                      <Badge tone={statusTone(r.status) as any}>{r.status}</Badge>
                      {r.is_currently_active && <Badge tone="green">faol</Badge>}
                    </td>
                    <td className="px-4 py-3 text-slate-500">
                      {r.expires_at ? new Date(r.expires_at).toLocaleString() : "—"}
                    </td>
                    {isAdmin && (
                      <td className="px-4 py-3">
                        {r.status === "pending" ? (
                          <div className="flex gap-2">
                            <Button
                              size="sm"
                              onClick={() => {
                                setError("");
                                actionMutation.mutate({ id: r.id, action: "approve" });
                              }}
                            >
                              Tasdiqlash
                            </Button>
                            <Button
                              size="sm"
                              variant="danger"
                              onClick={() => {
                                setError("");
                                actionMutation.mutate({ id: r.id, action: "reject" });
                              }}
                            >
                              Rad
                            </Button>
                          </div>
                        ) : (
                          <span className="text-xs text-slate-400">—</span>
                        )}
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}
