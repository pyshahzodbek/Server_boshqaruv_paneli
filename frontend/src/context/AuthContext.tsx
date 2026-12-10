import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import { api, ensureCsrf } from "../lib/api";
import type { RoleSlug, User } from "../lib/types";

interface AuthState {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string, totpCode?: string) => Promise<User>;
  logout: () => Promise<void>;
  logoutAll: () => Promise<void>;
  refresh: () => Promise<void>;
  can: (role: RoleSlug | RoleSlug[]) => boolean;
  isAdmin: boolean;
}

const AuthContext = createContext<AuthState | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  const refresh = useCallback(async () => {
    try {
      const { data } = await api.get("/auth/me/");
      setUser(data.user);
    } catch {
      setUser(null);
    }
  }, []);

  useEffect(() => {
    (async () => {
      try {
        await ensureCsrf();
      } catch {
        /* ignore */
      }
      await refresh();
      setLoading(false);
    })();
  }, [refresh]);

  const login = useCallback(async (email: string, password: string, totpCode?: string) => {
    await ensureCsrf();
    const { data } = await api.post("/auth/login/", { email, password, totp_code: totpCode ?? "" });
    setUser(data.user);
    return data.user as User;
  }, []);

  const logout = useCallback(async () => {
    await api.post("/auth/logout/");
    setUser(null);
  }, []);

  const logoutAll = useCallback(async () => {
    await api.post("/auth/logout-all/");
    setUser(null);
  }, []);

  const can = useCallback(
    (role: RoleSlug | RoleSlug[]) => {
      if (!user) return false;
      const roles = Array.isArray(role) ? role : [role];
      return roles.includes((user.effective_role ?? user.role) as RoleSlug);
    },
    [user]
  );

  const isAdmin = can("admin");

  return (
    <AuthContext.Provider value={{ user, loading, login, logout, logoutAll, refresh, can, isAdmin }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
