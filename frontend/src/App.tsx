import { useEffect, useMemo, useState } from "react";
import {
  Activity,
  AlertTriangle,
  ArrowDownRight,
  ArrowUpRight,
  BarChart3,
  BatteryCharging,
  CheckCircle2,
  ChevronDown,
  CloudSun,
  Database,
  Download,
  Gauge,
  LayoutDashboard,
  Lightbulb,
  Radio,
  RefreshCw,
  ShieldCheck,
  Sun,
  Thermometer,
  Wifi,
  Zap,
  Clock3,
  Server,
  CalendarDays,
  Filter,
  Check,
  Info,
  Menu,
  X,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  loadDashboard,
  loadAnalyticsSummary,
  loadDailyAnalytics,
  loadReadings,
  loadDeviceSystem,
  loadMlHealth,
  loadLatestPrediction,
  startCloudDemo,
  stopCloudDemo,
  loadCloudDemoDashboard,
  type DeviceSystem,
  type MlHealth,
  type MlPrediction,
  type Dashboard,
  type Reading,
  type AnalyticsSummary,
  type DailyAnalytics,
} from "./api";

type Page =
  | "Overview"
  | "Live Monitoring"
  | "Performance"
  | "Panel Health"
  | "ML Insights"
  | "Alerts"
  | "System";
const nav: [Page, any][] = [
  ["Overview", LayoutDashboard],
  ["Live Monitoring", Activity],
  ["Performance", BarChart3],
  ["Panel Health", ShieldCheck],
  ["ML Insights", Lightbulb],
  ["Alerts", AlertTriangle],
  ["System", Radio],
];
const fmt = (n: number, d = 2) => Number(n || 0).toFixed(d);
const time = (s: string) =>
  new Date(s).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });

function downsample<T>(items: T[], maxPoints: number): T[] {
  if (items.length <= maxPoints) return items;
  const step = (items.length - 1) / (maxPoints - 1);
  return Array.from(
    { length: maxPoints },
    (_, i) => items[Math.round(i * step)],
  );
}

function groupAlertsByDay(alerts: any[]): [string, any[]][] {
  const groups = new Map<string, any[]>();
  [...alerts]
    .sort(
      (a, b) =>
        new Date(b.timestamp).getTime() - new Date(a.timestamp).getTime(),
    )
    .forEach((alert) => {
      const day = new Date(alert.timestamp).toLocaleDateString([], {
        weekday: "long",
        year: "numeric",
        month: "short",
        day: "numeric",
      });
      groups.set(day, [...(groups.get(day) || []), alert]);
    });
  return [...groups.entries()];
}

