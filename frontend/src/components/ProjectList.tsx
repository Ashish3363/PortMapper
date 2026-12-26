import type { PortEntry, Project, Role } from "../types";
import PortTable from "./PortTable";

interface Props {
  entries: PortEntry[];
  onStop: (entry: PortEntry) => void;
}

const ROLE_ORDER: Role[] = ["frontend", "backend", "database", "service"];

function groupByProject(entries: PortEntry[]) {
  const groups = new Map<string, { project: Project; entries: PortEntry[] }>();
  for (const entry of entries) {
    if (!entry.project) continue;
    const key = `${entry.project.folder}\n${entry.project.name}`;
    const group = groups.get(key) ?? { project: entry.project, entries: [] };
    group.entries.push(entry);
    groups.set(key, group);
  }
  for (const group of groups.values()) {
    group.entries.sort(
      (a, b) => ROLE_ORDER.indexOf(a.role!) - ROLE_ORDER.indexOf(b.role!) || a.port - b.port,
    );
  }
  return [...groups].sort(([, a], [, b]) => a.project.name.localeCompare(b.project.name));
}

/** One block per project, with its frontend, backend and database ports together. */
export default function ProjectList({ entries, onStop }: Props) {
  return groupByProject(entries).map(([key, group]) => (
    <PortTable
      key={key}
      title={group.project.name}
      folder={group.project.folder}
      entries={group.entries}
      onStop={onStop}
    />
  ));
}
