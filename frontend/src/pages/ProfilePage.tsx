import { useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { Alert, Badge, Button, Card, Empty, Input, PageHeader, Spinner } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { api, ensureCsrf, getApiError } from "../lib/api";

interface SetupData {
  secret: string;
  otpauth_url: string;
  qr_image: string;
}

export function ProfilePage() {
  const { user, refresh, logoutAll } = useAuth();
  const navigate = useNavigate();
  const [error, setError] = useState("");
  const [setup, setSetup] = useState<SetupData | null>(null);
  const [code, setCode] = useState("");
  const [backupCodes, setBackupCodes] = useState<string[]>([]);
  const [password, setPassword] = useState("");

  const sessionsQuery = useQuery({
    queryKey: ["my-sessions", user?.id],
    enabled: !!user,
    queryFn: async () =>
      (await api.get<{ sessions: any[] }>(`/users/${user!.id}/sessions/`)).data.sessions,
  });

  const setupMutation = useMutation({
    mutationFn: async () => {
      await ensureCsrf();
      return (await api.post<SetupData>("/auth/2fa/setup/")).data;
    },
    onSuccess: (data) => setSetup(data),
    onError: (err) => setError(getApiError(err)),
  });

  const verifyMutation = useMutation({
    mutationFn: async () => {
      await ensureCsrf();
      return (await api.post("/auth/2fa/verify/", { code })).data;
    },
    onSuccess: async (data) => {
      setBackupCodes(data.backup_codes ?? []);
      setSetup(null);
      setCode("");
      await refresh();
    },
    onError: (err) => setError(getApiError(err)),
  });

  const disableMutation = useMutation({
    mutationFn: async () => {
      await ensureCsrf();
      return api.post("/auth/2fa/disable/", { password });
    },
    onSuccess: async () => {
      setPassword("");
      await refresh();
    },
    onError: (err) => setError(getApiError(err)),
  });

  const onLogoutAll = async () => {
    await logoutAll();
    navigate("/login");
  };

  if (!user) return null;

  return (
    <div>
      <PageHeader title="Profil" subtitle="Hisob ma'lumotlari, 2FA va sessiyalar" />
      {error && (
        <div className="mb-4">
          <Alert kind="error">{error}</Alert>
        </div>
      )}

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <div className="mb-3 font-semibold">Ma'lumotlar</div>
          <dl className="space-y-2 text-sm">
            <div className="flex justify-between">
              <dt className="text-slate-500">Email</dt>
              <dd>{user.email}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-slate-500">Rol</dt>
              <dd className="capitalize">{user.effective_role}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-slate-500">Guruh</dt>
              <dd>{user.group_name ?? "—"}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-slate-500">2FA</dt>
              <dd>
                {user.totp_enabled ? <Badge tone="green">yoqilgan</Badge> : <Badge tone="slate">o'chirilgan</Badge>}
              </dd>
            </div>
          </dl>
          <div className="mt-4">
            <Button variant="danger" onClick={onLogoutAll}>
              Barcha qurilmalardan chiqish
            </Button>
          </div>
        </Card>

        <Card>
          <div className="mb-3 font-semibold">Ikki faktorli autentifikatsiya (TOTP)</div>
          {user.totp_enabled ? (
            <div className="space-y-3">
              <Alert kind="success">2FA yoqilgan.</Alert>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  setError("");
                  disableMutation.mutate();
                }}
                className="flex gap-2"
              >
                <Input
                  type="password"
                  placeholder="Parolni tasdiqlang"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                />
                <Button variant="danger" type="submit" disabled={disableMutation.isPending}>
                  O'chirish
                </Button>
              </form>
            </div>
          ) : setup ? (
            <div className="space-y-3">
              <img src={setup.qr_image} alt="QR" className="mx-auto h-40 w-40" />
              <div className="break-all rounded bg-slate-50 p-2 text-xs text-slate-600">Secret: {setup.secret}</div>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  setError("");
                  verifyMutation.mutate();
                }}
                className="flex gap-2"
              >
                <Input placeholder="6 xonali kod" value={code} onChange={(e) => setCode(e.target.value)} required />
                <Button type="submit" disabled={verifyMutation.isPending}>
                  Tasdiqlash
                </Button>
              </form>
            </div>
          ) : (
            <Button onClick={() => { setError(""); setupMutation.mutate(); }} disabled={setupMutation.isPending}>
              {setupMutation.isPending ? <Spinner /> : "2FA yoqish"}
            </Button>
          )}

          {backupCodes.length > 0 && (
            <div className="mt-4">
              <Alert kind="info">Zaxira kodlar (bir marta ko'rsatiladi, saqlab qo'ying):</Alert>
              <div className="mt-2 grid grid-cols-2 gap-1 font-mono text-sm">
                {backupCodes.map((c) => (
                  <span key={c} className="rounded bg-slate-100 px-2 py-1">
                    {c}
                  </span>
                ))}
              </div>
            </div>
          )}
        </Card>
      </div>

      <Card className="mt-4">
        <div className="mb-3 font-semibold">Faol sessiyalar</div>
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
                  IP: {s.ip_address || "—"} · Oxirgi: {new Date(s.last_seen).toLocaleString()}
                </div>
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  );
}
