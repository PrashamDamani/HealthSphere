import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Activity, HeartPulse, Plus, Scale, Shield, Syringe, ClipboardList } from 'lucide-react';
import { api } from '../../services/api';
import { Card, CardContent, CardHeader, CardTitle, Button, Badge } from '../../components/ui';
import { toast } from 'react-hot-toast';

interface WellnessLog { id: number; log_type: string; value?: number | null; value_text?: string | null; unit?: string | null; notes?: string | null; logged_at: string; }
const unwrap = (value: any) => Array.isArray(value) ? value : value?.items || [];

export function WellnessDashboard() {
  const [logs, setLogs] = useState<WellnessLog[]>([]);
  const [vaccinations, setVaccinations] = useState<any[]>([]);
  const [screenings, setScreenings] = useState<any[]>([]);
  const [vitals, setVitals] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => { void load(); }, []);
  const load = async () => {
    const results = await Promise.allSettled([api.getWellnessLogs(), api.getVaccinations(), api.getScreenings(), api.getVitalSigns()]);
    if (results[0].status === 'fulfilled') setLogs(unwrap(results[0].value)); else toast.error('Could not load wellness logs');
    if (results[1].status === 'fulfilled') setVaccinations(unwrap(results[1].value)); else toast.error('Could not load vaccination records');
    if (results[2].status === 'fulfilled') setScreenings(unwrap(results[2].value)); else toast.error('Could not load screening records');
    if (results[3].status === 'fulfilled') setVitals(unwrap(results[3].value)); else toast.error('Could not load vital sign records');
    setLoading(false);
  };

  const cards = [
    { label: 'Wellness log entries', count: logs.length, icon: Activity, href: '/wellness/logs' },
    { label: 'Vital sign entries', count: vitals.length, icon: HeartPulse, href: '/wellness/vitals' },
    { label: 'Vaccination records', count: vaccinations.length, icon: Syringe, href: '/wellness/vaccinations' },
    { label: 'Screening records', count: screenings.length, icon: ClipboardList, href: '/wellness/screenings' },
  ];

  return <div className="space-y-6">
    <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between"><div><h1 className="text-2xl font-bold text-secondary-900">Wellness</h1><p className="text-secondary-600">Review manually entered wellness, vital sign, vaccination and screening records.</p></div><div className="flex flex-wrap gap-2"><Link to="/wellness/logs"><Button variant="outline" leftIcon={<Plus className="h-4 w-4" />}>Add log</Button></Link><Link to="/wellness/vitals"><Button leftIcon={<Plus className="h-4 w-4" />}>Record vital</Button></Link></div></div>
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">{cards.map((card) => <Link key={card.label} to={card.href}><Card className="h-full transition-shadow hover:shadow-md"><CardContent className="flex items-center justify-between p-5"><div><p className="text-sm text-secondary-600">{card.label}</p><p className="mt-1 text-3xl font-semibold text-secondary-900">{loading ? '—' : card.count}</p></div><div className="flex h-11 w-11 items-center justify-center rounded-xl bg-primary-50 text-primary-700"><card.icon className="h-5 w-5" /></div></CardContent></Card></Link>)}</div>
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-2"><Card><CardHeader><CardTitle className="flex items-center gap-2"><Activity className="h-5 w-5" />Recent wellness entries</CardTitle></CardHeader><CardContent>{loading ? <p className="text-sm text-secondary-500">Loading…</p> : logs.length === 0 ? <p className="py-6 text-center text-sm text-secondary-500">No wellness entries yet.</p> : <div className="divide-y divide-secondary-100">{logs.slice(0, 6).map((log) => <div key={log.id} className="py-3"><div className="flex items-center justify-between gap-2"><span className="font-medium capitalize text-secondary-900">{log.log_type.replace('_', ' ')}</span><Badge variant="secondary">{new Date(log.logged_at).toLocaleDateString()}</Badge></div><p className="text-sm text-secondary-600">{log.value ?? log.value_text ?? '—'} {log.unit || ''}</p></div>)}</div>}</CardContent></Card>
      <Card><CardContent className="flex h-full flex-col justify-center p-6"><div className="mb-3 flex h-11 w-11 items-center justify-center rounded-xl bg-green-100 text-green-700"><Shield className="h-5 w-5" /></div><h2 className="font-semibold text-secondary-900">Understand the limits</h2><p className="mt-1 text-sm text-secondary-600">HealthSphere stores information you enter. It does not automatically read wearable devices, calculate clinical goals, provide diagnoses, or determine whether a result is normal.</p><div className="mt-4 flex flex-wrap gap-3"><Link to="/wellness/vaccinations" className="text-sm font-medium text-primary-600 hover:underline">Vaccination records</Link><Link to="/wellness/screenings" className="text-sm font-medium text-primary-600 hover:underline">Screening records</Link><Link to="/wellness/vitals" className="text-sm font-medium text-primary-600 hover:underline">Vital signs</Link></div></CardContent></Card></div>
  </div>;
}
