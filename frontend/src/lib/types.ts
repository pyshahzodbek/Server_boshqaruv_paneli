export type RoleSlug = "viewer" | "operator" | "admin";

export interface User {
  id: number;
  email: string;
  full_name: string;
  role: RoleSlug | null;
  effective_role: RoleSlug | null;
  group: number | null;
  group_name: string | null;
  email_verified: boolean;
  is_active: boolean;
  totp_enabled: boolean;
  created_at: string;
}

export interface Server {
  id: number;
  name: string;
  ip_address: string;
  group: number;
  group_name: string;
  status: "running" | "stopped" | "restarting";
  description: string;
  last_restarted_at: string | null;
  created_at: string;
}

export interface Group {
  id: number;
  name: string;
  description: string;
}

export interface Role {
  id: number;
  name: string;
  slug: string;
  description: string;
  permissions: string[];
}

export interface AccessRequest {
  id: number;
  user: number;
  user_email: string;
  reason: string;
  status: "pending" | "approved" | "rejected" | "expired";
  requested_at: string;
  approved_by: number | null;
  approved_by_email: string;
  approved_at: string | null;
  expires_at: string | null;
  duration_minutes: number;
  is_currently_active: boolean;
}

export interface AuditLog {
  id: number;
  timestamp: string;
  user_email: string;
  email: string;
  action: string;
  resource: string;
  result: "success" | "failure" | "denied";
  ip_address: string | null;
  user_agent: string;
  metadata: Record<string, unknown>;
}

export interface Paginated<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}
