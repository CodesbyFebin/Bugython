import { useCallback, useEffect, useRef, useState } from "react";

type Phase = "cursor" | "wordmark" | "log" | "ready";

const LINES: { label: string; detail: string; subsystem: string }[] = [
  { label: "kernel init", detail: "phosphor core · scope-locked lab", subsystem: "KERNEL" },
  { label: "receipt chain SHA-256 verification", detail: "hash-linked evidence chain", subsystem: "PROOF VAULT" },
  { label: "persistent backend connection", detail: "shared records channel", subsystem: "BACKEND" },
  { label: "loading 60 catalog entries", detail: "catalog index ready", subsystem: "CATALOG" },
  { label: "mounting 40 module routes", detail: "8 suites · 4 pillars", subsystem: "MODULE ROUTER" },
  { label: "Blackboard persistent boards", detail: "shared boards mounted", subsystem: "BLACKBOARD" },
  { label: "bounty engine", detail: "sev pricing · OPEN → PATCHING → VERIFIED → PAID", subsystem: "BOUNTY ENGINE" },
  { label: "agent HUNT online", detail: "attack probes armed", subsystem: "AGENT · HUNT" },
  { label: "agent DEFEND online", detail: "gates D1–D7 standing by", subsystem: "AGENT · DEFEND" },
  { label: "agent SECURE online", detail: "MCP scanner + proof verify", subsystem: "AGENT · SECURE" },
];

