/**
 * ReactBits-inspired Aurora ambient backdrop in deep cinema navy & warm gold.
 */
export default function AuroraBg() {
  return (
    <div className="pointer-events-none fixed inset-0 -z-10 overflow-hidden" aria-hidden="true">
      <div className="absolute -top-40 left-1/4 h-[460px] w-[620px] -translate-x-1/2 rounded-full bg-indigo-600/15 blur-[130px]" />
      <div className="absolute -top-24 right-1/4 h-[380px] w-[480px] translate-x-1/3 rounded-full bg-amber-500/10 blur-[130px]" />
      <div className="absolute bottom-0 left-1/2 h-[320px] w-[720px] -translate-x-1/2 rounded-full bg-purple-900/15 blur-[140px]" />
    </div>
  );
}
