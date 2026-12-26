import { useCallback, useEffect, useState } from "react";
import { getPorts } from "../api/ports";
import type { PortList } from "../types";

const REFRESH_MS = 3000;

/** Loads the ports and keeps them up to date while the tab is visible. */
export function usePorts() {
  const [data, setData] = useState<PortList | null>(null);
  const [offline, setOffline] = useState(false);

  const refresh = useCallback(async () => {
    try {
      setData(await getPorts());
      setOffline(false);
    } catch {
      setOffline(true);
    }
  }, []);

  useEffect(() => {
    const refreshIfVisible = () => {
      if (!document.hidden) refresh();
    };
    refresh();
    const timer = setInterval(refreshIfVisible, REFRESH_MS);
    document.addEventListener("visibilitychange", refreshIfVisible);
    return () => {
      clearInterval(timer);
      document.removeEventListener("visibilitychange", refreshIfVisible);
    };
  }, [refresh]);

  return { data, offline, refresh };
}
