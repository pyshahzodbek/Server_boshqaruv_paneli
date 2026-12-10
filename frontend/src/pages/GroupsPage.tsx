import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Alert, Button, Card, Empty, Input, PageHeader, Spinner } from "../components/ui";
import { api, ensureCsrf, getApiError } from "../lib/api";
import type { Group } from "../lib/types";

export function GroupsPage() {
  const qc = useQueryClient();
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [error, setError] = useState("");

  const groupsQuery = useQuery({
    queryKey: ["groups"],
    queryFn: async () => (await api.get<Group[]>("/groups/")).data,
  });

  const createMutation = useMutation({
    mutationFn: async () => {
      await ensureCsrf();
      return api.post("/groups/", { name, description });
    },
    onSuccess: () => {
      setName("");
      setDescription("");
      qc.invalidateQueries({ queryKey: ["groups"] });
    },
    onError: (err) => setError(getApiError(err)),
  });

  const deleteMutation = useMutation({
    mutationFn: async (id: number) => {
      await ensureCsrf();
      return api.delete(`/groups/${id}/`);
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ["groups"] }),
    onError: (err) => setError(getApiError(err)),
  });

  const groups = groupsQuery.data ?? [];

  return (
    <div>
      <PageHeader title="Guruhlar" subtitle="Server guruhlarini boshqarish (RBAC/ABAC asosi)" />
      {error && (
        <div className="mb-4">
          <Alert kind="error">{error}</Alert>
        </div>
      )}

      <Card className="mb-4">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            setError("");
            createMutation.mutate();
          }}
          className="grid gap-3 sm:grid-cols-3"
        >
          <Input placeholder="Guruh nomi" value={name} onChange={(e) => setName(e.target.value)} required />
          <Input placeholder="Tavsif" value={description} onChange={(e) => setDescription(e.target.value)} />
          <Button type="submit" disabled={createMutation.isPending}>
            {createMutation.isPending ? <Spinner /> : "Guruh qo'shish"}
          </Button>
        </form>
      </Card>

      <Card className="p-0">
        {groups.length === 0 ? (
          <div className="p-6">
            <Empty>Guruhlar yo'q.</Empty>
          </div>
        ) : (
          <table className="w-full text-sm">
            <thead className="border-b border-slate-200 text-left text-xs uppercase text-slate-400">
              <tr>
                <th className="px-4 py-3">Nomi</th>
                <th className="px-4 py-3">Tavsif</th>
                <th className="px-4 py-3">Amal</th>
              </tr>
            </thead>
            <tbody>
              {groups.map((g) => (
                <tr key={g.id} className="border-b border-slate-100 last:border-0">
                  <td className="px-4 py-3 font-medium">{g.name}</td>
                  <td className="px-4 py-3 text-slate-500">{g.description || "—"}</td>
                  <td className="px-4 py-3">
                    <Button size="sm" variant="danger" onClick={() => deleteMutation.mutate(g.id)}>
                      O'chirish
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>
    </div>
  );
}
