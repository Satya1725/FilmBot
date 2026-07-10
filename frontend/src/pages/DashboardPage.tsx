import { useEffect, useMemo, useState } from "react";
// import { getJSON } from "../api/client";
import "../styles/dashboard.css";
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
        ].slice(-40),
      );
    });

    es.onerror = () => {
      // Optional: show error state, reconnect logic is auto in EventSource
      // console.log("SSE disconnected, browser will retry...");
    };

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
    <div className="page dashboard-page">
      <Breadcrumb
        items={[
          { label: "Home", href: "/" },
          { label: "Dashboard", href: "/dashboard" },
        ]}
      />
      <div className="page-header">
        <h1>Dashboard</h1>
        <p>System + GPU metrics and charts for your film-bot machine.</p>
      </div>

      {!m ? (
        <Loader label="Loading metrics..." />
      ) : (
        <>
          <div className="metrics-grid">
            <div className="card">
              <div className="card-title">System</div>
              <div className="kv">
                CPU: <b>{m.system.cpu_percent}%</b>
              </div>
              <div className="kv">
                RAM: <b>{m.system.ram_percent}%</b>
              </div>
              <div className="kv">
                Disk: <b>{m.system.disk_percent}%</b>
              </div>
            </div>

            <div className="card">
              <div className="card-title">GPU</div>
              {m.gpu.available ? (
                <>
                  <div className="kv">
                    Util: <b>{m.gpu.gpu_util_percent}%</b>
                  </div>
                  {typeof m.gpu.temp_c === "number" && (
                    <div className="kv">
                      Temp: <b>{m.gpu.temp_c}°C</b>
                    </div>
                  )}
                  {typeof m.gpu.vram_used_mb === "number" &&
                    typeof m.gpu.vram_total_mb === "number" && (
                      <div className="kv">
                        VRAM:{" "}
                        <b>
                          {m.gpu.vram_used_mb}/{m.gpu.vram_total_mb} MB
                        </b>
                      </div>
                    )}
                </>
              ) : (
                <div className="muted">Not available: {m.gpu.reason}</div>
              )}
            </div>

            <div className="card">
              <div className="card-title">Model</div>
              <div className="kv">
                <b>{m.model.model_name}</b>
              </div>
            </div>
          </div>

          <div className="charts-grid">
            <div className="card chart">
              <div className="card-title">CPU vs GPU (Pie)</div>
              <ResponsiveContainer width="100%" height={260}>
                <PieChart>
                  <Pie dataKey="value" data={pieData} outerRadius={90} label />
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>

            <div className="card chart">
              <div className="card-title">Utilization Over Time (Line)</div>
              <ResponsiveContainer width="100%" height={260}>
                <LineChart data={history}>
                  <XAxis dataKey="t" hide />
                  <YAxis />
                  <Tooltip />
                  <Line type="monotone" dataKey="cpu" dot={false} />
                  <Line type="monotone" dataKey="ram" dot={false} />
                  <Line type="monotone" dataKey="gpu" dot={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        </>
      )}
    </div>
  );
}