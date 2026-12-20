import { useEffect, useRef, useState } from 'react';
import maplibregl from 'maplibre-gl';
import { Navigation, Play, Plus, Truck } from 'lucide-react';

const API = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:4112/api/v1';

interface Vehicle { id: number; code: string; driver_name: string; capacity_kg: number; depot_lat: number; depot_lng: number; }
interface Stop { id: number; code: string; customer_name: string; demand_kg: number; lat: number; lng: number; window_start_min: number; window_end_min: number; }
interface RouteLeg { vehicle_id: number; vehicle_code?: string; driver_name?: string; distance_km: number; load_kg: number; sequence: Array<{ id: number; code: string; customer: string; lat: number; lng: number; demand_kg: number }>; }
interface RoutePlan { plan_id?: number; name: string; total_distance_km: number; total_duration_min: number; utilization_pct: number; legs: RouteLeg[]; }

const COLORS = ['#38bdf8', '#34d399', '#fbbf24', '#f472b6'];

export default function App() {
  const mapContainer = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);
  const [vehicles, setVehicles] = useState<Vehicle[]>([]);
  const [stops, setStops] = useState<Stop[]>([]);
  const [plan, setPlan] = useState<RoutePlan | null>(null);
  const [optimizing, setOptimizing] = useState(false);
  const [customerName, setCustomerName] = useState('');
  const [demandKg, setDemandKg] = useState(240);

  async function loadData() {
    const [vRes, sRes] = await Promise.all([fetch(`${API}/vehicles`), fetch(`${API}/stops`)]);
    setVehicles(await vRes.json());
    setStops(await sRes.json());
  }

  async function runOptimize() {
    setOptimizing(true);
    try {
      const res = await fetch(`${API}/routes/optimize`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: `Dispatch ${new Date().toLocaleTimeString()}` }),
      });
      setPlan(await res.json());
    } finally {
      setOptimizing(false);
    }
  }

  async function addStop(e: React.FormEvent) {
    e.preventDefault();
    if (!customerName.trim()) return;
    await fetch(`${API}/stops`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        code: `STP-${Math.floor(200 + Math.random() * 799)}`,
        customer_name: customerName,
        demand_kg: demandKg,
        lat: 37.72 + Math.random() * 0.12,
        lng: -122.46 + Math.random() * 0.18,
      }),
    });
    setCustomerName('');
    await loadData();
  }

  useEffect(() => {
    loadData();
  }, []);

  useEffect(() => {
    if (!mapContainer.current || mapRef.current) return;
    mapRef.current = new maplibregl.Map({
      container: mapContainer.current,
      style: 'https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json',
      center: [-122.38, 37.77],
      zoom: 10.5,
    });
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    const markers: maplibregl.Marker[] = [];
    stops.forEach((s) => {
      const m = new maplibregl.Marker({ color: '#38bdf8' }).setLngLat([s.lng, s.lat]).setPopup(new maplibregl.Popup().setText(`${s.code}: ${s.customer_name} (${s.demand_kg}kg)`)).addTo(map);
      markers.push(m);
    });
    return () => markers.forEach((m) => m.remove());
  }, [stops]);

  return (
    <div className="min-h-screen bg-slate-950 p-4 text-slate-100 lg:p-6">
      <header className="mb-6 flex flex-wrap items-center justify-between gap-4 border-b border-slate-800 pb-4">
        <div className="flex items-center gap-3">
          <div className="rounded-lg bg-sky-500/20 p-2 text-sky-400"><Navigation className="h-5 w-5" /></div>
          <div>
            <h1 className="text-xl font-bold text-white">RouteMind Fleet Optimizer</h1>
            <p className="text-xs text-slate-400">OR-Tools VRPTW · PostGIS · Dynamic Re-Planning</p>
          </div>
        </div>
        <button type="button" onClick={runOptimize} disabled={optimizing} className="inline-flex items-center gap-2 rounded-lg bg-sky-600 px-4 py-2 text-xs font-semibold text-white hover:bg-sky-500 disabled:opacity-50">
          <Play className="h-3.5 w-3.5" />
          {optimizing ? 'Solving VRPTW...' : 'Optimize Fleet Routes'}
        </button>
      </header>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="space-y-4 lg:col-span-2">
          <div ref={mapContainer} className="h-80 w-full overflow-hidden rounded-xl border border-slate-800 bg-slate-900" />
          {plan && (
            <div className="grid grid-cols-3 gap-3">
              <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-3.5">
                <span className="text-xs text-slate-400">Total Distance</span>
                <p className="mt-1 font-mono text-lg font-bold text-white">{plan.total_distance_km} km</p>
              </div>
              <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-3.5">
                <span className="text-xs text-slate-400">Est. Duration</span>
                <p className="mt-1 font-mono text-lg font-bold text-emerald-300">{plan.total_duration_min} min</p>
              </div>
              <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-3.5">
                <span className="text-xs text-slate-400">Fleet Utilization</span>
                <p className="mt-1 font-mono text-lg font-bold text-sky-300">{plan.utilization_pct}%</p>
              </div>
            </div>
          )}
          <div className="space-y-2">
            {(plan?.legs ?? []).map((leg, i) => (
              <div key={leg.vehicle_id} className="rounded-xl border border-slate-800 bg-slate-900/70 p-3.5 text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-white" style={{ color: COLORS[i % COLORS.length] }}>
                    <Truck className="mr-1.5 inline h-3.5 w-3.5" />
                    {leg.vehicle_code ?? `Vehicle ${leg.vehicle_id}`} · {leg.driver_name ?? 'Driver'}
                  </span>
                  <span className="font-mono text-slate-300">{leg.load_kg} kg · {leg.distance_km} km</span>
                </div>
                <p className="mt-1.5 text-slate-400">
                  Depot → {leg.sequence.map((s) => s.code).join(' → ') || 'Idle'} → Depot
                </p>
              </div>
            ))}
          </div>
        </div>

        <aside className="space-y-4">
          <form onSubmit={addStop} className="space-y-2.5 rounded-xl border border-slate-800 bg-slate-900/70 p-4 text-xs">
            <h2 className="font-semibold text-white">Add Dynamic Delivery Stop</h2>
            <input value={customerName} onChange={(e) => setCustomerName(e.target.value)} placeholder="Customer Name" className="w-full rounded border border-slate-700 bg-slate-950 px-3 py-2 text-white" required />
            <input type="number" min={10} max={2000} value={demandKg} onChange={(e) => setDemandKg(Number(e.target.value))} className="w-full rounded border border-slate-700 bg-slate-950 px-3 py-2 text-white" />
            <button type="submit" className="inline-flex w-full items-center justify-center gap-1.5 rounded-lg bg-emerald-600 py-2 font-semibold text-white hover:bg-emerald-500">
              <Plus className="h-3.5 w-3.5" /> Add Stop
            </button>
          </form>

          <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 text-xs">
            <h2 className="mb-2 font-semibold text-white">Active Fleet ({vehicles.length})</h2>
            <div className="space-y-2">
              {vehicles.map((v) => (
                <div key={v.id} className="flex justify-between rounded border border-slate-800 bg-slate-950/60 px-2.5 py-2">
                  <span>{v.code} · {v.driver_name}</span>
                  <span className="font-mono text-sky-300">{v.capacity_kg} kg</span>
                </div>
              ))}
            </div>
          </div>
        </aside>
      </div>
    </div>
  );
}
