import { useCallback, useEffect, useRef, useState } from "react";

export function useLoad<T>(load: () => Promise<T>, deps: unknown[]) {
  const generation = useRef(0);
  const [result, setResult] = useState<{scope: object; data: T | null; err: string | null; loading: boolean} | null>(null);
  // A new dependency set has a new identity; never display a previous board/session's result.
  const scope = useCallback(() => {}, deps);
  const currentScope = useRef(scope);
  currentScope.current = scope;
  // eslint-disable-next-line react-hooks/exhaustive-deps
  const run = useCallback(() => {
    if (scope !== currentScope.current) return () => {};
    const request = ++generation.current;
    setResult({scope, data:null, err:null, loading:true});
    load()
      .then((data) => { if (generation.current === request) setResult({scope, data, err:null, loading:false}); })
      .catch((e) => { if (generation.current === request) setResult({scope, data:null, err:String(e?.message || e), loading:false}); });
    return () => { ++generation.current; };
  }, [scope]);
  useEffect(() => run(), [run]);
  const visible = result?.scope === scope ? result : null;
  return { data: visible?.data ?? null, err: visible?.err ?? null, loading: visible?.loading ?? true, reload: run };

}

export const fmtTime = (ts: number) => new Date(ts * 1000).toLocaleString();
export const fmtMoney = (n: number) => "₹" + n.toLocaleString("en-IN");
