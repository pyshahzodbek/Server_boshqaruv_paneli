import { useState } from "react";
import { Link } from "react-router-dom";
import { AuthShell } from "../components/AuthShell";
import { Alert, Button, Input, Spinner } from "../components/ui";
import { api, ensureCsrf, getApiError } from "../lib/api";

export function RegisterPage() {
  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [password, setPassword] = useState("");
  const [done, setDone] = useState(false);
  const [emailSent, setEmailSent] = useState(true);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await ensureCsrf();
      const res = await api.post("/auth/register/", {
        email,
        full_name: fullName,
        password,
      });
      setEmailSent(res.data.email_sent !== false);
      setDone(true);
    } catch (err) {
      setError(getApiError(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthShell title="Ro'yxatdan o'tish" subtitle="Yangi hisob yaratish">
      {done ? (
        <div className="space-y-4">
          {emailSent ? (
            <Alert kind="success">
              Ro'yxatdan o'tdingiz. Emailingizga tasdiqlash havolasi yuborildi. Havolani
              tasdiqlagandan keyin tizimga kirishingiz mumkin.
            </Alert>
          ) : (
            <Alert kind="error">
              Ro'yxatdan o'tdingiz, lekin email yuborilmadi. Quyidagi havola orqali qayta
              yuborishni sinab ko'ring.
            </Alert>
          )}
          <Link
            to={`/verify-email?email=${encodeURIComponent(email)}`}
            className="block text-center text-sm text-brand-600 hover:underline"
          >
            Tasdiqlash havolasini qayta yuborish
          </Link>
          <Link to="/login" className="block text-center text-sm text-brand-600 hover:underline">
            Kirishga o'tish
          </Link>
        </div>
      ) : (
      <form onSubmit={onSubmit} className="space-y-4">
        {error && <Alert kind="error">{error}</Alert>}
        <div>
          <label className="mb-1 block text-sm font-medium text-slate-700">To'liq ism</label>
          <Input value={fullName} onChange={(e) => setFullName(e.target.value)} />
        </div>
        <div>
          <label className="mb-1 block text-sm font-medium text-slate-700">Email</label>
          <Input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
        </div>
        <div>
          <label className="mb-1 block text-sm font-medium text-slate-700">Parol</label>
          <Input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required />
          <p className="mt-1 text-xs text-slate-400">
            Kamida 10 belgi, harf va raqam, keng tarqalgan parollardan farqli.
          </p>
        </div>
        <Button type="submit" className="w-full" disabled={loading}>
          {loading ? <Spinner /> : "Ro'yxatdan o'tish"}
        </Button>
      </form>
      )}
      <p className="mt-4 text-center text-sm text-slate-500">
        Hisobingiz bormi?{" "}
        <Link to="/login" className="text-brand-600 hover:underline">
          Kirish
        </Link>
      </p>
    </AuthShell>
  );
}
