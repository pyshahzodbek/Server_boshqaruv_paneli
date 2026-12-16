import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { AuthShell } from "../components/AuthShell";
import { Alert, Button, Input, Spinner } from "../components/ui";
import { api, ensureCsrf, getApiError } from "../lib/api";

export function VerifyEmailPage() {
  const [searchParams] = useSearchParams();
  const [token, setToken] = useState(searchParams.get("token") ?? "");
  const [email, setEmail] = useState(searchParams.get("email") ?? "");
  const [verified, setVerified] = useState(false);
  const [resent, setResent] = useState(false);
  const [showToken, setShowToken] = useState(!!searchParams.get("token"));
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const onVerify = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await ensureCsrf();
      await api.post("/auth/email/verify/", { token });
      setVerified(true);
    } catch (err) {
      setError(getApiError(err));
    } finally {
      setLoading(false);
    }
  };

  const onResend = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setResent(false);
    setLoading(true);
    try {
      await ensureCsrf();
      await api.post("/auth/email/resend/", { email });
      setResent(true);
    } catch (err) {
      setError(getApiError(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthShell title="Emailni tasdiqlash" subtitle="Hisobingizni faollashtirish">
      {verified ? (
        <div className="space-y-4">
          <Alert kind="success">Email tasdiqlandi. Endi tizimga kirishingiz mumkin.</Alert>
          <Link to="/login" className="block text-center text-sm text-brand-600 hover:underline">
            Kirishga o'tish
          </Link>
        </div>
      ) : showToken ? (
        <form onSubmit={onVerify} className="space-y-4">
          {error && <Alert kind="error">{error}</Alert>}
          <p className="text-sm text-slate-600">
            Emailingizga yuborilgan tasdiqlash havolasidagi tokenni kiriting.
          </p>
          <div>
            <label className="mb-1 block text-sm font-medium text-slate-700">Tasdiqlash tokeni</label>
            <Input value={token} onChange={(e) => setToken(e.target.value)} required />
          </div>
          <Button type="submit" className="w-full" disabled={loading}>
            {loading ? <Spinner /> : "Tasdiqlash"}
          </Button>
          <button
            type="button"
            className="w-full text-center text-sm text-brand-600 hover:underline"
            onClick={() => {
              setError("");
              setShowToken(false);
            }}
          >
            Havola kelmaganmi? Qayta yuborish
          </button>
        </form>
      ) : (
        <form onSubmit={onResend} className="space-y-4">
          {error && <Alert kind="error">{error}</Alert>}
          {resent && (
            <Alert kind="success">
              Agar bu email ro'yxatdan o'tgan bo'lsa, tasdiqlash havolasi yuborildi.
            </Alert>
          )}
          <div>
            <label className="mb-1 block text-sm font-medium text-slate-700">Email</label>
            <Input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
          </div>
          <Button type="submit" className="w-full" disabled={loading}>
            {loading ? <Spinner /> : "Tasdiqlash havolasini yuborish"}
          </Button>
          <button
            type="button"
            className="w-full text-center text-sm text-brand-600 hover:underline"
            onClick={() => {
              setError("");
              setShowToken(true);
            }}
          >
            Tokenni kiritish
          </button>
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