export default function App() {
  const [phase, setPhase] = useState<Phase>("cursor");
  const [visibleLines, setVisibleLines] = useState(0);
  const [runId, setRunId] = useState(0);
  const timersRef = useRef<number[]>([]);
  const phaseRef = useRef<Phase>("cursor");
  phaseRef.current = phase;

  const clearTimers = useCallback(() => {
    timersRef.current.forEach((t) => window.clearTimeout(t));
    timersRef.current = [];
  }, []);

  useEffect(() => {
    clearTimers();

    const reduced =
      typeof window !== "undefined" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    if (reduced) {
      setVisibleLines(LINES.length);
      setPhase("ready");
      return clearTimers;
    }

    setPhase("cursor");
    setVisibleLines(0);

    const schedule = (ms: number, fn: () => void) => {
      const id = window.setTimeout(fn, ms);
      timersRef.current.push(id);
    };

    schedule(550, () => setPhase("wordmark"));

    LINES.forEach((_, i) => {
      schedule(1250 + i * 240, () => {
        setPhase("log");
        setVisibleLines(i + 1);
      });
    });

    schedule(3800, () => {
      setVisibleLines(LINES.length);
      setPhase("ready");
    });

    return clearTimers;
  }, [runId, clearTimers]);

  const skip = useCallback(() => {
    if (phaseRef.current === "ready") return;
    clearTimers();
    setVisibleLines(LINES.length);
    setPhase("ready");
  }, [clearTimers]);

  const replay = useCallback(() => {
    clearTimers();
    setPhase("cursor");
    setVisibleLines(0);
    setRunId((n) => n + 1);
  }, [clearTimers]);

  useEffect(() => {
    const onKey = () => {
      if (phaseRef.current !== "ready") skip();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [skip]);

  const isReady = phase === "ready";

  const progress =
    phase === "cursor"
      ? 0
      : phase === "wordmark"
        ? 6
        : phase === "ready"
          ? 100
          : Math.round(6 + (visibleLines / LINES.length) * 90);

  const subsystem =
    phase === "cursor"
      ? "COLD START"
      : phase === "wordmark"
        ? "IDENTITY CHECK"
        : phase === "ready"
          ? "ALL SUBSYSTEMS NOMINAL"
          : visibleLines > 0
            ? LINES[visibleLines - 1].subsystem
            : "KERNEL";

  const filledSegments = Math.round((progress / 100) * 24);

  const announcement = isReady
    ? "System ready. All subsystems nominal."
    : phase === "cursor"
      ? "Cold start."
      : phase === "wordmark"
        ? "Identity check."
        : `Initializing ${subsystem}. ${visibleLines} of ${LINES.length} subsystems online.`;

  return (
    <div
      data-safe-area-inset-root
      className="boot-root overflow-x-clip"
      style={{
        boxSizing: "border-box",
        paddingTop: "var(--safe-area-inset-top)",
        minHeight: "100dvh",
        background: "#000",
      }}
      onClick={() => {
        if (!isReady) skip();
      }}
    >
      {/* scanline overlay */}
      <div aria-hidden="true" className="scanlines pointer-events-none fixed inset-0 z-20" />

      <div className="relative z-10 mx-auto flex min-h-[calc(100dvh-var(--safe-area-inset-top))] w-full max-w-[860px] flex-col px-5 py-5 sm:px-8 sm:py-7">
        {/* header */}
        <header className="flex flex-wrap items-center justify-between gap-3">
          <span
            className="text-[11px] font-bold uppercase text-[var(--muted)]"
            style={{ letterSpacing: "0.28em" }}
          >
            BUGYTHON {"//"} BOOT
          </span>
          {isReady ? (
            <button
              type="button"
              onClick={(e) => {
                e.stopPropagation();
                replay();
              }}
              className="border border-[var(--green)] px-3 py-1.5 text-[11px] font-bold uppercase text-[var(--green)] transition-colors hover:bg-[rgba(0,255,102,0.12)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--green)]"
              style={{ letterSpacing: "0.18em" }}
            >
              REPLAY BOOT ▸
            </button>
          ) : (
            <button
              type="button"
              onClick={(e) => {
                e.stopPropagation();
                skip();
              }}
              className="border border-[var(--green)] px-3 py-1.5 text-[11px] font-bold uppercase text-[var(--green)] transition-colors hover:bg-[rgba(0,255,102,0.12)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--green)]"
              style={{ letterSpacing: "0.18em" }}
            >
              SKIP BOOT ▸▸
            </button>
          )}
        </header>

        {/* main */}
        <main className="flex flex-1 flex-col justify-center py-8 sm:py-10" key={runId}>
          {/* cursor / wordmark zone — fixed min-height so the log does not jump */}
          <div className="relative" style={{ minHeight: "clamp(5.5rem, 18vw, 10.5rem)" }}>
            {phase === "cursor" && (
              <div
                aria-hidden="true"
                className="font-black leading-none text-[var(--green)]"
                style={{
                  fontSize: "clamp(2.6rem, 12vw, 6.5rem)",
                  textShadow: "0 0 18px rgba(0,255,102,0.55)",
                }}
              >
                {">"}
                <span className="blink">█</span>
              </div>
            )}

            <div className={phase === "cursor" ? "sr-only" : "relative"}>
              <h1
                className={`relative m-0 font-black leading-none ${
                  phase === "cursor" ? "" : "wordmark-reveal"
                }`}
                style={{
                  fontSize: "clamp(2.6rem, 12vw, 6.5rem)",
                  letterSpacing: "0.08em",
                }}
              >
                <span aria-hidden="true" className="glitch-cyan absolute inset-0 select-none">
                  BUGYTHON
                </span>
                <span aria-hidden="true" className="glitch-purple absolute inset-0 select-none">
                  BUGYTHON
                </span>
                <span className="wordmark-main relative">BUGYTHON</span>
              </h1>
              {phase !== "cursor" && (
                <p
                  className="fade-in mt-3 text-[11px] font-bold uppercase text-[var(--green-dim)] [overflow-wrap:anywhere] sm:text-[13px]"
                  style={{ letterSpacing: "0.24em" }}
                >
                  THE VERIFIABLE CYBERSECURITY OS — PROOF OVER PROMISES
                </p>
              )}
            </div>
          </div>

          {/* POST log */}
          <div className="mt-6 sm:mt-8" aria-hidden={visibleLines === 0}>
            <ul className="m-0 list-none space-y-1.5 p-0 sm:space-y-2">
              {LINES.slice(0, visibleLines).map((line) => (
                <li
                  key={line.subsystem}
                  className="log-line flex flex-wrap items-baseline gap-x-2 text-[12.5px] leading-relaxed sm:text-sm"
                >
                  <span className="shrink-0 font-bold text-[var(--green)]">[ OK ]</span>
                  <span className="min-w-0 [overflow-wrap:anywhere]">
                    <span className="font-bold text-[var(--text)]">{line.label}</span>
                    <span className="text-[var(--muted)]"> — {line.detail}</span>
                  </span>
                </li>
              ))}
            </ul>

            {isReady && (
              <p
                className="ready-in mt-7 font-black uppercase text-[var(--green)] sm:mt-9"
                style={{
                  fontSize: "clamp(1.35rem, 5.5vw, 2.4rem)",
                  letterSpacing: "0.22em",
                }}
              >
                SYSTEM READY<span className="blink-slow">_</span>
              </p>
            )}
          </div>
        </main>

        {/* progress footer */}
        <footer className="pb-1">
          <div className="flex items-center gap-3 sm:gap-4">
            <div
              role="progressbar"
              aria-label="Boot progress"
              aria-valuemin={0}
              aria-valuemax={100}
              aria-valuenow={progress}
              aria-valuetext={`${progress}% — ${subsystem}`}
              className="flex min-w-0 flex-1 gap-[3px] sm:gap-1"
            >
              {Array.from({ length: 24 }, (_, i) => (
                <span
                  key={i}
                  aria-hidden="true"
                  className={`h-3.5 min-w-0 flex-1 sm:h-4 ${
                    i < filledSegments ? "segment-filled" : "segment-empty"
                  }`}
                />
              ))}
            </div>
            <span
              aria-hidden="true"
              className="shrink-0 text-sm font-bold tabular-nums text-[var(--green)] sm:text-base"
              style={{ minWidth: "3.2em", textAlign: "right" }}
            >
              {progress}%
            </span>
          </div>

          <div className="mt-3 flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1 text-[11px] sm:text-xs">
            <span className="min-w-0 [overflow-wrap:anywhere]" style={{ letterSpacing: "0.14em" }}>
              {isReady ? (
                <>
                  <span className="text-[var(--green)]">▸ </span>
                  <span className="font-bold text-[var(--cyan)]">ALL SUBSYSTEMS NOMINAL</span>
                </>
              ) : (
                <>
                  <span className="text-[var(--muted)]">▸ INITIALIZING: </span>
                  <span className="font-bold text-[var(--cyan)]">{subsystem}</span>
                </>
              )}
            </span>
            <span className="text-[var(--muted)]">
              {isReady ? "press REPLAY BOOT to run it again" : "click or press any key to skip"}
            </span>
          </div>
        </footer>

        {/* screen-reader announcements */}
        <div aria-live="polite" role="status" className="sr-only">
          {announcement}
        </div>
      </div>
    </div>
  );
}
