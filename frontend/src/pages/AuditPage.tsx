import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Badge, Card, Empty, Input, PageHeader, Select, Spinner } from "../components/ui";
import { api } from "../lib/api";
import type { AuditLog, Paginated } from "../lib/types";

function resultTone(result: AuditLog["result"]) {
  return result === "success" ? "green" : result === "denied" ? "amber" : "red";
}

export function AuditPage() {
  const [action, setAction] = useState("");
  const [result, setResult] = useState("");

  const auditQuery = useQuery({
    queryKey: ["audit", action, result],
    queryFn: async () => {
      const params = new URLSearchParams();
      if (action) params.set("action", action);
      if (result) params.set("result", result);
      const data = (await api.get<Paginated<AuditLog>>(`/audit/?${params.toString()}`)).data;
      return data.results;
    },
  });

  const logs = auditQuery.data ?? [];

  return (
    <div>
      <PageHeader title="Audit jurnali" subtitle="Kirish, chiqish, rol o'zgarishi, rad etilgan so'rovlar (D1)" />

      <Card className="mb-4">
        <div className="grid gap-3 sm:grid-cols-3">
          <Input placeholder="Amal (masalan: auth.login)" value={action} onChange={(e) => setAction(e.target.value)} />
          <Select value={result} onChange={(e) => setResult(e.target.value)}>
            <option value="">Barcha natijalar</option>
            <option value="success">success</option>
            <option value="failure">failure</option>
            <option value="denied">denied</option>
          </Select>
        </div>
      </Card>

      <Card className="p-0">
        {auditQuery.isLoading ? (
          <div className="p-6">
            <Spinner />
          </div>
        ) : logs.length === 0 ? (
          <div className="p-6">
            <Empty>Jurnal yozuvlari yo'q.</Empty>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead className="border-b border-slate-200 text-left uppercase text-slate-400">
                <tr>
                  <th className="px-3 py-3">Vaqt</th>
                  <th className="px-3 py-3">Foydalanuvchi</th>
                  <th className="px-3 py-3">Amal</th>
                  <th className="px-3 py-3">Resurs</th>
                  <th className="px-3 py-3">Natija</th>
                  <th className="px-3 py-3">IP</th>
                </tr>
              </thead>
              <tbody>
                {logs.map((l) => (
                  <tr key={l.id} className="border-b border-slate-100 last:border-0">
                    <td className="whitespace-nowrap px-3 py-2 text-slate-500">
                      {new Date(l.timestamp).toLocaleString()}
                    </td>
                    <td className="px-3 py-2">{l.user_email || l.email || "—"}</td>
                    <td className="px-3 py-2 font-mono">{l.action}</td>
                    <td className="px-3 py-2 text-slate-500">{l.resource || "—"}</td>
                    <td className="px-3 py-2">
                      <Badge tone={resultTone(l.result) as any}>{l.result}</Badge>
                    </td>
                    <td className="px-3 py-2 text-slate-500">{l.ip_address || "—"}</td>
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
