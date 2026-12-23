import React, { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Calculator, Edit3, Plus, Trash2 } from "lucide-react";
import { PageHeader } from "../components/PageHeader";
import { ChartCard } from "../components/ChartCard";
import { InputField, SelectField } from "../components/InputField";
import { useApp } from "../contexts/AppContext";
import { api } from "../lib/api";
import { formatINR } from "../lib/i18n";

const PIE_COLORS = ["#1B5E20", "#2E7D32", "#C97A2B", "#8D6E63", "#0284C7", "#6366F1", "#DC2626"];
const EXP_CATS = [
  { key: "seed", labelKey: "exp_seed" },
  { key: "fertilizer", labelKey: "exp_fertilizer" },
  { key: "pesticide", labelKey: "exp_pesticide" },
  { key: "labor", labelKey: "exp_labor" },
  { key: "irrigation", labelKey: "exp_irrigation" },
  { key: "machinery_rent", labelKey: "exp_machinery_rent" },
  { key: "transport", labelKey: "exp_transport" },
];

export const EconomicsPage: React.FC = () => {
  const { t, lang, user, crops, areaUnit } = useApp();
  const [scenarios, setScenarios] = useState([
    { label: "Groundnut", area_value: 10, area_unit: areaUnit, total_cost_inr: 65000, expected_yield_qtl_per_ha: 20, expected_price_value: 6300, price_unit: "quintal" },
    { label: "Cotton", area_value: 10, area_unit: areaUnit, total_cost_inr: 76000, expected_yield_qtl_per_ha: 18, expected_price_value: 7300, price_unit: "quintal" },
    { label: "Cumin (Jeera)", area_value: 10, area_unit: areaUnit, total_cost_inr: 52000, expected_yield_qtl_per_ha: 8.5, expected_price_value: 24500, price_unit: "quintal" },
  ]);
  const [compareRes, setCompareRes] = useState<any>(null);
  const [plans, setPlans] = useState<any[]>([]);
  const [selectedPlanId, setSelectedPlanId] = useState<string>("");
  const [newExp, setNewExp] = useState({ category: "fertilizer", amount_inr: "", description: "" });
  const [editingExpId, setEditingExpId] = useState<string | null>(null);
  const [editingExpAmt, setEditingExpAmt] = useState<string>("");
  const [newRev, setNewRev] = useState({ quantity_qtl: "", price_per_qtl_inr: "", deductions_inr: "0" });

  // New Season Record form with all 7 cost categories
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [newPlan, setNewPlan] = useState({
    crop_id: "",
    title: "",
    season: "kharif",
    area_value: "10",
    expected_yield_qtl_per_ha: "20",
    expected_price_inr_per_qtl: "6300",
    seed: "",
    fertilizer: "",
    pesticide: "",
    labor: "",
    irrigation: "",
    machinery_rent: "",
    transport: "",
  });

  const runCompare = async () => {
    const res = await api.post<any>("/economics/compare", { scenarios });
    setCompareRes(res.data);
  };

  useEffect(() => {
    runCompare().catch(() => {});
  }, []);

  const loadPlans = () => {
    if (!user) return;
    api
      .get<any[]>(`/economics/plans?lang=${lang}`)
      .then((res) => {
        setPlans(res.data);
        if (res.data.length && !res.data.some((p) => p.id === selectedPlanId)) {
          setSelectedPlanId(res.data[0].id);
        }
      })
      .catch(() => {});
  };

  useEffect(() => {
    loadPlans();
  }, [user, lang]);

  const updateScenario = (idx: number, field: string, value: any) => {
    setScenarios((prev) => prev.map((s, i) => (i === idx ? { ...s, [field]: value } : s)));
  };

  const handleCreatePlan = async (e: React.FormEvent) => {
    e.preventDefault();
    const cid = Number(newPlan.crop_id || crops[0]?.id);
    if (!cid || !newPlan.title) return;
    const initial_expenses: Record<string, number> = {};
    for (const c of EXP_CATS) {
      const val = Number((newPlan as any)[c.key]);
      if (val > 0) initial_expenses[c.key] = val;
    }
    const res = await api.post<any>(`/economics/plans?lang=${lang}`, {
      crop_id: cid,
      title: newPlan.title,
      season: newPlan.season,
      year: new Date().getFullYear(),
      area_value: Number(newPlan.area_value),
      area_unit: areaUnit,
      expected_yield_qtl_per_ha: Number(newPlan.expected_yield_qtl_per_ha),
      expected_price_inr_per_qtl: Number(newPlan.expected_price_inr_per_qtl),
      initial_expenses,
    });
    setShowCreateForm(false);
    setNewPlan({ ...newPlan, title: "", seed: "", fertilizer: "", pesticide: "", labor: "", irrigation: "", machinery_rent: "", transport: "" });
    setSelectedPlanId(res.data.id);
    loadPlans();
  };

  const handleDeletePlan = async (id: string) => {
    await api.del(`/economics/plans/${id}`);
    setSelectedPlanId("");
    loadPlans();
  };

  const handleAddExpense = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activePlan || !newExp.amount_inr) return;
    await api.post(`/economics/plans/${activePlan.id}/expenses?lang=${lang}`, {
      category: newExp.category,
      amount_inr: Number(newExp.amount_inr),
      description: newExp.description,
    });
    setNewExp({ ...newExp, amount_inr: "", description: "" });
    loadPlans();
  };

  const handleSaveExpenseEdit = async (expId: string) => {
    if (!activePlan || !editingExpAmt) return;
    await api.patch(`/economics/plans/${activePlan.id}/expenses/${expId}?lang=${lang}`, {
      amount_inr: Number(editingExpAmt),
    });
    setEditingExpId(null);
    loadPlans();
  };

  const handleDeleteExpense = async (expId: string) => {
    if (!activePlan) return;
    await api.del(`/economics/plans/${activePlan.id}/expenses/${expId}?lang=${lang}`);
    loadPlans();
  };

  const handleAddRevenue = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activePlan || !newRev.quantity_qtl || !newRev.price_per_qtl_inr) return;
    await api.post(`/economics/plans/${activePlan.id}/revenues?lang=${lang}`, {
      quantity_qtl: Number(newRev.quantity_qtl),
      price_per_qtl_inr: Number(newRev.price_per_qtl_inr),
      deductions_inr: Number(newRev.deductions_inr || 0),
    });
    setNewRev({ quantity_qtl: "", price_per_qtl_inr: "", deductions_inr: "0" });
    loadPlans();
  };

  const handleDeleteRevenue = async (revId: string) => {
    if (!activePlan) return;
    await api.del(`/economics/plans/${activePlan.id}/revenues/${revId}?lang=${lang}`);
    loadPlans();
  };

  const activePlan = plans.find((p) => p.id === selectedPlanId) || plans[0];
  const pieData = activePlan
    ? Object.entries(activePlan.expense_breakdown || {}).map(([name, value]) => ({
        name: name.replace("_", " "),
        value,
      }))
    : [];

  return (
    <div className="space-y-6">
      <PageHeader
        title={t("nav_economics")}
        subtitle="Track actual cultivation expenses vs estimated harvest revenue, cost/acre, break-even price, profit margin & ROI."
        source="USER_INPUT"
      />

      {/* Stateless Scenario Comparison */}
      <section className="card p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-lg font-bold text-slate-900">Compare Crop Profitability (Estimated)</h2>
            <p className="text-xs text-slate-500">All figures below are estimated user-entered scenarios, not actual farm ledgers.</p>
          </div>
          <button onClick={runCompare} className="btn-primary text-xs">
            <Calculator className="w-4 h-4" /> {t("compare_scenarios")}
          </button>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="text-xs uppercase text-slate-500 border-b">
              <tr>
                <th className="py-2 pr-2 text-left">Crop</th>
                <th className="py-2 px-2 text-left">Area</th>
                <th className="py-2 px-2 text-left">Total Cost (₹)</th>
                <th className="py-2 px-2 text-left">Yield (qtl/ha)</th>
                <th className="py-2 pl-2 text-left">Price (₹/qtl)</th>
              </tr>
            </thead>
            <tbody className="divide-y">
              {scenarios.map((s, idx) => (
                <tr key={idx}>
                  <td className="py-2 pr-2"><input className="input-field py-1.5 text-sm" value={s.label} onChange={(e) => updateScenario(idx, "label", e.target.value)} /></td>
                  <td className="py-2 px-2"><input type="number" className="input-field py-1.5 text-sm w-24" value={s.area_value} onChange={(e) => updateScenario(idx, "area_value", Number(e.target.value))} /></td>
                  <td className="py-2 px-2"><input type="number" className="input-field py-1.5 text-sm w-32" value={s.total_cost_inr} onChange={(e) => updateScenario(idx, "total_cost_inr", Number(e.target.value))} /></td>
                  <td className="py-2 px-2"><input type="number" step="0.5" className="input-field py-1.5 text-sm w-24" value={s.expected_yield_qtl_per_ha} onChange={(e) => updateScenario(idx, "expected_yield_qtl_per_ha", Number(e.target.value))} /></td>
                  <td className="py-2 pl-2"><input type="number" className="input-field py-1.5 text-sm w-28" value={s.expected_price_value} onChange={(e) => updateScenario(idx, "expected_price_value", Number(e.target.value))} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {compareRes && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 pt-2">
            <div className="h-[270px]">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={compareRes.scenarios}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis dataKey="label" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip formatter={(v: any) => formatINR(Number(v))} />
                  <Legend />
                  <Bar dataKey="total_cost_inr" name="Cost" fill="#8D6E63" radius={[6, 6, 0, 0]} />
                  <Bar dataKey="gross_revenue_inr" name="Revenue" fill="#C97A2B" radius={[6, 6, 0, 0]} />
                  <Bar dataKey="net_profit_inr" name="Net Profit" fill="#1B5E20" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
            <div className="space-y-2.5">
              {compareRes.scenarios.map((r: any, i: number) => (
                <div key={r.label} className={`rounded-xl border p-3.5 ${i === 0 ? "border-brand-600 bg-brand-50/40" : "border-slate-200"}`}>
                  <div className="flex items-center justify-between">
                    <span className="font-bold text-slate-900">{i === 0 ? `★ ${r.label}` : r.label}</span>
                    <span className={`font-extrabold text-lg ${r.net_profit_inr >= 0 ? "text-brand-700" : "text-red-600"}`}>
                      {formatINR(r.net_profit_inr)}
                    </span>
                  </div>
                  <div className="text-xs text-slate-600 mt-1 flex flex-wrap gap-x-4 gap-y-0.5">
                    <span>Cost/acre: <strong>{formatINR(r.cost_per_acre_inr)}</strong></span>
                    <span>Margin: <strong>{r.profit_margin_pct}%</strong></span>
                    <span>ROI: <strong>{r.roi_pct}%</strong></span>
                    <span>Break-even: <strong>{formatINR(r.breakeven_price_qtl_inr)}/qtl</strong></span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </section>

      {/* Personal Farming Season Records (Actual vs Estimated) */}
      <section className="card p-5 space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-lg font-bold text-slate-900">Your Farming Season Records (Actual & Estimated)</h2>
          {user && (
            <button onClick={() => setShowCreateForm((v) => !v)} className="btn-primary text-xs">
              <Plus className="w-4 h-4" /> {showCreateForm ? "Cancel" : "New Season Record"}
            </button>
          )}
        </div>

        {!user ? (
          <div className="rounded-xl bg-canvas border border-slate-200 p-4 text-sm text-slate-700">
            Sign in to create, edit, and delete private farming season records. {t("demo_login_hint")}
          </div>
        ) : (
          <>
            {showCreateForm && (
              <form onSubmit={handleCreatePlan} className="rounded-2xl bg-canvas border border-slate-200 p-4 space-y-4">
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                  <InputField label="Season Record Title" placeholder="e.g. Kharif Groundnut 2026" value={newPlan.title} onChange={(e) => setNewPlan({ ...newPlan, title: e.target.value })} required />
                  <SelectField label={t("crop")} value={newPlan.crop_id || crops[0]?.id || ""} onChange={(e) => setNewPlan({ ...newPlan, crop_id: e.target.value })} options={crops.map((c) => ({ value: c.id, label: c.name }))} />
                  <SelectField label={t("season")} value={newPlan.season} onChange={(e) => setNewPlan({ ...newPlan, season: e.target.value })} options={[{ value: "kharif", label: t("kharif") }, { value: "rabi", label: t("rabi") }, { value: "zaid", label: t("zaid") }]} />
                  <InputField label={`Area (${areaUnit.replace("_", " ")})`} type="number" step="0.1" value={newPlan.area_value} onChange={(e) => setNewPlan({ ...newPlan, area_value: e.target.value })} required />
                  <InputField label="Est. Yield (qtl/ha)" type="number" step="0.5" value={newPlan.expected_yield_qtl_per_ha} onChange={(e) => setNewPlan({ ...newPlan, expected_yield_qtl_per_ha: e.target.value })} required />
                  <InputField label="Est. Selling Price (₹/qtl)" type="number" value={newPlan.expected_price_inr_per_qtl} onChange={(e) => setNewPlan({ ...newPlan, expected_price_inr_per_qtl: e.target.value })} required />
                </div>
                <div className="text-xs font-bold uppercase text-slate-500">Initial Expense Breakdown (₹ — Optional)</div>
                <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-2.5">
                  {EXP_CATS.map((c) => (
                    <InputField
                      key={c.key}
                      label={t(c.labelKey)}
                      type="number"
                      min="0"
                      placeholder="0"
                      value={(newPlan as any)[c.key]}
                      onChange={(e) => setNewPlan({ ...newPlan, [c.key]: e.target.value })}
                    />
                  ))}
                </div>
                <button type="submit" className="btn-primary">Save Season Record</button>
              </form>
            )}

            {/* Plan Selector */}
            <div className="flex flex-wrap gap-2">
              {plans.map((p) => (
                <div key={p.id} className="inline-flex items-center rounded-xl border overflow-hidden">
                  <button
                    onClick={() => setSelectedPlanId(p.id)}
                    className={`px-3.5 py-2 text-xs font-semibold ${
                      activePlan?.id === p.id ? "bg-brand-700 text-white" : "bg-white text-slate-700 hover:bg-slate-50"
                    }`}
                  >
                    {p.title}
                  </button>
                  <button
                    onClick={() => handleDeletePlan(p.id)}
                    className="px-2 py-2 bg-slate-50 text-slate-400 hover:text-red-600 border-l"
                    title="Delete season record"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              ))}
            </div>

            {activePlan && (
              <div className="space-y-5">
                {/* 7 Financial KPIs with explicit Actual vs Estimated labels */}
                <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-7 gap-2.5 text-center">
                  <div className="rounded-xl bg-canvas p-3 border border-slate-200">
                    <div className="text-[10px] font-bold uppercase text-slate-500">{t("actual_cost")}</div>
                    <div className="text-base font-extrabold text-earth-700 mt-0.5">{formatINR(activePlan.total_expense_inr)}</div>
                  </div>
                  <div className="rounded-xl bg-canvas p-3 border border-slate-200">
                    <div className="text-[10px] font-bold uppercase text-slate-500">
                      {activePlan.is_using_actual_revenue ? t("actual_revenue") : t("estimated_revenue")}
                    </div>
                    <div className="text-base font-extrabold text-slate-900 mt-0.5">{formatINR(activePlan.effective_revenue_inr)}</div>
                  </div>
                  <div className={`rounded-xl p-3 border ${activePlan.net_profit_inr >= 0 ? "bg-brand-50 border-brand-200" : "bg-red-50 border-red-200"}`}>
                    <div className="text-[10px] font-bold uppercase text-slate-600">{activePlan.net_profit_inr >= 0 ? t("profit") : t("loss")}</div>
                    <div className={`text-base font-extrabold mt-0.5 ${activePlan.net_profit_inr >= 0 ? "text-brand-800" : "text-red-700"}`}>
                      {formatINR(activePlan.net_profit_inr)}
                    </div>
                  </div>
                  <div className="rounded-xl bg-canvas p-3 border border-slate-200">
                    <div className="text-[10px] font-bold uppercase text-slate-500">{t("cost_per_acre")}</div>
                    <div className="text-base font-bold text-slate-900 mt-0.5">{formatINR(activePlan.cost_per_acre_inr)}</div>
                  </div>
                  <div className="rounded-xl bg-canvas p-3 border border-slate-200">
                    <div className="text-[10px] font-bold uppercase text-slate-500">{t("breakeven")}</div>
                    <div className="text-sm font-bold text-slate-900 mt-0.5">{formatINR(activePlan.breakeven_price_qtl_inr)}/qtl</div>
                  </div>
                  <div className="rounded-xl bg-canvas p-3 border border-slate-200">
                    <div className="text-[10px] font-bold uppercase text-slate-500">{t("profit_margin")}</div>
                    <div className="text-base font-bold text-slate-900 mt-0.5">{activePlan.profit_margin_pct}%</div>
                  </div>
                  <div className="rounded-xl bg-canvas p-3 border border-slate-200">
                    <div className="text-[10px] font-bold uppercase text-slate-500">{t("est_roi")}</div>
                    <div className="text-base font-bold text-brand-700 mt-0.5">{activePlan.roi_pct}%</div>
                  </div>
                </div>

                <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
                  <div className="lg:col-span-2 space-y-4">
                    {/* Add Expense */}
                    <form onSubmit={handleAddExpense} className="grid grid-cols-1 sm:grid-cols-4 gap-2">
                      <select className="input-field py-2 text-sm" value={newExp.category} onChange={(e) => setNewExp({ ...newExp, category: e.target.value })}>
                        {EXP_CATS.map((c) => <option key={c.key} value={c.key}>{t(c.labelKey)}</option>)}
                        <option value="storage">{t("exp_storage")}</option>
                        <option value="insurance">{t("exp_insurance")}</option>
                        <option value="other">{t("exp_other")}</option>
                      </select>
                      <input type="number" min="1" className="input-field py-2 text-sm" placeholder="Amount ₹" value={newExp.amount_inr} onChange={(e) => setNewExp({ ...newExp, amount_inr: e.target.value })} required />
                      <input className="input-field py-2 text-sm" placeholder="Note" value={newExp.description} onChange={(e) => setNewExp({ ...newExp, description: e.target.value })} />
                      <button type="submit" className="btn-primary py-2 text-xs">{t("add_expense")}</button>
                    </form>

                    {/* Expense Rows with Inline Edit & Delete */}
                    <div className="divide-y border rounded-xl overflow-hidden">
                      {activePlan.expenses.map((ex: any) => (
                        <div key={ex.id} className="flex flex-wrap items-center justify-between gap-2 px-3.5 py-2.5 text-sm">
                          <div>
                            <span className="font-semibold capitalize text-slate-900">{ex.category.replace("_", " ")}</span>
                            <span className="text-xs text-amber-800 bg-amber-50 px-1.5 py-0.5 rounded ml-2">Actual</span>
                            {ex.description && <span className="text-slate-500 ml-2 text-xs">· {ex.description}</span>}
                          </div>
                          <div className="flex items-center gap-2">
                            {editingExpId === ex.id ? (
                              <>
                                <input type="number" className="input-field py-1 px-2 text-xs w-24 min-h-[32px]" value={editingExpAmt} onChange={(e) => setEditingExpAmt(e.target.value)} />
                                <button onClick={() => handleSaveExpenseEdit(ex.id)} className="text-xs font-bold text-brand-700">Save</button>
                              </>
                            ) : (
                              <>
                                <span className="font-bold text-slate-800">{formatINR(ex.amount_inr)}</span>
                                <button onClick={() => { setEditingExpId(ex.id); setEditingExpAmt(String(ex.amount_inr)); }} className="text-slate-400 hover:text-brand-700"><Edit3 className="w-4 h-4" /></button>
                              </>
                            )}
                            <button onClick={() => handleDeleteExpense(ex.id)} className="text-slate-400 hover:text-red-600"><Trash2 className="w-4 h-4" /></button>
                          </div>
                        </div>
                      ))}
                    </div>

                    {/* Actual Harvest Sales Log */}
                    <div className="pt-2 space-y-2">
                      <div className="text-xs font-bold uppercase text-slate-600">Actual Harvest Sales (Optional — Overrides Estimated Revenue)</div>
                      <form onSubmit={handleAddRevenue} className="grid grid-cols-1 sm:grid-cols-4 gap-2">
                        <input type="number" step="0.1" className="input-field py-2 text-sm" placeholder="Qty (qtl)" value={newRev.quantity_qtl} onChange={(e) => setNewRev({ ...newRev, quantity_qtl: e.target.value })} required />
                        <input type="number" className="input-field py-2 text-sm" placeholder="Price ₹/qtl" value={newRev.price_per_qtl_inr} onChange={(e) => setNewRev({ ...newRev, price_per_qtl_inr: e.target.value })} required />
                        <input type="number" className="input-field py-2 text-sm" placeholder="Deductions ₹" value={newRev.deductions_inr} onChange={(e) => setNewRev({ ...newRev, deductions_inr: e.target.value })} />
                        <button type="submit" className="btn-secondary py-2 text-xs">Log Actual Sale</button>
                      </form>
                      {(activePlan.revenues || []).map((r: any) => (
                        <div key={r.id} className="flex items-center justify-between px-3.5 py-2 text-xs rounded-xl bg-emerald-50 border border-emerald-200">
                          <span>Actual Sale ({r.sale_date}): {r.quantity_qtl} qtl × {formatINR(r.price_per_qtl_inr)} − {formatINR(r.deductions_inr)}</span>
                          <div className="flex items-center gap-2">
                            <strong>{formatINR(r.net_amount_inr)}</strong>
                            <button onClick={() => handleDeleteRevenue(r.id)} className="text-red-500"><Trash2 className="w-3.5 h-3.5" /></button>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>

                  <ChartCard title={t("cost_breakdown")} subtitle={t("actual_cost")} source="USER_INPUT" heightClass="h-[240px]">
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie data={pieData} dataKey="value" nameKey="name" innerRadius={48} outerRadius={80} paddingAngle={2}>
                          {pieData.map((_, i) => <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />)}
                        </Pie>
                        <Tooltip formatter={(v: any) => formatINR(Number(v))} />
                        <Legend />
                      </PieChart>
                    </ResponsiveContainer>
                  </ChartCard>
                </div>
              </div>
            )}
          </>
        )}
      </section>
    </div>
  );
};
