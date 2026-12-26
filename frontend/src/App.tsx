import { useEffect, useRef, useState } from 'react';
import maplibregl from 'maplibre-gl';
import { History, Navigation, Play, Plus, Trash2, Truck } from 'lucide-react';

const API = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:4112/api/v1';

interface Vehicle { id: number; code: string; driver_name: string; capacity_kg: number; depot_lat: number; depot_lng: number; }
interface Stop { id: number; code: string; customer_name: string; demand_kg: number; lat: number; lng: number; window_start_min: number; window_end_min: number; }
interface RouteLeg { vehicle_id: number; vehicle_code?: string; driver_name?: string; depot_lat?: number; depot_lng?: number; distance_km: number; load_kg: number; sequence: Array<{ id: number; code: string; customer: string; lat: number; lng: number; demand_kg: number }>; }
interface RoutePlan { id?: number; plan_id?: number; name: string; total_distance_km: number; total_duration_min: number; utilization_pct: number; legs: RouteLeg[]; }

const COLORS = ['#38bdf8', '#34d399', '#fbbf24', '#f472b6'];

export default function App() {
  const mapContainer = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);
  const [vehicles, setVehicles] = useState<Vehicle[]>([]);
  const [stops, setStops] = useState<Stop[]>([]);
  const [plans, setPlans] = useState<RoutePlan[]>([]);
  const [plan, setPlan] = useState<RoutePlan | null>(null);
  const [optimizing, setOptimizing] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');
  const [stopCode, setStopCode] = useState('STP-201');
  const [customerName, setCustomerName] = useState('');
  const [demandKg, setDemandKg] = useState(240);
  const [lat, setLat] = useState(37.768);
  const [lng, setLng] = useState(-122.412);

  async function loadData() {
    setErrorMsg('');
    try {
      const [vRes, sRes, pRes] = await Promise.all([
        fetch(`${API}/vehicles`),
        fetch(`${API}/stops`),
        fetch(`${API}/routes/plans`),
      ]);
      if (!vRes.ok || !sRes.ok || !pRes.ok) throw new Error('Failed to fetch fleet state');
      const [vData, sData, pData] = await Promise.all([vRes.json(), sRes.json(), pRes.json()]);
      setVehicles(vData);
      setStops(sData);
      setPlans(pData);
      if (!plan && pData.length > 0) setPlan(pData[0]);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Network error loading fleet data');
    }
  }

  async function runOptimize() {
    setOptimizing(true);
    setErrorMsg('');
    try {
      const res = await fetch(`${API}/routes/optimize`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: `Dispatch ${new Date().toLocaleTimeString()}` }),
      });
      const body = await res.json();
      if (!res.ok) {
        const msg = Array.isArray(body.detail) ? body.detail.map((d: any) => d.msg).join(', ') : String(body.detail ?? 'Optimization failed');
        throw new Error(msg);
      }
      setPlan(body);
      await loadData();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Optimization failed');
    } finally {
      setOptimizing(false);
    }
  }

  async function addStop(e: React.FormEvent) {
    e.preventDefault();
    if (!customerName.trim() || !stopCode.trim()) return;
    setErrorMsg('');
    const res = await fetch(`${API}/stops`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ code: stopCode.trim(), customer_name: customerName.trim(), demand_kg: demandKg, lat, lng }),
    });
    const body = await res.json();
    if (!res.ok) {
      const msg = Array.isArray(body.detail) ? body.detail.map((d: any) => d.msg).join(', ') : String(body.detail ?? 'Failed to add stop');
      setErrorMsg(msg);
      return;
    }
    setCustomerName('');
    setStopCode(`STP-${Math.floor(200 + Math.random() * 799)}`);
    await loadData();
  }

  async function removeStop(id: number) {
    setErrorMsg('');
    const res = await fetch(`${API}/stops/${id}`, { method: 'DELETE' });
    if (!res.ok) {
      setErrorMsg('Failed to remove stop');
      return;
    }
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

      {errorMsg && (
        <div role="alert" className="mb-4 rounded-lg border border-rose-500/40 bg-rose-500/10 px-4 py-2.5 text-xs text-rose-300">{errorMsg}</div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="space-y-4 lg:col-span-2">
          <div ref={mapContainer} className="h-72 w-full overflow-hidden rounded-xl border border-slate-800 bg-slate-900" />
          {plan && (
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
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
                <p className="mt-1.5 text-slate-400">Depot → {leg.sequence.map((s) => s.code).join(' → ') || 'Idle'} → Depot</p>
              </div>
            ))}
          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 text-xs">
            <h2 className="mb-2 flex items-center gap-1.5 font-semibold text-white"><History className="h-3.5 w-3.5 text-sky-400" /> Recent Plans ({plans.length})</h2>
            <div className="space-y-1.5">
              {plans.map((p) => (
                <button key={p.id ?? p.name} type="button" onClick={() => setPlan(p)} className="flex w-full items-center justify-between rounded border border-slate-800 bg-slate-950/60 px-3 py-1.5 text-left hover:bg-slate-800/40">
                  <span>{p.name}</span>
                  <span className="font-mono text-slate-400">{p.total_distance_km} km · {p.utilization_pct}%</span>
                </button>
              ))}
            </div>
          </div>
        </div>

        <aside className="space-y-4">
          <form onSubmit={addStop} className="space-y-2.5 rounded-xl border border-slate-800 bg-slate-900/70 p-4 text-xs">
            <h2 className="font-semibold text-white">Add Dynamic Delivery Stop</h2>
            <input aria-label="Stop Code" value={stopCode} onChange={(e) => setStopCode(e.target.value)} placeholder="Stop Code" className="w-full rounded border border-slate-700 bg-slate-950 px-3 py-2 text-white" required />
            <input aria-label="Customer Name" value={customerName} onChange={(e) => setCustomerName(e.target.value)} placeholder="Customer Name" className="w-full rounded border border-slate-700 bg-slate-950 px-3 py-2 text-white" required />
            <input aria-label="Demand kg" type="number" min={10} max={2000} value={demandKg} onChange={(e) => setDemandKg(Number(e.target.value))} className="w-full rounded border border-slate-700 bg-slate-950 px-3 py-2 text-white" />
            <div className="grid grid-cols-2 gap-2">
              <input aria-label="Latitude" type="number" step="0.0001" value={lat} onChange={(e) => setLat(Number(e.target.value))} className="rounded border border-slate-700 bg-slate-950 px-2.5 py-2 text-white" />
              <input aria-label="Longitude" type="number" step="0.0001" value={lng} onChange={(e) => setLng(Number(e.target.value))} className="rounded border border-slate-700 bg-slate-950 px-2.5 py-2 text-white" />
            </div>
            <button type="submit" className="inline-flex w-full items-center justify-center gap-1.5 rounded-lg bg-emerald-600 py-2 font-semibold text-white hover:bg-emerald-500">
              <Plus className="h-3.5 w-3.5" /> Add Stop
            </button>
          </form>

          <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 text-xs">
            <h2 className="mb-2 font-semibold text-white">Delivery Stops ({stops.length})</h2>
            <div className="max-h-52 space-y-1.5 overflow-y-auto">
              {stops.map((s) => (
                <div key={s.id} className="flex items-center justify-between rounded border border-slate-800 bg-slate-950/60 px-2.5 py-1.5">
                  <div>
                    <span className="font-mono font-semibold text-white">{s.code}</span> · {s.customer_name} ({s.demand_kg}kg)
                  </div>
                  <button type="button" aria-label={`Delete ${s.code}`} onClick={() => removeStop(s.id)} className="text-rose-400 hover:text-rose-300">
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              ))}
            </div>
          </div>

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
