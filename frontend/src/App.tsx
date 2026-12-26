import { useEffect, useState } from "react";
import Filters, { type FilterValues } from "./components/Filters";
import HistoryTable from "./components/HistoryTable";
import PortTable from "./components/PortTable";
import ProjectList from "./components/ProjectList";
import StopDialog from "./components/StopDialog";
import { usePorts } from "./hooks/usePorts";
import { GROUPS, type PortEntry, type StoppedEntry } from "./types";

function matches(entry: PortEntry | StoppedEntry, { search, group, protocol }: FilterValues): boolean {
  const text = [entry.port, entry.name, entry.framework, entry.folder];
  if ("pid" in entry) text.push(entry.pid, entry.role, entry.project?.name ?? null);
  return (
    (group === "all" || entry.group === group) &&
    (protocol === "all" || entry.protocol === protocol) &&
    text.join(" ").toLowerCase().includes(search.trim().toLowerCase())
  );
}

export default function App() {
  const { data, offline, refresh } = usePorts();
  const [filters, setFilters] = useState<FilterValues>({ search: "", group: "all", protocol: "all" });
  const [stopping, setStopping] = useState<PortEntry | null>(null);

  const [message, setMessage] = useState("");

  useEffect(() => {
    if (!message) return;
    const timer = setTimeout(() => setMessage(""), 8000);
    return () => clearTimeout(timer);
  }, [message]);

  function handleDone(text: string) {
    setStopping(null);
    setMessage(text);
    refresh();
  }

  const visible = data?.ports.filter((entry) => matches(entry, filters)) ?? [];
  const stopped = data?.history.filter((entry) => matches(entry, filters)) ?? [];

  return (
    <main>
      <header>
        <h1>PortMapper</h1>
        <Filters value={filters} onChange={setFilters} />
      </header>

      {offline && (
        <p className="notice error" role="alert">
          Can't reach PortMapper, so this list may be out of date. Start the backend and frontend again to continue.
        </p>
      )}
      {!data && !offline && <p className="notice">Reading ports…</p>}
      {data && visible.length + stopped.length === 0 && <p className="notice">No ports match these filters.</p>}

      <ProjectList entries={visible} onStop={setStopping} />
      {stopped.length > 0 && <HistoryTable entries={stopped} onDone={handleDone} />}
      {GROUPS.map(({ id, label }) => {
        const entries = visible.filter((entry) => entry.group === id && !entry.project);
        return entries.length > 0 && (
          <PortTable key={id} title={label} entries={entries} onStop={setStopping} />
        );
      })}

      {data?.notices.map((notice) => <p className="notice" key={notice}>{notice}</p>)}

      {stopping && (
        <StopDialog entry={stopping} onClose={() => setStopping(null)} onStopped={handleDone} />
      )}

      <div role="status" className={message ? "toast" : undefined}>{message}</div>
    </main>
  );
}
