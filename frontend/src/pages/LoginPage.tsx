import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { AuthShell, GoogleButton } from "../components/AuthShell";
import { Alert, Button, Input, Spinner } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { getApiError } from "../lib/api";

export function LoginPage() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [totpCode, setTotpCode] = useState("");
  const [needTotp, setNeedTotp] = useState(false);
  const [unverifiedEmail, setUnverifiedEmail] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const from = (location.state as any)?.from || "/dashboard";

  useEffect(() => {
    if (user) navigate(from, { replace: true });
  }, [user, navigate, from]);

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setUnverifiedEmail("");
    setLoading(true);
    try {
      await login(email, password, totpCode || undefined);
      navigate(from, { replace: true });
    } catch (err: any) {
      const code = err?.response?.data?.code;
      if (code === "totp_required") {
        setNeedTotp(true);
        setError("Ikki faktorli kodni kiriting.");
      } else if (code === "email_not_verified") {
        setError(getApiError(err));
        setUnverifiedEmail(email);
      } else {
        setError(getApiError(err));
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthShell title="Tizimga kirish" subtitle="Server boshqaruv paneli">
      <form onSubmit={onSubmit} className="space-y-4">
        {error && <Alert kind="error">{error}</Alert>}
        <div>
          <label className="mb-1 block text-sm font-medium text-slate-700">Email</label>
          <Input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required autoComplete="email" />
        </div>
        <div>
          <label className="mb-1 block text-sm font-medium text-slate-700">Parol</label>
          <Input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required autoComplete="current-password" />
        </div>
        {needTotp && (
          <div>
            <label className="mb-1 block text-sm font-medium text-slate-700">2FA kod</label>
            <Input value={totpCode} onChange={(e) => setTotpCode(e.target.value)} placeholder="123456 yoki zaxira kod" />
          </div>
        )}
        <Button type="submit" className="w-full" disabled={loading}>
          {loading ? <Spinner /> : "Kirish"}
        </Button>
      </form>

      {unverifiedEmail && (
        <p className="mt-3 text-center text-sm">
          <Link
            to={`/verify-email?email=${encodeURIComponent(unverifiedEmail)}`}
            className="text-brand-600 hover:underline"
          >
            Tasdiqlash havolasini qayta yuborish
          </Link>
        </p>
      )}

      <div className="my-4 flex items-center gap-3 text-xs text-slate-400">
        <div className="h-px flex-1 bg-slate-200" /> yoki <div className="h-px flex-1 bg-slate-200" />
      </div>
      <GoogleButton />

      <div className="mt-5 flex justify-between text-sm">
        <Link to="/register" className="text-brand-600 hover:underline">
          Ro'yxatdan o'tish
        </Link>
        <Link to="/forgot-password" className="text-slate-500 hover:underline">
          Parolni tiklash
        </Link>
      </div>
    </AuthShell>
  );
}
