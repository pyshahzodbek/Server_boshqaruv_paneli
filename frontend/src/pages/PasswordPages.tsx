import { useState } from "react";
import { Link } from "react-router-dom";
import { AuthShell } from "../components/AuthShell";
import { Alert, Button, Input, Spinner } from "../components/ui";
import { api, ensureCsrf, getApiError } from "../lib/api";

export function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [done, setDone] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await ensureCsrf();
      await api.post("/auth/password-reset/request/", { email });
      setDone(true);
    } catch (err) {
      setError(getApiError(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthShell title="Parolni tiklash" subtitle="Email orqali tiklash havolasi">
      {done ? (
        <div className="space-y-4">
          <Alert kind="success">
            Agar email mavjud bo'lsa, tiklash havolasi yuborildi. (Demo: token server logida ko'rinadi.)
          </Alert>
          <Link to="/reset-password" className="block text-center text-sm text-brand-600 hover:underline">
            Tokenni kiritish sahifasiga o'tish
          </Link>
        </div>
      ) : (
        <form onSubmit={onSubmit} className="space-y-4">
          {error && <Alert kind="error">{error}</Alert>}
          <div>
            <label className="mb-1 block text-sm font-medium text-slate-700">Email</label>
            <Input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
          </div>
          <Button type="submit" className="w-full" disabled={loading}>
            {loading ? <Spinner /> : "Yuborish"}
          </Button>
        </form>
      )}
      <p className="mt-4 text-center text-sm text-slate-500">
        <Link to="/login" className="text-brand-600 hover:underline">
          Kirishga qaytish
        </Link>
      </p>
    </AuthShell>
  );
}

export function ResetPasswordPage() {
  const [token, setToken] = useState("");
  const [password, setPassword] = useState("");
  const [done, setDone] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await ensureCsrf();
      await api.post("/auth/password-reset/confirm/", { token, new_password: password });
      setDone(true);
    } catch (err) {
      setError(getApiError(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthShell title="Yangi parol" subtitle="Tiklash tokeni va yangi parol">
      {done ? (
        <div className="space-y-4">
          <Alert kind="success">Parol yangilandi.</Alert>
          <Link to="/login" className="block text-center text-sm text-brand-600 hover:underline">
            Kirishga o'tish
          </Link>
        </div>
      ) : (
        <form onSubmit={onSubmit} className="space-y-4">
          {error && <Alert kind="error">{error}</Alert>}
          <div>
            <label className="mb-1 block text-sm font-medium text-slate-700">Token</label>
            <Input value={token} onChange={(e) => setToken(e.target.value)} required />
          </div>
          <div>
            <label className="mb-1 block text-sm font-medium text-slate-700">Yangi parol</label>
            <Input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required />
          </div>
          <Button type="submit" className="w-full" disabled={loading}>
            {loading ? <Spinner /> : "Saqlash"}
          </Button>
        </form>
      )}
    </AuthShell>
  );
}
