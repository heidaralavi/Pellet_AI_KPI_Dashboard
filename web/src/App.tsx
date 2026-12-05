import { useEffect, useMemo, useState } from 'react'
import './App.css'

type Equipment = { serial_number: string; tag_number: string; name: string; area_name: string }
type AreaSummary = { work_order_count: number; work_order_types: { work_order_type: string; count: number; statuses: { status: string; count: number }[] }[]; status_counts: { status: string; count: number }[] }
type Overview = { area_summary: AreaSummary; mttr: Mttr | null }
type Mttr = { mttr_hours: number | null; work_order_count: number; total_downtime_hours: number; incomplete_downtime_work_order_count: number; by_work_order_type: { work_order_type: 'اصلاحی' | 'اضطراری'; work_order_count: number; total_downtime_hours: number; mttr_hours: number | null; incomplete_downtime_work_order_count: number }[]; monthly_trend: { jalali_month: string; month_name: string; mttr_hours: number | null; work_order_count: number }[] }
type Analysis = { mttr: Mttr; components: { work_order_count: number; components: { component_id: string; name: string; tag_number: string; work_order_count: number }[]; unmatched_component_reference_count: number } }

const currentYear = 1405
const months = Array.from({ length: 12 }, (_, index) => `${index + 1}`.padStart(2, '0'))
const api = async <T,>(url: string): Promise<T> => {
  const response = await fetch(url)
  if (!response.ok) {
    const payload = await response.json().catch(() => null) as { detail?: string } | null
    throw new Error(payload?.detail || `خطا در ارتباط با سرویس (${response.status})`)
  }
  return response.json() as Promise<T>
}

