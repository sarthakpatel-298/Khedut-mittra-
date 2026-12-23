import React, { useEffect, useState } from "react";
import { CircleMarker, MapContainer, Popup, TileLayer } from "react-leaflet";
import { Search, Store, Truck, Warehouse } from "lucide-react";
import { PageHeader } from "../components/PageHeader";
import { DataProvenanceBadge } from "../components/DataProvenanceBadge";
import { InputField, SelectField } from "../components/InputField";
import { EmptyState } from "../components/EmptyState";
import { useApp } from "../contexts/AppContext";
import { api } from "../lib/api";
import { formatINR } from "../lib/i18n";
import type { ResponseMeta } from "../types";

interface VehiclePreset {
  code: string;
  label: string;
  default_rate_km: number;
  typical_cap_qtl: number;
}

export const SmartSellingPage: React.FC = () => {
  const { t, lang, crops, districts, selectedDistrictId, priceUnit } = useApp();
  const [cropSlug, setCropSlug] = useState("groundnut");
  const [originId, setOriginId] = useState<number>(selectedDistrictId);
  const [qty, setQty] = useState("30");
  const [qtyUnit, setQtyUnit] = useState<"quintal" | "man_20kg">("quintal");
  const [vehicles, setVehicles] = useState<VehiclePreset[]>([]);
  const [vehicleType, setVehicleType] = useState("tractor_trolley");
  const [ratePerKm, setRatePerKm] = useState("28");
  const [storageMonths, setStorageMonths] = useState("0");
  const [search, setSearch] = useState("");
  const [result, setResult] = useState<any>(null);
  const [meta, setMeta] = useState<ResponseMeta | null>(null);
  const [storage, setStorage] = useState<any[]>([]);
  const [buyers, setBuyers] = useState<any[]>([]);
  const [destMandiId, setDestMandiId] = useState<string>("");
  const [tcResult, setTcResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    setOriginId(selectedDistrictId);
  }, [selectedDistrictId]);

  useEffect(() => {
    api.get<VehiclePreset[]>("/selling/vehicles").then((r) => setVehicles(r.data)).catch(() => {});
  }, []);

  const handleVehicleChange = (code: string) => {
    setVehicleType(code);
    const found = vehicles.find((v) => v.code === code);
    if (found) setRatePerKm(String(found.default_rate_km));
  };

  const runCompare = async () => {
    setLoading(true);
    try {
      const res = await api.post<any>("/selling/compare", {
        crop_slug: cropSlug,
        quantity_value: Number(qty),
        quantity_unit: qtyUnit,
        origin_district_id: originId || selectedDistrictId,
        vehicle_type: vehicleType,
        transport_rate_per_km_inr: Number(ratePerKm),
        round_trip: true,
        storage_months: Number(storageMonths),
        price_unit: priceUnit,
        search: search.trim() || undefined,
        lang,
      });
      setResult(res.data);
      setMeta(res.meta);
      if (res.data.options?.length && !destMandiId) {
        setDestMandiId(String(res.data.options[0].mandi_id));
      }
    } finally {
      setLoading(false);
    }
  };

  const runTransportCalc = async () => {
    if (!destMandiId) return;
    const params = new URLSearchParams({
      origin_district_id: String(originId || selectedDistrictId),
      destination_mandi_id: destMandiId,
      quantity_value: qty,
      quantity_unit: qtyUnit,
      vehicle_type: vehicleType,
      rate_per_km_inr: ratePerKm,
      crop_slug: cropSlug,
      round_trip: "true",
    });
    const res = await api.post<any>(`/selling/transport-cost?${params.toString()}`);
    setTcResult(res.data);
  };

  useEffect(() => {
    runCompare().catch(() => {});
    api.get<any[]>(`/selling/storage?lang=${lang}`).then((r) => setStorage(r.data));
    api.get<any[]>(`/selling/buyers?crop_slug=${cropSlug}&lang=${lang}`).then((r) => setBuyers(r.data));
  }, [cropSlug, lang, priceUnit]);

  useEffect(() => {
    if (destMandiId) runTransportCalc().catch(() => {});
  }, [destMandiId, originId, vehicleType, cropSlug]);

  const mapCenter: [number, number] = result?.origin
    ? [result.origin.lat, result.origin.lng]
    : [22.3039, 70.8022];

  return (
    <div className="space-y-6">
      <PageHeader
        title={t("nav_selling")}
        subtitle="Search nearby APMCs, compare true net profit on map, and estimate vehicle transport costs."
        source={meta?.data_source}
        asOf={meta?.as_of}
      />

      {/* Search & Ranking Controls */}
      <div className="card p-5 space-y-4">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-3 items-end">
          <SelectField
            label={t("crop")}
            value={cropSlug}
            onChange={(e) => setCropSlug(e.target.value)}
            options={crops.map((c) => ({ value: c.slug, label: c.name }))}
          />
          <SelectField
            label="Farm Location"
            value={originId}
            onChange={(e) => setOriginId(Number(e.target.value))}
            options={districts.map((d) => ({ value: d.id, label: d.name }))}
          />
          <div className="grid grid-cols-2 gap-1.5">
            <InputField label="Qty" type="number" min="1" value={qty} onChange={(e) => setQty(e.target.value)} />
            <SelectField
              label="Unit"
              value={qtyUnit}
              onChange={(e) => setQtyUnit(e.target.value as any)}
              options={[
                { value: "quintal", label: "Qtl" },
                { value: "man_20kg", label: "Man" },
              ]}
            />
          </div>
          <SelectField
            label="Vehicle Type"
            value={vehicleType}
            onChange={(e) => handleVehicleChange(e.target.value)}
            options={
              vehicles.length
                ? vehicles.map((v) => ({ value: v.code, label: `${v.label}` }))
                : [{ value: "tractor_trolley", label: "Tractor Trolley" }]
            }
          />
          <InputField label="Rate (₹/km)" type="number" min="0" value={ratePerKm} onChange={(e) => setRatePerKm(e.target.value)} />
          <button onClick={runCompare} disabled={loading} className="btn-primary">
            <Truck className="w-4 h-4" /> Rank
          </button>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 items-end pt-2 border-t border-slate-100">
          <div className="sm:col-span-2 relative">
            <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-3.5" />
            <input
              className="input-field pl-10"
              placeholder="Search nearby market by APMC, taluka, or district (e.g. Gondal, Rajkot, Morbi)..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <InputField
            label={t("storage_months")}
            type="number"
            min="0"
            max="12"
            step="0.5"
            value={storageMonths}
            onChange={(e) => setStorageMonths(e.target.value)}
          />
        </div>
      </div>

      {/* Best Net Return Banner */}
      {result?.recommended_mandi && (
        <div className="rounded-2xl bg-brand-800 text-white p-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <div className="text-xs uppercase font-bold text-emerald-200 tracking-wide">{t("best_option")}</div>
            <div className="text-2xl font-extrabold mt-0.5">{result.recommended_mandi.mandi_name}</div>
            <div className="text-sm text-emerald-100 mt-1">
              {result.recommended_mandi.distance_km_one_way} km · Modal {formatINR(result.recommended_mandi.modal_price_display)} / {priceUnit === "man_20kg" ? "man" : "qtl"} · Freshness: {result.recommended_mandi.price_date}
            </div>
          </div>
          <div className="sm:text-right">
            <div className="text-xs text-emerald-200">Estimated Net Realization</div>
            <div className="text-3xl font-extrabold">{formatINR(result.recommended_mandi.net_realization_inr)}</div>
            <div className="text-xs text-emerald-100">Deductions: {formatINR(result.recommended_mandi.total_deductions_inr)}</div>
          </div>
        </div>
      )}

      {/* Interactive Map + Ranking Table */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="card p-3 h-[380px]">
          <MapContainer center={mapCenter} zoom={8} className="h-full w-full">
            <TileLayer
              attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
              url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
            />
            {result?.origin && (
              <CircleMarker center={[result.origin.lat, result.origin.lng]} radius={9} pathOptions={{ color: "#1D4ED8", fillOpacity: 0.85 }}>
                <Popup>Origin: {result.origin.name}</Popup>
              </CircleMarker>
            )}
            {(result?.options || []).map((opt: any, i: number) => (
              <CircleMarker
                key={opt.mandi_id}
                center={[opt.latitude, opt.longitude]}
                radius={i === 0 ? 11 : 7}
                pathOptions={{ color: i === 0 ? "#1B5E20" : "#C97A2B", fillOpacity: 0.85 }}
              >
                <Popup>
                  <strong>{opt.mandi_name}</strong><br />
                  Net: {formatINR(opt.net_realization_inr)}<br />
                  Distance: {opt.distance_km_one_way} km<br />
                  Date: {opt.price_date} ({opt.data_source})
                </Popup>
              </CircleMarker>
            ))}
            {storage.map((s) => (
              <CircleMarker key={`st-${s.id}`} center={[s.latitude, s.longitude]} radius={6} pathOptions={{ color: "#5D4037", fillOpacity: 0.7 }}>
                <Popup>Storage: {s.name} (₹{s.cost_inr_per_qtl_month}/qtl/mo)</Popup>
              </CircleMarker>
            ))}
          </MapContainer>
        </div>

        <div className="card p-4 overflow-x-auto max-h-[380px] overflow-y-auto">
          {result?.options?.length === 0 ? (
            <EmptyState title="No markets match your search" description="Clear the search filter to view all Saurashtra APMCs." />
          ) : (
            <table className="w-full text-sm">
              <thead className="text-xs uppercase text-slate-500 border-b sticky top-0 bg-white">
                <tr>
                  <th className="py-2 text-left">Mandi</th>
                  <th className="py-2 text-right">Dist</th>
                  <th className="py-2 text-right">Gross</th>
                  <th className="py-2 text-right">Costs</th>
                  <th className="py-2 text-right">Net Profit</th>
                </tr>
              </thead>
              <tbody className="divide-y">
                {(result?.options || []).map((opt: any, i: number) => (
                  <tr key={opt.mandi_id} className={i === 0 ? "bg-brand-50/60" : ""}>
                    <td className="py-2.5 pr-2">
                      <div className="font-bold text-slate-900">{i === 0 ? "★ " : ""}{opt.mandi_name}</div>
                      <div className="text-xs text-slate-500">{opt.district_name} · {opt.price_date}</div>
                    </td>
                    <td className="py-2.5 text-right text-slate-600">{opt.distance_km_one_way} km</td>
                    <td className="py-2.5 text-right">{formatINR(opt.gross_revenue_inr)}</td>
                    <td className="py-2.5 text-right text-red-600">-{formatINR(opt.total_deductions_inr)}</td>
                    <td className="py-2.5 text-right font-extrabold text-brand-700">{formatINR(opt.net_realization_inr)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>

      {/* Dedicated Transport Cost Calculator */}
      <section className="card p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Truck className="w-5 h-5 text-brand-700" />
            <h2 className="text-lg font-bold text-slate-900">Detailed Transport Cost Calculator</h2>
          </div>
          <DataProvenanceBadge source="MODEL_ESTIMATE" compact />
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-4 gap-3 items-end">
          <SelectField
            label="Destination Market"
            value={destMandiId}
            onChange={(e) => setDestMandiId(e.target.value)}
            options={(result?.options || []).map((o: any) => ({ value: String(o.mandi_id), label: `${o.mandi_name} (${o.distance_km_one_way} km)` }))}
          />
          <SelectField
            label="Vehicle"
            value={vehicleType}
            onChange={(e) => handleVehicleChange(e.target.value)}
            options={vehicles.map((v) => ({ value: v.code, label: `${v.label} (~${v.typical_cap_qtl} qtl)` }))}
          />
          <InputField label="Custom Rate (₹/km)" type="number" min="0" value={ratePerKm} onChange={(e) => setRatePerKm(e.target.value)} />
          <button onClick={runTransportCalc} className="btn-primary">Calculate</button>
        </div>

        {tcResult && (
          <div className="space-y-2.5">
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
              <div className="rounded-xl bg-canvas p-3.5 border">
                <div className="text-xs text-slate-500">Est. Distance (Round-trip)</div>
                <div className="text-xl font-extrabold text-slate-900">{tcResult.billed_distance_km} km</div>
                <div className="text-[11px] text-slate-500">{tcResult.distance_one_way_km} km one-way</div>
              </div>
              <div className="rounded-xl bg-canvas p-3.5 border">
                <div className="text-xs text-slate-500">Transport + Handling</div>
                <div className="text-xl font-extrabold text-earth-700">{formatINR(tcResult.total_logistics_cost_inr)}</div>
                <div className="text-[11px] text-slate-500">Freight {formatINR(tcResult.transport_cost_inr)}</div>
              </div>
              <div className="rounded-xl bg-canvas p-3.5 border">
                <div className="text-xs text-slate-500">Cost per Unit</div>
                <div className="text-xl font-extrabold text-slate-900">{formatINR(tcResult.cost_per_qtl_inr)} / qtl</div>
                <div className="text-[11px] text-slate-500">{formatINR(tcResult.cost_per_man_20kg_inr)} / 20 kg man</div>
              </div>
              <div className="rounded-xl bg-brand-50 p-3.5 border border-brand-200">
                <div className="text-xs text-brand-700">Est. Net Selling Amount</div>
                <div className="text-xl font-extrabold text-brand-900">
                  {tcResult.est_net_selling_amount_inr !== null ? formatINR(tcResult.est_net_selling_amount_inr) : "—"}
                </div>
                <div className="text-[11px] text-slate-600">{tcResult.price_date || ""}</div>
              </div>
            </div>
            <p className="text-xs text-amber-900 bg-amber-50 border border-amber-200 rounded-xl p-2.5">{tcResult.note}</p>
          </div>
        )}
      </section>

      {/* Storage & Buyers */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        <div className="card p-5 space-y-3">
          <div className="flex items-center justify-between gap-2">
            <h2 className="text-lg font-bold text-slate-900 flex items-center gap-2">
              <Warehouse className="w-5 h-5 text-earth-700" /> Storage & Cold Storage
            </h2>
            <DataProvenanceBadge source="DEMO_SNAPSHOT" compact />
          </div>
          {storage.map((s) => (
            <div key={s.id} className="rounded-xl border border-slate-200 p-3 text-sm">
              <div className="font-bold text-slate-900">{s.name}</div>
              <div className="text-xs text-slate-600 mt-0.5">
                Type: {s.facility_type} · Capacity: {s.capacity_mt} MT · ₹{s.cost_inr_per_qtl_month}/qtl/month
              </div>
            </div>
          ))}
        </div>
        <div className="card p-5 space-y-3">
          <div className="flex items-center justify-between gap-2">
            <h2 className="text-lg font-bold text-slate-900 flex items-center gap-2">
              <Store className="w-5 h-5 text-brand-700" /> Buyers / FPOs
            </h2>
            <DataProvenanceBadge source="DEMO_SNAPSHOT" compact />
          </div>
          {buyers.map((b) => (
            <div key={b.id} className="rounded-xl border border-slate-200 p-3 text-sm">
              <div className="font-bold text-slate-900">{b.name}</div>
              <div className="text-xs text-slate-600 mt-0.5 capitalize">
                {b.buyer_type} · Buys: {b.crops_bought.join(", ")}
              </div>
              <div className="text-xs text-amber-800 mt-1">{b.notes}</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
