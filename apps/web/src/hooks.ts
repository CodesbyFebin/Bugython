import { useCallback, useEffect, useState } from "react";

export function useLoad<T>(load: () => Promise<T>, deps: unknown[]) {
  const [data, setData] = useState<T | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  const run = useCallback(() => {
    let alive = true;
    setLoading(true); setErr(null);
    load()
      .then((d) => { if (alive) setData(d); })
      .catch((e) => { if (alive) setErr(String(e?.message || e)); })
      .finally(() => { if (alive) setLoading(false); });
    return () => { alive = false; };
  }, deps);
  useEffect(() => run(), [run]);
  return { data, err, loading, reload: run };
}

export const fmtTime = (ts: number) => new Date(ts * 1000).toLocaleString();
export const fmtMoney = (n: number) => "₹" + n.toLocaleString("en-IN");