function Metric({
  label,
  value,
  unit,
  icon: Icon,
  note,
}: {
  label: string;
  value: string;
  unit?: string;
  icon: any;
  note: string;
}) {
  return (
    <article className="metric card">
      <div className="metric-top">
        <span>{label}</span>
        <span className="metric-icon">
          <Icon size={18} />
        </span>
      </div>
      <div className="metric-value">
        {value}
        <small>{unit}</small>
      </div>
      <div className="metric-note">{note}</div>
    </article>
  );
}
function EmptyNotice({ children }: { children: string }) {
  return (
    <div className="notice">
      <Info size={17} />
      <span>{children}</span>
    </div>
  );
}
export default function App() {
  const [data, setData] = useState<Dashboard | null>(null),
    [page, setPage] = useState<Page>("Overview");
  const [error, setError] = useState(""),
    [loading, setLoading] = useState(true),
    [updated, setUpdated] = useState(new Date());
  const [range, setRange] = useState("24h"),
    [mobileNav, setMobileNav] = useState(false);
  const [analytics, setAnalytics] = useState<AnalyticsSummary | null>(null);
  const [historicalReadings, setHistoricalReadings] = useState<Reading[]>([]);
  const [dailyAnalytics, setDailyAnalytics] = useState<DailyAnalytics | null>(
    null,
  );
  const [performanceLoading, setPerformanceLoading] = useState(false);
  const [performanceError, setPerformanceError] = useState("");
  const [deviceSystem, setDeviceSystem] = useState<DeviceSystem | null>(null);
  const [mlHealth, setMlHealth] = useState<MlHealth | null>(null);
  const [mlPrediction, setMlPrediction] = useState<MlPrediction | null>(null);
  const [mlPredictionError, setMlPredictionError] = useState("");
  const [demoSessionId, setDemoSessionId] = useState<string | null>(() =>
    window.localStorage.getItem("solarsense_demo_session"),
  );
  const [demoBusy, setDemoBusy] = useState(false);
  const [readAlertIds, setReadAlertIds] = useState<string[]>(() => {
    try {
      return JSON.parse(
        window.localStorage.getItem("solarsense_read_alerts") || "[]",
      );
    } catch {
      return [];
    }
  });
  function markAlertRead(id: string) {
    setReadAlertIds((previous) => {
      const next = previous.includes(id) ? previous : [...previous, id];
      window.localStorage.setItem(
        "solarsense_read_alerts",
        JSON.stringify(next),
      );
      return next;
    });
  }
  async function refresh() {
    try {
      let d: Dashboard;
      if (demoSessionId) {
        try {
          d = await loadCloudDemoDashboard(demoSessionId);
        } catch (demoError) {
          const message = demoError instanceof Error ? demoError.message : "";
          if (message.includes("HTTP 404") || message.includes("HTTP 410")) {
            window.localStorage.removeItem("solarsense_demo_session");
            setDemoSessionId(null);
            d = await loadDashboard();
          } else {
            throw demoError;
          }
        }
      } else {
        d = await loadDashboard();
      }
      setData(d);
      setError("");
      setUpdated(new Date());
      const [systemResult, modelResult] = await Promise.allSettled([
        loadDeviceSystem(),
        loadMlHealth(),
      ]);
      setDeviceSystem(
        systemResult.status === "fulfilled" ? systemResult.value : null,
      );
      setMlHealth(
        modelResult.status === "fulfilled" ? modelResult.value : null,
      );
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not reach API");
    } finally {
      setLoading(false);
    }
  }
  useEffect(() => {
    void refresh();
    const t = setInterval(() => void refresh(), 10000);
    return () => clearInterval(t);
  }, [demoSessionId]);
  useEffect(() => {
    if (page !== "Performance") return;

    let cancelled = false;

    async function loadPerformance() {
      setPerformanceLoading(true);
      setPerformanceError("");

      try {
        const now = new Date();
        const duration =
          range === "24h" ? 24 : range === "7d" ? 7 * 24 : 30 * 24;

        const start = new Date(
          now.getTime() - duration * 60 * 60 * 1000,
        ).toISOString();

        const end = now.toISOString();

        const [summary, readings, daily] = await Promise.all([
          loadAnalyticsSummary(range as "24h" | "7d" | "30d"),
          loadReadings({
            limit: 5000,
            start,
            end,
            deviceId: "solar-panel-01",
          }),
          loadDailyAnalytics(
            range === "24h" ? 1 : range === "7d" ? 7 : 30,
            "solar-panel-01",
            "Asia/Kolkata",
          ),
        ]);

        if (!cancelled) {
          setAnalytics(summary);
          setHistoricalReadings(readings.items);
          setDailyAnalytics(daily);
        }
      } catch (error) {
        if (!cancelled) {
          setPerformanceError(
            error instanceof Error
              ? error.message
              : "Could not load historical analytics",
          );
        }
      } finally {
        if (!cancelled) {
          setPerformanceLoading(false);
        }
      }
    }

    loadPerformance();

    return () => {
      cancelled = true;
    };
  }, [page, range]);
  async function handleStartDemo() {
    setDemoBusy(true);
    setError("");
    try {
      const session = await startCloudDemo();
      window.localStorage.setItem(
        "solarsense_demo_session",
        session.session_id,
      );
      setDemoSessionId(session.session_id);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not start cloud demo");
    } finally {
      setDemoBusy(false);
    }
  }

  async function handleStopDemo() {
    if (!demoSessionId) return;
    setDemoBusy(true);
    try {
      await stopCloudDemo(demoSessionId);
      window.localStorage.removeItem("solarsense_demo_session");
      setDemoSessionId(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not stop cloud demo");
    } finally {
      setDemoBusy(false);
    }
  }

  const summary = data?.summary,
    latest = summary?.latest;
  const chartData = useMemo(
    () => data?.history.map((r) => ({ ...r, label: time(r.timestamp) })) ?? [],
    [data],
  );
  const demo =
    import.meta.env.VITE_DEMO_MODE === "true" ||
    !summary ||
    summary.data_source !== "hardware" ||
    !summary.device_online;
  const activeAlerts = data?.alerts ?? [];
  function downloadCsv() {
    if (!data) return;
    const rows = [
      [
        "timestamp",
        "voltage_v",
        "current_a",
        "power_w",
        "panel_temp_c",
        "light_lux",
        "energy_wh",
        "source",
      ],
      ...data.history.map((r) => [
        r.timestamp,
        r.voltage_v,
        r.current_a,
        r.power_w,
        r.panel_temp_c,
        r.light_lux,
        r.energy_wh,
        r.source ?? "unknown",
      ]),
    ];
    const csv = rows.map((row) => row.join(",")).join("\n"),
      url = URL.createObjectURL(new Blob([csv], { type: "text/csv" })),
      a = document.createElement("a");
    a.href = url;
    a.download = "solarsense-readings.csv";
    a.click();
    URL.revokeObjectURL(url);
  }
  const changePage = (p: Page) => {
    setPage(p);
    setMobileNav(false);
  };
  const heading: Record<Page, string> = {
    Overview: "Solar overview",
    "Live Monitoring": "Live sensor monitoring",
    Performance: "Performance analytics",
    "Panel Health": "Panel health assessment",
    "ML Insights": "Machine learning insights",
    Alerts: "Alert centre",
    System: "System status",
  };
  return (
    <div className="shell">
      <aside className={`sidebar ${mobileNav ? "mobile-open" : ""}`}>
        <div className="brand">
          <div className="brand-mark">
            <Sun size={23} />
          </div>
          <div>
            <b>SolarSense</b>
            <span>ENERGY INTELLIGENCE</span>
          </div>
          <button className="mobile-close" onClick={() => setMobileNav(false)}>
            <X size={18} />
          </button>
        </div>
        <div className="device-card">
          <span className="device-dot" />
          <div>
            <b>Solar Panel 01</b>
            <small>ROCK LIGHT · RL-SP06 · 7W</small>
          </div>
          <ChevronDown size={15} />
        </div>
        <div className="nav-label">WORKSPACE</div>
        <nav>
          {nav.map(([name, Icon]) => (
            <button
              key={name}
              className={`nav-item ${page === name ? "active" : ""}`}
              onClick={() => changePage(name)}
            >
              <Icon size={18} />
              <span>{name}</span>
              {name === "Alerts" &&
                activeAlerts.some(
                  (a) => !a.acknowledged && !readAlertIds.includes(a.id),
                ) && <i className="nav-dot" />}
            </button>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="connection">
            <span className={`pulse ${error ? "offline" : ""}`} />
            <div>
              <b>Backend connection</b>
              <small>{error ? "Disconnected" : "API reachable"}</small>
            </div>
          </div>
          <small className="version">SOLARSENSE · VERSION 1.0</small>
        </div>
      </aside>
      <main className="main">
        <header className="topbar">
          <button className="mobile-menu" onClick={() => setMobileNav(true)}>
            <Menu size={20} />
          </button>
          <div className="breadcrumb">
            Workspace <span>/</span> {page}
          </div>
          <div className="top-actions">
            <span className={`connection-label ${error ? "bad" : ""}`}>
              <i /> {error ? "OFFLINE" : "API CONNECTED"}
            </span>
            <span className="updated">
              Updated{" "}
              {updated.toLocaleTimeString([], {
                hour: "2-digit",
                minute: "2-digit",
              })}
            </span>
            <button className="icon-button" onClick={refresh} title="Refresh">
              <RefreshCw size={16} />
            </button>
          </div>
        </header>
        <section className="content">
          <div className="page-heading">
            <div>
              <div className="eyebrow">SOLAR PERFORMANCE PLATFORM</div>
              <h1>{heading[page]}</h1>
              <p>
                {page === "Overview"
                  ? "Monitor energy production, panel conditions and system health."
                  : page === "Live Monitoring"
                    ? "Inspect the latest measurements from each connected sensor."
                    : page === "Performance"
                      ? "Review energy output and electrical performance over time."
                      : page === "Panel Health"
                        ? "Understand temperature, output and potential performance concerns."
                        : page === "ML Insights"
                          ? "Review model availability and anomaly estimates."
                          : page === "Alerts"
                            ? "Review system events and operational warnings."
                            : "Check backend, storage and sensor integration status."}
              </p>
            </div>
          </div>
          {error && (
            <div className="error-banner">
              <AlertTriangle size={17} />
              <span>
                <b>Backend unavailable.</b> {error}. Check the FastAPI server
                and API URL.
              </span>
            </div>
          )}
          {data && page === "Live Monitoring" && (
            <div className="demo-banner">
              <Info size={17} />
              <span>
                <b>
                  {demoSessionId
                    ? "CLOUD DEMO RUNNING"
                    : summary?.data_source === "hardware" &&
                        summary.device_online
                      ? "HARDWARE DATA ACTIVE"
                      : "SIMULATED / FALLBACK DATA"}
                </b>
                {" — "}
                {demoSessionId
                  ? "Cloud-generated readings are updating every 10 seconds. These are not physical sensor measurements."
                  : summary?.data_source === "hardware" && summary.device_online
                    ? "Physical sensor readings are active. You can start an isolated cloud demo without changing the hardware stream."
                    : "Start the cloud demo to generate a separate stream of simulated readings."}
              </span>
              <button
                className="demo-control-button"
                type="button"
                onClick={demoSessionId ? handleStopDemo : handleStartDemo}
                disabled={demoBusy}
              >
                {demoBusy
                  ? "PLEASE WAIT…"
                  : demoSessionId
                    ? "STOP DEMO"
                    : "START DEMO"}
              </button>
            </div>
          )}
          {loading && !data ? (
            <div className="loading-state">
              <RefreshCw className="spin" /> Connecting to SolarSense API…
            </div>
          ) : !data ? (
            <div className="empty-state">
              No data received. Start the backend and refresh.
            </div>
          ) : (
            <>
              {page === "Overview" && (
                <Overview
                  data={data}
                  chartData={chartData}
                  demo={!!demo}
                  onNavigate={changePage}
                  readAlertIds={readAlertIds}
                  onReadAlert={markAlertRead}
                />
              )}
              {page === "Live Monitoring" && (
                <LiveMonitoring
                  data={data}
                  demo={!!demo}
                  demoSessionId={demoSessionId}
                  demoBusy={demoBusy}
                  onStartDemo={handleStartDemo}
                  onStopDemo={handleStopDemo}
                />
              )}
              {page === "Performance" && (
                <Performance
                  data={data}
                  chartData={chartData}
                  range={range}
                  setRange={setRange}
                  onExport={downloadCsv}
                  analytics={analytics}
                  historicalReadings={historicalReadings}
                  dailyAnalytics={dailyAnalytics}
                  loading={performanceLoading}
                  error={performanceError}
                />
              )}
              {page === "Panel Health" && (
                <PanelHealth data={data} demo={!!demo} />
              )}
              {page === "ML Insights" && (
                <MLInsights
                  data={data}
                  demo={!!demo}
                  model={mlHealth}
                  prediction={mlPrediction}
                  predictionError={mlPredictionError}
                  onRunPrediction={async () => {
                    setMlPredictionError("");
                    try {
                      setMlPrediction(await loadLatestPrediction());
                    } catch (e) {
                      setMlPrediction(null);
                      setMlPredictionError(
                        e instanceof Error
                          ? e.message
                          : "Prediction unavailable",
                      );
                    }
                  }}
                />
              )}
              {page === "Alerts" && (
                <AlertsPage
                  alerts={activeAlerts}
                  readAlertIds={readAlertIds}
                  onRead={markAlertRead}
                />
              )}
              {page === "System" && (
                <SystemPage
                  data={data}
                  error={error}
                  system={deviceSystem}
                  model={mlHealth}
                />
              )}
            </>
          )}
          <footer>
            <span>SolarSense · Solar Energy & Health Monitoring</span>
            <span>Raspberry Pi · FastAPI · React</span>
          </footer>
        </section>
      </main>
    </div>
  );
}
function Overview({
  data,
  chartData,
  demo,
  onNavigate,
  readAlertIds,
  onReadAlert,
}: {
  data: Dashboard;
  chartData: any[];
  demo: boolean;
  onNavigate: (p: Page) => void;
  readAlertIds: string[];
  onReadAlert: (id: string) => void;
}) {
  const s = data.summary;
  const totalToday = Number(s.daily_energy_wh || 0);
  const unread = data.alerts.filter(
    (a) => !a.acknowledged && !readAlertIds.includes(a.id),
  ).length;
  const grouped = groupAlertsByDay(data.alerts).slice(0, 3);
  const todayChartData = chartData.filter(
    (r) => new Date(r.timestamp).toDateString() === new Date().toDateString(),
  );
  return (
    <>
      <div className="metrics-grid compact-metrics">
        <Metric
          label="Energy generated today"
          value={fmt(totalToday, 2)}
          unit="Wh"
          icon={BatteryCharging}
          note="Integrated backend energy"
        />
        <Metric
          label="Peak power today"
          value={fmt(s.peak_power_w)}
          unit="W"
          icon={Zap}
          note="Highest recorded output"
        />
        <Metric
          label="System uptime"
          value={s.uptime_pct ? fmt(s.uptime_pct, 1) : "—"}
          unit={s.uptime_pct ? "%" : ""}
          icon={Activity}
          note="Backend-reported uptime"
        />
        <Metric
          label="Alerts to review"
          value={String(unread)}
          unit="unread"
          icon={AlertTriangle}
          note="Requires your attention"
        />
      </div>
      <div className="two-column">
        <Panel
          title="Energy production today"
          subtitle="Power output trend from recorded readings"
          meta="W"
        >
          {todayChartData.length ? (
            <PowerChart data={downsample(todayChartData, 90)} />
          ) : (
            <EmptyNotice>No recorded readings are available yet.</EmptyNotice>
          )}
        </Panel>
        <Panel
          title="System at a glance"
          subtitle="Latest known operating conditions"
        >
          <div className="overview-facts">
            <div>
              <span>Device</span>
              <b className={s.device_online ? "good-text" : "warn-text"}>
                {s.device_online ? "Online" : "Offline"}
              </b>
            </div>
            <div>
              <span>Data source</span>
              <b>
                {s.data_source === "hardware"
                  ? "Raspberry Pi sensors"
                  : s.data_source === "simulated"
                    ? "Simulated"
                    : "Not confirmed"}
              </b>
            </div>
            <div>
              <span>Last sensor update</span>
              <b>
                {s.latest?.timestamp
                  ? new Date(s.latest.timestamp).toLocaleString()
                  : "Not available"}
              </b>
            </div>
            <div>
              <span>Light intensity</span>
              <b>{fmt(s.latest?.light_lux, 0)} lux</b>
            </div>
          </div>
          <button
            className="text-action"
            onClick={() => onNavigate("Live Monitoring")}
          >
            Open live monitoring →
          </button>
        </Panel>
      </div>
      <Section
        title="Recent alerts"
        subtitle="Grouped by day · newest first"
        action="View all"
        onAction={() => onNavigate("Alerts")}
        meta={`${unread} unread`}
      />
      {grouped.length ? (
        grouped.map(([day, alerts]) => (
          <div className="alert-day" key={day}>
            <div className="alert-day-title">{day}</div>
            <AlertList
              alerts={alerts.slice(0, 3)}
              onRead={onReadAlert}
              readAlertIds={readAlertIds}
            />
          </div>
        ))
      ) : (
        <div className="empty-state card">
          <CheckCircle2 size={24} />
          <b>All clear</b>
          <span>No alerts have been reported.</span>
        </div>
      )}
    </>
  );
}

function LiveMonitoring({
  data,
  demo,
  demoSessionId,
  demoBusy,
  onStartDemo,
  onStopDemo,
}: {
  data: Dashboard;
  demo: boolean;
  demoSessionId: string | null;
  demoBusy: boolean;
  onStartDemo: () => void;
  onStopDemo: () => void;
}) {
  const [range, setRange] = useState("24h");
  const history = useMemo(() => {
    const cutoff =
      Date.now() -
      ({ "1h": 3600000, "6h": 21600000, "24h": 86400000, "7d": 604800000 }[
        range
      ] || 86400000);
    return downsample(
      data.history
        .filter((r) => new Date(r.timestamp).getTime() >= cutoff)
        .map((r) => ({ ...r, label: time(r.timestamp) })),
      120,
    );
  }, [data.history, range]);
  const latest = data.summary.latest;
  const isFresh =
    !!latest?.timestamp &&
    Date.now() - new Date(latest.timestamp).getTime() <= 60000;
  const sensors = [
    ["Voltage", "voltage_v", "V", Zap, 2],
    ["Current", "current_a", "A", Activity, 3],
    ["Power", "power_w", "W", BatteryCharging, 2],
    ["Panel temperature", "panel_temp_c", "°C", Thermometer, 1],
    ["Light intensity", "light_lux", "lux", Sun, 0],
  ] as const;
  const values = history.map((r) => ({ ...r, label: time(r.timestamp) }));
  return (
    <>
      <div className="demo-banner live-demo-banner">
        <Info size={17} />
        <span>
          <b>
            {demoSessionId
              ? "CLOUD DEMO RUNNING"
              : demo
                ? "HARDWARE NOT CURRENTLY CONFIRMED"
                : "HARDWARE DATA ACTIVE"}
          </b>
          {" — "}
          {demoSessionId
            ? "Simulated readings are isolated from the physical device stream."
            : "Demo mode is available here only; it does not replace Raspberry Pi readings."}
        </span>
        <button
          className="demo-control-button"
          type="button"
          onClick={demoSessionId ? onStopDemo : onStartDemo}
          disabled={demoBusy}
        >
          {demoBusy
            ? "PLEASE WAIT…"
            : demoSessionId
              ? "STOP DEMO"
              : "START DEMO"}
        </button>
      </div>
      <Section
        title="Live sensor readings"
        subtitle="Values are shown only while the latest sample is fresh"
        meta="REFRESH · 10 SEC"
      />
      <div className="sensor-grid compact-sensor-grid">
        {sensors.map(([label, field, unit, Icon, decimals]) => (
          <article className="card sensor-card" key={field}>
            <div className="sensor-card-top">
              <span className="metric-icon">
                <Icon size={16} />
              </span>
              <span
                className={`reading-state ${isFresh ? "good-text" : "warn-text"}`}
              >
                {isFresh ? "LIVE" : "NO LIVE DATA"}
              </span>
            </div>
            <b>{label}</b>
            <strong>
              {isFresh ? fmt(Number(latest[field]), decimals) : "—"}{" "}
              <small>{unit}</small>
            </strong>
            <small>
              {isFresh
                ? "Latest physical/API sample"
                : "Waiting for a fresh sensor sample"}
            </small>
          </article>
        ))}
      </div>
      <div className="toolbar chart-toolbar">
        <div>
          <b>Sensor trends</b>
          <small>Historical samples · not a live value</small>
        </div>
        <div className="segmented">
          {["1h", "6h", "24h", "7d"].map((v) => (
            <button
              key={v}
              className={range === v ? "selected" : ""}
              onClick={() => setRange(v)}
            >
              {v}
            </button>
          ))}
        </div>
      </div>
      {history.length ? (
        <>
          <Panel
            title="Combined sensor trends"
            subtitle="Multiple measurement scales · use the legend to isolate a reading"
          >
            <CombinedReadingsChart data={values} />
          </Panel>
          <div className="two-column live-chart-grid">
            <Panel title="Voltage" subtitle="INA219 · volts">
              <SingleLine
                data={values}
                field="voltage_v"
                color="#3986c8"
                unit="V"
              />
            </Panel>
            <Panel title="Current" subtitle="INA219 · amps">
              <SingleLine
                data={values}
                field="current_a"
                color="#d99a42"
                unit="A"
              />
            </Panel>
            <Panel title="Power" subtitle="Calculated · watts">
              <SingleLine
                data={values}
                field="power_w"
                color="#16a58e"
                unit="W"
              />
            </Panel>
            <Panel title="Panel temperature" subtitle="DS18B20 · °C">
              <SingleLine
                data={values}
                field="panel_temp_c"
                color="#bd7955"
                unit="°C"
              />
            </Panel>
            <Panel title="Light intensity" subtitle="BH1750 · lux">
              <SingleLine
                data={values}
                field="light_lux"
                color="#9a82cc"
                unit="lux"
              />
            </Panel>
          </div>
        </>
      ) : (
        <div className="empty-state card">
          <Activity size={24} />
          <b>No historical samples in this period</b>
          <span>Try a wider time filter or check the device connection.</span>
        </div>
      )}
      <p className="small-muted">
        Live values are freshness-checked. Trend charts intentionally show
        stored historical samples. Older readings are never presented as
        current.
      </p>
    </>
  );
}

function Performance({
  data,
  range,
  setRange,
  onExport,
  analytics,
  historicalReadings,
  dailyAnalytics,
  loading,
  error,
}: {
  data: Dashboard;
  chartData: any[];
  range: string;
  setRange: (v: string) => void;
  onExport: () => void;
  analytics: AnalyticsSummary | null;
  historicalReadings: Reading[];
  dailyAnalytics: DailyAnalytics | null;
  loading: boolean;
  error: string;
}) {
  const [selectedDate, setSelectedDate] = useState<string | null>(null);
  const [dayReadings, setDayReadings] = useState<Reading[]>([]);
  const [dayLoading, setDayLoading] = useState(false);
  const [dayError, setDayError] = useState("");

  const filtered = downsample(
    historicalReadings.map((r) => ({
      ...r,
      label: time(r.timestamp),
    })),
    120,
  );

  const total = analytics?.energy_wh ?? 0;
  const peak = analytics?.peak_power_w ?? 0;

  async function selectDay(date: string, count: number) {
    if (count === 0) return;

    if (selectedDate === date) {
      setSelectedDate(null);
      setDayReadings([]);
      setDayError("");
      return;
    }

    setSelectedDate(date);
    setDayReadings([]);
    setDayError("");
    setDayLoading(true);

    try {
      // India local midnight converted to UTC.
      const start = new Date(`${date}T00:00:00+05:30`);

      const end = new Date(start.getTime() + 24 * 60 * 60 * 1000);

      const result = await loadReadings({
        limit: 5000,
        deviceId: "solar-panel-01",
        start: start.toISOString(),
        end: end.toISOString(),
      });

      setDayReadings(
        result.items.sort(
          (a, b) =>
            new Date(a.timestamp).getTime() - new Date(b.timestamp).getTime(),
        ),
      );
    } catch (error) {
      setDayError(
        error instanceof Error
          ? error.message
          : "Could not load readings for this date",
      );
    } finally {
      setDayLoading(false);
    }
  }

  function exportHistoricalCsv() {
    if (!historicalReadings.length) {
      onExport();
      return;
    }

    const rows = [
      [
        "timestamp",
        "voltage_v",
        "current_a",
        "power_w",
        "panel_temp_c",
        "light_lux",
        "energy_wh",
      ],
      ...historicalReadings.map((r) => [
        r.timestamp,
        r.voltage_v,
        r.current_a,
        r.power_w,
        r.panel_temp_c,
        r.light_lux,
        r.energy_wh,
      ]),
    ];

    const csv = rows.map((row) => row.join(",")).join("\n");
    const url = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));

    const a = document.createElement("a");
    a.href = url;
    a.download = `solarsense-${range}-readings.csv`;
    a.click();

    URL.revokeObjectURL(url);
  }

  return (
    <>
      <div className="toolbar">
        <div className="segmented">
          {["24h", "7d", "30d"].map((x) => (
            <button
              className={range === x ? "selected" : ""}
              onClick={() => setRange(x)}
              key={x}
            >
              {x}
            </button>
          ))}
        </div>

        <button
          className="outline-button"
          onClick={exportHistoricalCsv}
          disabled={loading || !historicalReadings.length}
        >
          <Download size={14} /> Export readings
        </button>
      </div>

      {loading && (
        <div className="notice">
          <RefreshCw size={17} />
          <span>Loading {range} historical analytics…</span>
        </div>
      )}

      {error && (
        <div className="error-banner">
          <AlertTriangle size={17} />
          <span>{error}</span>
        </div>
      )}

      <div className="metrics-grid three">
        <Metric
          label={`Energy · ${range}`}
          value={fmt(total, 4)}
          unit="Wh"
          icon={BatteryCharging}
          note="Backend analytics summary"
        />

        <Metric
          label="Peak recorded power"
          value={fmt(peak)}
          unit="W"
          icon={Zap}
          note="Selected period"
        />

        <Metric
          label="Data points"
          value={String(analytics?.readings_count ?? 0)}
          unit="records"
          icon={Database}
          note="Selected period"
        />
      </div>

      <Panel title="Power output" subtitle="Power versus timestamp" meta="W">
        {filtered.length ? (
          <PowerChart data={filtered} />
        ) : (
          <EmptyNotice>
            No historical readings are available for this period.
          </EmptyNotice>
        )}
      </Panel>

      <div className="two-column">
        <Panel title="Voltage history" subtitle="INA219 voltage readings">
          <SingleLine
            data={filtered}
            field="voltage_v"
            color="#3986c8"
            unit="V"
          />
        </Panel>

        <Panel title="Current history" subtitle="INA219 current readings">
          <SingleLine
            data={filtered}
            field="current_a"
            color="#d99a42"
            unit="A"
          />
        </Panel>
      </div>

      {dailyAnalytics && (
        <Panel
          title="Daily energy records"
          subtitle={`Daily aggregation · ${dailyAnalytics.timezone}`}
        >
          {dailyAnalytics.items.map((item) => {
            const selected = selectedDate === item.date;
            const hasReadings = item.readings_count > 0;

            return (
              <div key={item.date}>
                <button
                  type="button"
                  disabled={!hasReadings}
                  onClick={() => selectDay(item.date, item.readings_count)}
                  aria-expanded={selected}
                  style={{
                    width: "100%",
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    padding: "12px 4px",
                    border: 0,
                    borderBottom: "1px solid #e9eef2",
                    background: selected ? "#f0f8f8" : "transparent",
                    color: "inherit",
                    textAlign: "left",
                    cursor: hasReadings ? "pointer" : "default",
                    opacity: hasReadings ? 1 : 0.65,
                  }}
                >
                  <span>
                    {item.date}
                    {hasReadings && (
                      <small
                        style={{
                          display: "block",
                          color: "#16a394",
                          marginTop: 4,
                        }}
                      >
                        {selected ? "Hide readings" : "View readings"}
                      </small>
                    )}
                  </span>

                  <span style={{ textAlign: "right" }}>
                    <b>{fmt(item.energy_wh, 4)} Wh</b>
                    <small
                      style={{
                        display: "block",
                        color: "#8998a5",
                        marginTop: 4,
                      }}
                    >
                      {item.readings_count} readings
                    </small>
                  </span>
                </button>

                {selected && (
                  <div
                    style={{
                      padding: "14px 8px",
                      background: "#f8fafc",
                    }}
                  >
                    {dayLoading ? (
                      <div className="notice">
                        <RefreshCw size={16} />
                        Loading readings for {item.date}…
                      </div>
                    ) : dayError ? (
                      <div className="error-banner">{dayError}</div>
                    ) : dayReadings.length === 0 ? (
                      <EmptyNotice>
                        No readings were returned for this date.
                      </EmptyNotice>
                    ) : (
                      <>
                        <h3 style={{ marginBottom: 12 }}>
                          Readings for {item.date}
                        </h3>

                        <div className="day-summary-grid">
                          <div>
                            <span>Peak power</span>
                            <b>
                              {fmt(
                                Math.max(...dayReadings.map((x) => x.power_w)),
                                2,
                              )}{" "}
                              W
                            </b>
                          </div>
                          <div>
                            <span>Average voltage</span>
                            <b>
                              {fmt(
                                dayReadings.reduce(
                                  (n, x) => n + x.voltage_v,
                                  0,
                                ) / dayReadings.length,
                                2,
                              )}{" "}
                              V
                            </b>
                          </div>
                          <div>
                            <span>Average temperature</span>
                            <b>
                              {fmt(
                                dayReadings.reduce(
                                  (n, x) => n + x.panel_temp_c,
                                  0,
                                ) / dayReadings.length,
                                1,
                              )}{" "}
                              °C
                            </b>
                          </div>
                        </div>
                        <Panel
                          title="Selected day trend"
                          subtitle="Aggregated visual trend · chart points reduced for readability"
                        >
                          <CombinedReadingsChart
                            data={downsample(
                              dayReadings.map((x) => ({
                                ...x,
                                label: time(x.timestamp),
                              })),
                              90,
                            )}
                          />
                        </Panel>
                      </>
                    )}
                  </div>
                )}
              </div>
            );
          })}
        </Panel>
      )}

      {!loading && !error && (
        <EmptyNotice>
          Analytics are calculated from records stored by the backend.
          Historical accuracy depends on sampling frequency and data
          availability.
        </EmptyNotice>
      )}
    </>
  );
}

function PanelHealth({ data }: { data: Dashboard; demo: boolean }) {
  const r = data.summary.latest;
  const s = data.summary;
  const temp = Number(r.panel_temp_c);
  const status =
    s.device_online &&
    s.sensor_status &&
    Object.values(s.sensor_status).every(Boolean)
      ? "Measurements available"
      : "Incomplete measurements";
  return (
    <>
      <div className="health-hero card">
        <div className="health-score health-neutral">
          <div>
            <b>—</b>
            <small>NO SCORE</small>
          </div>
        </div>
        <div>
          <span className="eyebrow">MEASURED PANEL CONDITION</span>
          <h2>{status}</h2>
          <p>
            Panel health is based on real sensor measurements. A degradation
            score is not displayed until a calibrated baseline and validated
            diagnostic model are available.
          </p>
        </div>
      </div>
      <div className="metrics-grid">
        <Metric
          label="Panel temperature"
          value={fmt(temp, 1)}
          unit="°C"
          icon={Thermometer}
          note="Latest DS18B20 measurement"
        />
        <Metric
          label="Output power"
          value={fmt(r.power_w)}
          unit="W"
          icon={Zap}
          note="Measured voltage × current"
        />
        <Metric
          label="Light intensity"
          value={fmt(r.light_lux, 0)}
          unit="lux"
          icon={Sun}
          note="BH1750 illuminance"
        />
        <Metric
          label="Peak output"
          value={fmt(s.peak_power_w)}
          unit="W"
          icon={Gauge}
          note="Backend recorded peak"
        />
      </div>
      <div className="two-column">
        <Panel
          title="Electrical measurements"
          subtitle="Actual readings supplied by the device"
        >
          <div className="health-facts">
            <div>
              <span>Voltage</span>
              <b>{fmt(r.voltage_v)} V</b>
            </div>
            <div>
              <span>Current</span>
              <b>{fmt(r.current_a, 3)} A</b>
            </div>
            <div>
              <span>Power</span>
              <b>{fmt(r.power_w)} W</b>
            </div>
          </div>
        </Panel>
        <Panel
          title="Condition checks"
          subtitle="Availability checks, not a degradation diagnosis"
        >
          <div className="health-facts">
            <div>
              <span>Device connection</span>
              <b>{s.device_online ? "Online" : "Offline"}</b>
            </div>
            <div>
              <span>Sensor reporting</span>
              <b>
                {Object.values(s.sensor_status || {}).filter(Boolean).length}/
                {Object.keys(s.sensor_status || {}).length || 0} available
              </b>
            </div>
            <div>
              <span>Temperature reading</span>
              <b>{Number.isFinite(temp) ? "Received" : "Unavailable"}</b>
            </div>
          </div>
        </Panel>
      </div>
      <EmptyNotice>
        To calculate actual panel health or detect degradation, the backend
        needs a clean-panel reference curve, calibrated irradiance (W/m²),
        repeatable operating conditions and a validated model. Lux alone is not
        irradiance.
      </EmptyNotice>
    </>
  );
}

function MLInsights({
  data,
  demo,
  model,
  prediction,
  predictionError,
  onRunPrediction,
}: {
  data: Dashboard;
  demo: boolean;
  model: MlHealth | null;
  prediction: MlPrediction | null;
  predictionError: string;
  onRunPrediction: () => void;
}) {
  const detectionLabels: Record<string, string> = {
    rule_based: "Rule-based detection",
    static_isolation_forest: "Static anomaly detection",
    temporal_isolation_forest: "Temporal anomaly detection",
    hybrid: "Hybrid detection",
  };

  return (
    <>
      <div className="ml-banner">
        <Lightbulb size={22} />
        <div>
          <b>
            {model?.ready
              ? "Anomaly detection models loaded"
              : "ML models unavailable"}
          </b>
          <span>
            {model?.model_scope ||
              "Statistical anomaly detection using Isolation Forest models."}
          </span>
        </div>
      </div>

      <div className="two-column">
        <Panel title="Model readiness" subtitle="Backend inference service">
          <div className="ml-status">
            <span
              className={`large-status ${
                model?.ready ? "available" : "pending"
              }`}
            >
              {model?.ready ? "READY" : "NOT READY"}
            </span>

            <div className="system-row">
              <b>Static Isolation Forest</b>
              <span>
                {model?.static_anomaly_model_ready ? "Loaded" : "Unavailable"}
              </span>
            </div>

            <div className="system-row">
              <b>Temporal Isolation Forest</b>
              <span>
                {model?.temporal_anomaly_model_ready ? "Loaded" : "Unavailable"}
              </span>
            </div>

            <p>{model?.model_type || "Model status unavailable"}</p>
          </div>
        </Panel>

        <Panel
          title="Latest anomaly analysis"
          subtitle="Analysis of the latest stored hardware reading"
        >
          {prediction ? (
            <div className="ml-status">
              <b>{prediction.source.replace(/_/g, " ")}</b>

              <p>Reading source: {prediction.reading_source}</p>

              <small>
                Reading:{" "}
                {new Date(prediction.reading_timestamp).toLocaleString()}
              </small>

              <small>
                Analyzed:{" "}
                {new Date(prediction.prediction_timestamp).toLocaleString()}
              </small>
            </div>
          ) : (
            <div className="ml-status">
              <span className="large-status pending">NO ANALYSIS</span>
              <p>
                {predictionError ||
                  "No hardware prediction has been generated yet."}
              </p>
            </div>
          )}

          <button
            className="outline-button"
            type="button"
            disabled={!model?.ready || demo}
            onClick={onRunPrediction}
          >
            Run anomaly analysis
          </button>
        </Panel>
      </div>

      {prediction && (
        <>
          <Panel
            title="Detection results"
            subtitle="Four complementary anomaly-detection methods"
          >
            {Object.entries(prediction.detections).map(([method, result]) => (
              <div className="system-row" key={method}>
                <div>
                  <b>{detectionLabels[method] || method}</b>
                  <pre
                    style={{
                      whiteSpace: "pre-wrap",
                      overflowWrap: "anywhere",
                      fontSize: "12px",
                      marginTop: "8px",
                    }}
                  >
                    {JSON.stringify(result, null, 2)}
                  </pre>
                </div>
              </div>
            ))}
          </Panel>

          <Panel
            title="Sensor features"
            subtitle="Values used during anomaly analysis"
          >
            {Object.entries(prediction.features).map(([feature, value]) => (
              <div className="system-row" key={feature}>
                <b>{feature.replace(/_/g, " ")}</b>
                <span>
                  {typeof value === "number" ? fmt(value, 3) : String(value)}
                </span>
              </div>
            ))}
          </Panel>

          <Panel
            title="Interpretation"
            subtitle="How to understand this analysis"
          >
            <p>{prediction.interpretation}</p>
          </Panel>
        </>
      )}

      <EmptyNotice>
        {demo
          ? "Demo mode is active. ML inference is disabled for demo readings."
          : "Anomaly detection identifies unusual statistical patterns. An anomaly is not proof of a specific panel fault. Physical hardware readings and independent validation are required for reliable evaluation."}
      </EmptyNotice>
    </>
  );
}

function AlertsPage({
  alerts,
  readAlertIds,
  onRead,
}: {
  alerts: any[];
  readAlertIds: string[];
  onRead: (id: string) => void;
}) {
  const unread = alerts.filter(
    (a) => !a.acknowledged && !readAlertIds.includes(a.id),
  );
  const grouped = groupAlertsByDay(
    alerts.filter((a) => a.acknowledged || readAlertIds.includes(a.id)),
  );
  return (
    <>
      <Section
        title="Alerts"
        subtitle="New alerts stay highlighted until opened"
        meta={`${unread.length} UNREAD`}
      />
      {unread.length > 0 && (
        <Panel
          title="Needs your attention"
          subtitle="Open an alert to mark it as read"
        >
          <AlertList
            alerts={unread}
            onRead={onRead}
            readAlertIds={readAlertIds}
          />
        </Panel>
      )}
      {grouped.length ? (
        grouped.map(([day, items]) => (
          <div className="alert-day" key={day}>
            <div className="alert-day-title">{day}</div>
            <AlertList
              alerts={items}
              onRead={onRead}
              readAlertIds={readAlertIds}
            />
          </div>
        ))
      ) : unread.length === 0 ? (
        <div className="empty-state card">
          <CheckCircle2 size={26} />
          <b>No alerts to review</b>
          <span>New device or system alerts will appear here.</span>
        </div>
      ) : null}
    </>
  );
}
function SystemPage({
  data,
  error,
  system,
  model,
}: {
  data: Dashboard;
  error: string;
  system: DeviceSystem | null;
  model: MlHealth | null;
}) {
  const rows = [
    [
      "FastAPI backend",
      error ? `Disconnected · ${error}` : "Responding to dashboard requests",
      !error,
    ],
    ["Dashboard API", "Dashboard endpoint returned data", true],
    [
      "Database",
      error
        ? "Unavailable · API request failed"
        : "API database query succeeded",
      !error,
    ],
    [
      "Device agent",
      system?.online
        ? `Online · ${system.status}`
        : `Offline · ${system?.last_seen ? "last heartbeat " + new Date(system.last_seen).toLocaleString() : "no heartbeat received"}`,
      !!system?.online,
    ],
    [
      "INA219",
      system?.sensors?.INA219
        ? "Healthy · readings received"
        : system?.sensor_errors?.INA219 ||
          "Not reporting · check I²C wiring, address 0x40 and permissions",
      !!system?.sensors?.INA219,
    ],
    [
      "DS18B20",
      system?.sensors?.DS18B20
        ? "Healthy · readings received"
        : system?.sensor_errors?.DS18B20 ||
          "Not reporting · check 1-Wire overlay, probe and GPIO wiring",
      !!system?.sensors?.DS18B20,
    ],
    [
      "BH1750",
      system?.sensors?.BH1750
        ? "Healthy · readings received"
        : system?.sensor_errors?.BH1750 ||
          "Not reporting · check I²C wiring and address 0x23",
      !!system?.sensors?.BH1750,
    ],

    [
      "ML inference",
      model?.ready
        ? `Ready · ${model.model_type}`
        : `Unavailable · ${
            model
              ? Object.keys(model.load_errors || {}).join(", ") ||
                "Models not ready"
              : "Backend unavailable"
          }`,
      !!model?.ready,
    ],
  ];
  return (
    <>
      <Section
        title="System components"
        subtitle="Connection and integration readiness"
      />
      <div className="system-list card">
        {rows.map(([name, status, ok]) => (
          <div className="system-row" key={String(name)}>
            <span className="system-icon">
              <Server size={17} />
            </span>
            <b>{name}</b>
            <span>{status}</span>
            <i className={ok ? "ok" : "pending"}>{ok ? "READY" : "CHECK"}</i>
          </div>
        ))}
      </div>
      <div className="two-column">
        <Panel
          title="Device heartbeat"
          subtitle="Latest Raspberry Pi agent status"
        >
          <div className="health-facts">
            <div>
              <span>Device ID</span>
              <b>{system?.device_id || "Not registered"}</b>
            </div>
            <div>
              <span>Agent version</span>
              <b>{system?.agent_version || "Unknown"}</b>
            </div>
            <div>
              <span>Data source</span>
              <b>{system?.source || data.summary.data_source}</b>
            </div>
            <div>
              <span>Last heartbeat</span>
              <b>
                {system?.last_seen
                  ? new Date(system.last_seen).toLocaleString()
                  : "Never received"}
              </b>
            </div>
          </div>
          {system && Object.keys(system.sensor_errors || {}).length > 0 && (
            <div className="notice">
              Sensor errors:{" "}
              {Object.entries(system.sensor_errors)
                .map(([sensor, message]) => `${sensor}: ${message}`)
                .join(" · ")}
            </div>
          )}
        </Panel>
        <Panel title="Backend information" subtitle="API connection">
          <div className="health-facts">
            <div>
              <span>Service</span>
              <b>SolarSense API</b>
            </div>
            <div>
              <span>API version</span>
              <b>2.1.0</b>
            </div>
            <div>
              <span>Refresh interval</span>
              <b>10 seconds</b>
            </div>
          </div>
        </Panel>
        <Panel title="Latest record" subtitle="Timestamp supplied by backend">
          <div className="big-reading date-reading">
            {new Date(data.summary.latest.timestamp).toLocaleString()}
          </div>
          <p className="small-muted">
            Confirm that incoming timestamps are current and that sensor
            readings are not stale.
          </p>
        </Panel>
      </div>
    </>
  );
}
function Section({
  title,
  subtitle,
  meta,
  action,
  onAction,
}: {
  title: string;
  subtitle: string;
  meta?: string;
  action?: string;
  onAction?: () => void;
}) {
  return (
    <div className="section-head">
      <div>
        <h2>{title}</h2>
        <p>{subtitle}</p>
      </div>
      {action ? (
        <button className="text-action" onClick={onAction}>
          {action} →
        </button>
      ) : (
        meta && <span className="section-meta">{meta}</span>
      )}
    </div>
  );
}
function Panel({
  title,
  subtitle,
  meta,
  children,
}: {
  title: string;
  subtitle: string;
  meta?: string;
  children: any;
}) {
  return (
    <section className="card panel">
      <div className="panel-head">
        <div>
          <h3>{title}</h3>
          <p>{subtitle}</p>
        </div>
        {meta && <span className="section-meta">{meta}</span>}
      </div>
      {children}
    </section>
  );
}
function PowerChart({ data }: { data: any[] }) {
  return (
    <div className="chart">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data}>
          <defs>
            <linearGradient id="powerArea" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#16ad99" stopOpacity={0.24} />
              <stop offset="100%" stopColor="#16ad99" stopOpacity={0} />
            </linearGradient>
          </defs>
          <CartesianGrid
            strokeDasharray="3 5"
            vertical={false}
            stroke="#e9eef2"
          />
          <XAxis
            dataKey="label"
            tick={{ fontSize: 10, fill: "#8998a5" }}
            axisLine={false}
            tickLine={false}
            interval="preserveStartEnd"
          />
          <YAxis
            tick={{ fontSize: 10, fill: "#8998a5" }}
            axisLine={false}
            tickLine={false}
            width={36}
          />
          <Tooltip />
          <Area
            dataKey="power_w"
            name="Power"
            type="monotone"
            stroke="#16ad99"
            strokeWidth={2.4}
            fill="url(#powerArea)"
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}
function CombinedReadingsChart({ data }: { data: any[] }) {
  return (
    <div className="chart tall">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data}>
          <CartesianGrid
            strokeDasharray="3 5"
            vertical={false}
            stroke="#e9eef2"
          />
          <XAxis
            dataKey="label"
            tick={{ fontSize: 9, fill: "#8998a5" }}
            axisLine={false}
            tickLine={false}
            minTickGap={28}
          />
          <YAxis
            yAxisId="electrical"
            tick={{ fontSize: 9 }}
            axisLine={false}
            tickLine={false}
            width={34}
          />
          <YAxis
            yAxisId="environment"
            orientation="right"
            tick={{ fontSize: 9 }}
            axisLine={false}
            tickLine={false}
            width={42}
          />
          <Tooltip />
          <Legend />
          <Line
            yAxisId="electrical"
            dataKey="voltage_v"
            name="Voltage (V)"
            stroke="#3986c8"
            dot={false}
            strokeWidth={2}
          />
          <Line
            yAxisId="electrical"
            dataKey="current_a"
            name="Current (A)"
            stroke="#d99a42"
            dot={false}
            strokeWidth={2}
          />
          <Line
            yAxisId="electrical"
            dataKey="power_w"
            name="Power (W)"
            stroke="#16a58e"
            dot={false}
            strokeWidth={2}
          />
          <Line
            yAxisId="environment"
            dataKey="panel_temp_c"
            name="Temperature (°C)"
            stroke="#bd7955"
            dot={false}
            strokeWidth={2}
          />
          <Line
            yAxisId="environment"
            dataKey="light_lux"
            name="Light (lux)"
            stroke="#9a82cc"
            dot={false}
            strokeWidth={2}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

function MultiChart({ data }: { data: Reading[] }) {
  const d = data.map((r) => ({ ...r, label: time(r.timestamp) }));
  return (
    <div className="chart tall">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={d}>
          <CartesianGrid
            strokeDasharray="3 5"
            vertical={false}
            stroke="#e9eef2"
          />
          <XAxis
            dataKey="label"
            tick={{ fontSize: 10 }}
            axisLine={false}
            tickLine={false}
          />
          <YAxis
            yAxisId="left"
            tick={{ fontSize: 10 }}
            axisLine={false}
            tickLine={false}
          />
          <Tooltip />
          <Legend />
          <Line
            yAxisId="left"
            dataKey="voltage_v"
            name="Voltage (V)"
            stroke="#3986c8"
            dot={false}
          />
          <Line
            yAxisId="left"
            dataKey="panel_temp_c"
            name="Temperature (°C)"
            stroke="#dc9650"
            dot={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
function SingleLine({
  data,
  field,
  color,
  unit,
}: {
  data: any[];
  field: string;
  color: string;
  unit: string;
}) {
  return (
    <div className="chart">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data}>
          <CartesianGrid
            strokeDasharray="3 5"
            vertical={false}
            stroke="#e9eef2"
          />
          <XAxis
            dataKey="label"
            tick={{ fontSize: 10 }}
            axisLine={false}
            tickLine={false}
          />
          <YAxis tick={{ fontSize: 10 }} axisLine={false} tickLine={false} />
          <Tooltip />
          <Line
            dataKey={field}
            name={unit}
            stroke={color}
            strokeWidth={2}
            dot={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
function Env({
  icon: Icon,
  label,
  value,
}: {
  icon: any;
  label: string;
  value: string;
}) {
  return (
    <div className="env-item">
      <span>
        <Icon size={18} />
      </span>
      <small>{label}</small>
      <b>{value}</b>
    </div>
  );
}
function SensorList({ sensors }: { sensors: Record<string, boolean> }) {
  return (
    <div className="sensor-list">
      {Object.entries(sensors).map(([name, ok]) => (
        <div key={name}>
          <span className={ok ? "sensor-ok" : "sensor-off"} />
          <b>{name}</b>
          <small>{ok ? "Reported by API" : "Not reporting"}</small>
        </div>
      ))}
    </div>
  );
}
function AlertList({
  alerts,
  onRead,
  readAlertIds = [],
}: {
  alerts: any[];
  onRead?: (id: string) => void;
  readAlertIds?: string[];
}) {
  return (
    <div className="alert-list">
      {alerts.map((a) => {
        const read = !!a.acknowledged || readAlertIds.includes(a.id);
        return (
          <button
            type="button"
            className={`alert-row alert-row-button ${read ? "is-read" : "is-unread"}`}
            key={a.id}
            onClick={() => onRead?.(a.id)}
            title={read ? "Alert already read" : "Open and mark as read"}
          >
            <span className={`alert-icon ${a.severity}`}>
              <AlertTriangle size={16} />
            </span>
            <span className="alert-copy">
              <b>{a.title}</b>
              <small>{a.message}</small>
            </span>
            <time>
              {new Date(a.timestamp).toLocaleTimeString([], {
                hour: "2-digit",
                minute: "2-digit",
              })}
            </time>
            <span className={`severity ${a.severity}`}>{a.severity}</span>
            {!read && <i className="unread-dot" />}
          </button>
        );
      })}
    </div>
  );
}
