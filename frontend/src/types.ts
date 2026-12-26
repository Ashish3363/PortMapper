export type Group = "projects" | "docker" | "services" | "apps" | "system";

export type Role = "frontend" | "backend" | "database" | "service";

/** A whole project, which may have several parts running. */
export interface Project {
  name: string;
  folder: string;
}

export interface PortEntry {
  port: number;
  protocol: "tcp" | "udp";
  name: string;
  group: Group;
  pid: number | null;
  started: string | null;
  framework: string | null;
  folder: string | null;
  command: string | null;
  container_id: string | null;
  project: Project | null;
  role: Role | null;
  can_stop: boolean;
  is_backend: boolean;
}

export interface StoppedEntry {
  id: string;
  port: number;
  protocol: "tcp" | "udp";
  name: string;
  group: Group;
  framework: string | null;
  folder: string | null;
  stopped_at: string;
  can_start: boolean;
}

export interface PortList {
  ports: PortEntry[];
  history: StoppedEntry[];
  notices: string[];
}

export interface StopResult {
  stopped: boolean;
  message: string;
  can_force: boolean;
}

export interface StartResult {
  started: boolean;
  message: string;
}

export const GROUPS: { id: Group; label: string }[] = [
  { id: "projects", label: "Projects" },
  { id: "docker", label: "Docker" },
  { id: "services", label: "Databases & services" },
  { id: "apps", label: "Apps" },
  { id: "system", label: "System" },
];