function App() {
  const [areas, setAreas] = useState<string[]>([])
  const [areaAssetCounts, setAreaAssetCounts] = useState<Record<string, number>>({})
  const [equipment, setEquipment] = useState<Equipment[]>([])
  const [selectedArea, setSelectedArea] = useState('')
  const [selectedEquipment, setSelectedEquipment] = useState('')
  const [year, setYear] = useState(currentYear)
  const [availableYears, setAvailableYears] = useState<number[]>([])
  const [startMonth, setStartMonth] = useState('01')
  const [endMonth, setEndMonth] = useState('12')
  const [summary, setSummary] = useState<AreaSummary | null>(null)
  const [areaMttr, setAreaMttr] = useState<Mttr | null>(null)
  const [analysis, setAnalysis] = useState<Analysis | null>(null)
  const [error, setError] = useState('')
  const [areaError, setAreaError] = useState('')
  const [equipmentError, setEquipmentError] = useState('')
  const [filtersLoaded, setFiltersLoaded] = useState(false)

  useEffect(() => {
    Promise.all([
      api<{ areas: string[] }>('/api/areas'),
      api<{ equipment: Equipment[] }>('/api/equipment'),
      api<{ years: number[] }>('/api/years'),
    ])
      .then(([areaResult, equipmentResult, yearResult]) => {
        const uniqueAreas = [...new Set(areaResult.areas)]
        setAreas(uniqueAreas)
        setEquipment(equipmentResult.equipment)
        setAreaAssetCounts(Object.fromEntries(uniqueAreas.map((area) => [area, equipmentResult.equipment.filter((item) => item.area_name === area).length])))
        setAvailableYears(yearResult.years)
        setYear(yearResult.years.includes(currentYear) ? currentYear : yearResult.years.at(-1) ?? currentYear)
        setError('')
        const preferredEquipment = equipmentResult.equipment.find((item) => item.serial_number === '0710FN02')
        const defaultArea = preferredEquipment?.area_name && uniqueAreas.includes(preferredEquipment.area_name)
          ? preferredEquipment.area_name
          : uniqueAreas.find((area) => equipmentResult.equipment.some((item) => item.area_name === area)) ?? ''
        const defaultEquipment = preferredEquipment?.area_name === defaultArea
          ? preferredEquipment
          : equipmentResult.equipment.find((item) => item.area_name === defaultArea)
        setSelectedArea(defaultArea)
        setSelectedEquipment(defaultEquipment?.serial_number ?? '')
        setFiltersLoaded(true)
      })
      .catch((reason: Error) => { setError(reason.message); setFiltersLoaded(true) })
  }, [])

  useEffect(() => {
    if (!filtersLoaded) return
    let cancelled = false
    const params = new URLSearchParams({ jalali_year: String(year), start_month: String(startMonth).padStart(2, '0'), end_month: String(endMonth).padStart(2, '0') })
    const areaRequest = selectedArea
      ? api<Overview>(`/api/overview?${new URLSearchParams({ ...Object.fromEntries(params), area_name: selectedArea })}`)
          .then((result) => {
            if (!cancelled) {
              setSummary(result.area_summary)
              setAreaMttr(result.mttr)
              setAreaError('')
            }
          })
          .catch((reason: Error) => {
            if (!cancelled) {
              setSummary(null)
              setAreaMttr(null)
              setAreaError(reason.message)
            }
          })
      : Promise.resolve().then(() => {
          if (!cancelled) {
            setSummary(null)
            setAreaMttr(null)
          }
        })
    const equipmentRequest = selectedEquipment
      ? api<Analysis>(`/api/equipment/${encodeURIComponent(selectedEquipment)}/analysis?${params}`)
          .then((result) => {
            if (!cancelled) {
              setAnalysis(result)
              setEquipmentError('')
            }
          })
          .catch((reason: Error) => {
            if (!cancelled) {
              setAnalysis(null)
              setEquipmentError(reason.message)
            }
          })
      : Promise.resolve().then(() => {
          if (!cancelled) setAnalysis(null)
        })
    Promise.all([areaRequest, equipmentRequest])
    return () => { cancelled = true }
  }, [filtersLoaded, selectedArea, selectedEquipment, year, startMonth, endMonth])

  const maxMonthly = useMemo(() => Math.max(1, ...(analysis?.mttr.monthly_trend.map((item) => item.mttr_hours ?? 0) ?? [])), [analysis])
  const selectedAsset = equipment.find((item) => item.serial_number === selectedEquipment)
  const equipmentInArea = selectedArea ? equipment.filter((item) => item.area_name === selectedArea) : equipment
  const selectedMttr = analysis?.mttr ?? areaMttr

  return (
    <main className="app-shell" dir="rtl">
      <aside className="sidebar">
        <div className="brand"><span className="brand-mark">P</span><div><strong>PelletPulse</strong><small>مرکز هوشمند پایش نت</small></div></div>
        <div className="nav-label">فضای کاری</div>
        <a className="nav-item active" href="#overview"><span>◫</span> نمای کلی</a>
        <a className="nav-item" href="#equipment-panel"><span>⌘</span> تحلیل تجهیزات</a>
        <div className="sidebar-bottom"><span className="pulse-dot" /> سرویس محلی فعال</div>
      </aside>

      <section className="main-column">
        <header className="topbar"><div><span className="breadcrumb">داشبورد</span><span className="slash">/</span><strong>نمای کلی</strong></div><div className="local-badge"><span className="pulse-dot" /> اتصال امن محلی</div></header>
        <div className="content" id="overview">
          <div className="page-heading"><div><div className="eyebrow">پایش و تحلیل عملکرد</div><h1>سلام، به داشبورد نت خوش آمدید</h1><p>وضعیت دستورکارها و شاخص‌های تجهیزات را در یک نگاه دنبال کنید.</p></div><div className="date-chip">◷　 بازهٔ شمسی {year}/{startMonth} تا {year}/{endMonth}</div></div>

          <section className="filter-card" aria-label="فیلترهای گزارش">
            <div className="filter-title"><span>☷</span><div><strong>فیلتر گزارش</strong><small>داده‌ها بر اساس انتخاب شما به‌روز می‌شوند</small></div></div>
            <label>سال شمسی<select value={year} onChange={(event) => setYear(Number(event.target.value))}>{availableYears.map((item) => <option key={item}>{item}</option>)}</select></label>
            <label>از ماه<select value={startMonth} onChange={(event) => setStartMonth(event.target.value)}>{months.map((item) => <option key={item} value={item}>{item}</option>)}</select></label>
            <label>تا ماه<select value={endMonth} onChange={(event) => setEndMonth(event.target.value)}>{months.filter((item) => item >= startMonth).map((item) => <option key={item} value={item}>{item}</option>)}</select></label>
            <label>ناحیه<select value={selectedArea} onChange={(event) => { const nextArea = event.target.value; setSelectedArea(nextArea); const nextEquipment = equipment.find((item) => item.area_name === nextArea); const defaultEquipment = nextArea === 'Drying & Preheating' ? equipment.find((item) => item.serial_number === '0710FN02') : undefined; setSelectedEquipment(nextEquipment?.serial_number ?? defaultEquipment?.serial_number ?? '') }}><option value="">همهٔ نواحی</option>{areas.map((item) => { const linkedCount = areaAssetCounts[item] ?? 0; return <option key={item} value={item} disabled={linkedCount === 0}>{item}{linkedCount === 0 ? ' — بدون تجهیز متصل' : ` (${linkedCount.toLocaleString('fa-IR')} تجهیز)`}</option> })}</select></label>
            <label>تجهیز<select value={selectedEquipment} onChange={(event) => setSelectedEquipment(event.target.value)}><option value="">{equipmentInArea.length ? 'انتخاب تجهیز' : 'برای ناحیه تجهیزی متصل نیست'}</option>{equipmentInArea.map((item) => <option key={item.serial_number} value={item.serial_number}>{item.serial_number} — {item.name} ({item.area_name})</option>)}</select></label>
          </section>

          {error && <div role="alert" className="error-banner"><span>!</span><div><strong>دریافت فهرست فیلترها ممکن نشد</strong><p>{error}</p></div></div>}
          {(areaError || equipmentError) && <div role="alert" className="error-banner"><span>!</span><div><strong>بخشی از گزارش دریافت نشد</strong><p>{[areaError, equipmentError].filter(Boolean).join(' — ')}</p></div></div>}

          <div className="section-title"><div><h2>خلاصهٔ عملکرد</h2><p>شاخص‌های کلیدی در بازهٔ انتخاب‌شده</p></div><span className="live-tag">●　به‌روزرسانی زنده</span></div>
          {selectedMttr && <section className="panel type-breakdown" aria-label="توقف بر اساس نوع دستورکار"><div className="panel-heading"><div><h2>توقف دستورکارهای مشمول MTTR به تفکیک نوع</h2><p>فقط دستورکارهای تکمیل‌شده با مقادیر کامل توقف · بر اساس استارت واقعی</p></div><span className="unit-pill">ساعت توقف</span></div><div className="type-breakdown-grid">{selectedMttr.by_work_order_type.map((item) => <article className="type-breakdown-card" key={item.work_order_type}><div className="type-breakdown-heading"><strong>{item.work_order_type}</strong><span>{item.work_order_count.toLocaleString('fa-IR')} دستورکار</span></div><div className="type-breakdown-values"><div><strong>{item.total_downtime_hours.toLocaleString('fa-IR', { maximumFractionDigits: 2 })}</strong><small>مجموع توقف (ساعت)</small></div><div><strong>{item.mttr_hours == null ? '—' : item.mttr_hours.toLocaleString('fa-IR', { maximumFractionDigits: 2 })}</strong><small>میانگین توقف (ساعت)</small></div></div>{item.incomplete_downtime_work_order_count > 0 && <small className="type-incomplete">توقف ناقص: {item.incomplete_downtime_work_order_count.toLocaleString('fa-IR')} مورد (جدا از محاسبه)</small>}</article>)}</div></section>}
          <div className="stat-grid">
            <article className="stat-card"><div className="stat-top"><span>دستورکارهای ناحیه</span><span className="stat-icon blue">▤</span></div><strong>{summary ? summary.work_order_count.toLocaleString('fa-IR') : '—'}</strong><small>{selectedArea || 'برای مشاهده، ناحیه را انتخاب کنید'}</small></article>
            <article className="stat-card"><div className="stat-top"><span>MTTR متوسط</span><span className="stat-icon teal">◷</span></div><strong>{analysis?.mttr.mttr_hours != null ? analysis.mttr.mttr_hours.toLocaleString('fa-IR', { maximumFractionDigits: 2 }) : areaMttr?.mttr_hours != null ? areaMttr.mttr_hours.toLocaleString('fa-IR', { maximumFractionDigits: 2 }) : '—'}<em> ساعت</em></strong><small>{selectedEquipment ? 'تجهیز انتخاب‌شده' : selectedArea ? `ناحیهٔ ${selectedArea}` : 'برای محاسبه، ناحیه یا تجهیز انتخاب کنید'}</small></article>
            <article className="stat-card"><div className="stat-top"><span>دستورکارهای مشمول MTTR</span><span className="stat-icon amber">▣</span></div><strong>{analysis ? analysis.mttr.work_order_count.toLocaleString('fa-IR') : selectedEquipment ? '۰' : areaMttr ? areaMttr.work_order_count.toLocaleString('fa-IR') : '—'}</strong><small>{selectedAsset ? `${selectedAsset.name} · استارت واقعی، نوع و وضعیت تکمیل‌شده` : selectedEquipment ? 'در این بازه دستورکار واجد شرایطی نیست' : selectedArea ? 'بر اساس محاسبهٔ ناحیه' : 'یک تجهیز یا ناحیه انتخاب کنید'}</small></article>
            <article className="stat-card"><div className="stat-top"><span>داده‌های توقف ناقص</span><span className="stat-icon rose">⚠</span></div><strong>{analysis ? analysis.mttr.incomplete_downtime_work_order_count.toLocaleString('fa-IR') : selectedEquipment ? '۰' : areaMttr ? areaMttr.incomplete_downtime_work_order_count.toLocaleString('fa-IR') : '—'}</strong><small>برای کنترل کیفیت داده</small></article>
          </div>

          <div className="analysis-grid" id="equipment-panel">
            <section className="panel trend-panel"><div className="panel-heading"><div><h2>روند ماهانهٔ MTTR</h2><p>تعداد فقط دستورکارهای مشمول MTTR · بر اساس ActualStartDate</p></div><span className="unit-pill">ساعت</span></div>
              {analysis ? <div className="chart-area"><div className="chart-y"><span> {maxMonthly.toLocaleString('fa-IR', { maximumFractionDigits: 1 })}</span><span>{(maxMonthly / 2).toLocaleString('fa-IR', { maximumFractionDigits: 1 })}</span><span>۰</span></div><div className="bars">{analysis.mttr.monthly_trend.map((item) => <div className="bar-column" key={item.jalali_month}><div className="bar-track"><div className="bar" style={{ height: `${Math.max(item.mttr_hours == null ? 0 : 8, (item.mttr_hours ?? 0) / maxMonthly * 100)}%` }} title={item.mttr_hours == null ? 'بدون داده' : `${item.mttr_hours.toFixed(2)} ساعت`} /></div><span>{item.jalali_month.slice(-2)}</span></div>)}</div></div> : <div className="empty-state"><span>⌁</span><strong>برای نمایش روند، یک تجهیز انتخاب کنید</strong><small>MTTR فقط برای تجهیز انتخاب‌شده محاسبه می‌شود.</small></div>}
              <div className="chart-legend"><span><i /> MTTR ماهانه</span><small>ماه‌های شمسی</small></div>
            </section>
            <section className="panel component-panel"><div className="panel-heading"><div><h2>دستورکار به تفکیک جزء تجهیز</h2><p>کل دستورکارهای خانوادهٔ تجهیز · تاریخ گزارش · همهٔ وضعیت‌ها</p></div><span className="view-all">{analysis?.components.work_order_count.toLocaleString('fa-IR') ?? '—'} دستورکار</span></div>
              {analysis?.components.components.length ? <div className="component-list">{analysis.components.components.slice(0, 6).map((component, index) => <div className="component-row" key={component.component_id}><span className={`component-avatar avatar-${index % 4}`}>{component.name.slice(0, 1) || 'ج'}</span><div className="component-info"><strong>{component.name || component.tag_number}</strong><small>{component.tag_number || component.component_id}</small></div><div className="component-count"><strong>{component.work_order_count.toLocaleString('fa-IR')}</strong><small>دستورکار</small></div></div>)}</div> : <div className="empty-state compact"><span>⌘</span><strong>ارجاع جزءِ قابل تطبیقی برای نمایش نیست</strong><small>تعداد کل: {analysis?.components.work_order_count.toLocaleString('fa-IR') ?? '—'} · ارجاع نامنطبق: {analysis?.components.unmatched_component_reference_count.toLocaleString('fa-IR') ?? '—'}</small></div>}
              {analysis && analysis.components.unmatched_component_reference_count > 0 && <div className="notice">⚠　{analysis.components.unmatched_component_reference_count.toLocaleString('fa-IR')} از {analysis.components.work_order_count.toLocaleString('fa-IR')} دستورکار به جزء خانوادهٔ تجهیز قابل تطبیق نبود؛ بنابراین جمع تفکیک جزء ممکن است از کل کمتر باشد.</div>}
            </section>
          </div>

          <footer className="footer-note"><span>ⓘ</span> MTTR برابر مجموع زمان توقف دستورکارهای اصلاحی و اضطراریِ تکمیل‌شده تقسیم بر تعداد همان دستورکارهاست.</footer>
        </div>
      </section>
    </main>
  )
}

export default App
