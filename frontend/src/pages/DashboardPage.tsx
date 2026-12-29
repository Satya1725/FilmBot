import { useEffect, useMemo, useState } from "react";
import {
  PieChart,
  Pie,
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import Breadcrumb from "../components/Breadcrumb";
import Loader from "../components/Loader";
import BlurText from "../components/reactbits/BlurText";
import SpotlightCard from "../components/reactbits/SpotlightCard";

type Metrics = {
  system: {
    cpu_percent: number;
    ram_percent: number;
    ram_used_gb?: number;
    ram_total_gb?: number;
    disk_percent: number;
  };
  gpu: {
    available: boolean;
    gpu_util_percent?: number;
    vram_used_mb?: number;
    vram_total_mb?: number;
    temp_c?: number;
    reason?: string;
  };
  model: { model_name: string };
};

export default function DashboardPage() {
  const [m, setM] = useState<Metrics | null>(null);
  const [history, setHistory] = useState<
    { t: string; cpu: number; ram: number; gpu: number }[]
  >([]);

  useEffect(() => {
    const es = new EventSource("http://localhost:8000/api/metrics/stream");

    es.addEventListener("metrics", (event) => {
      const data = JSON.parse((event as MessageEvent).data);
      setM(data);

      const now = new Date();
      const t =
        `${now.getHours()}:` +
        `${String(now.getMinutes()).padStart(2, "0")}:` +
        `${String(now.getSeconds()).padStart(2, "0")}`;

      const gpu = data.gpu?.available ? (data.gpu.gpu_util_percent ?? 0) : 0;

      setHistory((prev) =>
        [
          ...prev,
          {
            t,
            cpu: data.system.cpu_percent,
            ram: data.system.ram_percent,
            gpu,
          },
        ].slice(-40)
      );
    });

    es.onerror = () => {};

    return () => {
      es.close();
    };
  }, []);

  const pieData = useMemo(() => {
    const cpu = m?.system.cpu_percent ?? 0;
    const gpu = m?.gpu.available ? (m?.gpu.gpu_util_percent ?? 0) : 0;
    return [
      { name: "CPU", value: cpu },
      { name: "GPU", value: gpu },
    ];
  }, [m]);

  return (
    <div className="mx-auto max-w-[1100px] px-4 py-7">
      <Breadcrumb
        items={[
          { label: "Home", href: "/home" },
          { label: "Dashboard" },
        ]}
      />

      <div className="mb-5">
        <h1 className="m-0 text-3xl font-black tracking-tight">
          <BlurText text="Dashboard" />
        </h1>
        <p className="mt-1.5 text-sm text-white/70">
          Live CPU, memory, disk, and GPU usage for this machine.
        </p>
      </div>

      {!m ? (
        <Loader label="Waiting for live metrics..." />
      ) : (
        <>
          <div className="grid grid-cols-[repeat(auto-fit,minmax(240px,1fr))] gap-3.5">
            <SpotlightCard className="p-4">
              <div className="mb-2.5 text-base font-black text-white">System</div>
              <div className="my-1.5 text-sm text-white/85">
                CPU: <b className="text-gold-light">{m.system.cpu_percent}%</b>
              </div>
              <div className="my-1.5 text-sm text-white/85">
                RAM: <b className="text-gold-light">{m.system.ram_percent}%</b>
              </div>
              <div className="my-1.5 text-sm text-white/85">
                Disk: <b className="text-gold-light">{m.system.disk_percent}%</b>
              </div>
            </SpotlightCard>

            <SpotlightCard className="p-4">
              <div className="mb-2.5 text-base font-black text-white">GPU</div>
              {m.gpu.available ? (
                <>
                  <div className="my-1.5 text-sm text-white/85">
                    Util: <b className="text-gold-light">{m.gpu.gpu_util_percent}%</b>
                  </div>
                  {typeof m.gpu.temp_c === "number" && (
                    <div className="my-1.5 text-sm text-white/85">
                      Temp: <b className="text-gold-light">{m.gpu.temp_c}°C</b>
                    </div>
                  )}
                  {typeof m.gpu.vram_used_mb === "number" &&
                    typeof m.gpu.vram_total_mb === "number" && (
                      <div className="my-1.5 text-sm text-white/85">
                        VRAM:{" "}
                        <b className="text-gold-light">
                          {m.gpu.vram_used_mb}/{m.gpu.vram_total_mb} MB
                        </b>
                      </div>
                    )}
                </>
              ) : (
                <div className="text-sm text-white/60">Unavailable: {m.gpu.reason}</div>
              )}
            </SpotlightCard>

            <SpotlightCard className="p-4">
              <div className="mb-2.5 text-base font-black text-white">Model</div>
              <div className="my-1.5 text-sm text-white/85">
                <b className="text-gold-light">{m.model.model_name}</b>
              </div>
            </SpotlightCard>
          </div>

          <div className="mt-4 grid grid-cols-1 gap-3.5 md:grid-cols-2">
            <SpotlightCard className="min-h-[320px] p-4">
              <div className="mb-2.5 text-base font-black text-white">CPU vs. GPU</div>
              <ResponsiveContainer width="100%" height={260}>
                <PieChart>
                  <Pie dataKey="value" data={pieData} outerRadius={90} fill="#d4af37" label />
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </SpotlightCard>

            <SpotlightCard className="min-h-[320px] p-4">
              <div className="mb-2.5 text-base font-black text-white">
                Usage over time
              </div>
              <ResponsiveContainer width="100%" height={260}>
                <LineChart data={history}>
                  <XAxis dataKey="t" hide />
                  <YAxis />
                  <Tooltip />
                  <Line type="monotone" dataKey="cpu" stroke="#d4af37" dot={false} />
                  <Line type="monotone" dataKey="ram" stroke="#60a5fa" dot={false} />
                  <Line type="monotone" dataKey="gpu" stroke="#34d399" dot={false} />
                </LineChart>
              </ResponsiveContainer>
            </SpotlightCard>
          </div>
        </>
      )}
    </div>
  );
}
