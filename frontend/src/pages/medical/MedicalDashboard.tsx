import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { AlertTriangle, FileText, Plus, ShieldCheck, Stethoscope, Syringe } from 'lucide-react';
import { api } from '../../services/api';
import { Card, CardContent, CardHeader, CardTitle, Badge, Button } from '../../components/ui';
import { toast } from 'react-hot-toast';

interface Condition { id: number; name: string; status: string; diagnosed_date?: string | null; }
interface Allergy { id: number; allergen: string; severity: string; is_active: boolean; }
interface Vaccination { id: number; vaccine_name: string; family_member_id: number; }

const unwrap = (value: any) => Array.isArray(value) ? value : value?.items || [];

export function MedicalDashboard() {
  const [conditions, setConditions] = useState<Condition[]>([]);
  const [allergies, setAllergies] = useState<Allergy[]>([]);
  const [vaccinations, setVaccinations] = useState<Vaccination[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => { void load(); }, []);

  const load = async () => {
    const results = await Promise.allSettled([api.getConditions({ per_page: 100 }), api.getAllergies(), api.getVaccinations()]);
    if (results[0].status === 'fulfilled') setConditions(unwrap(results[0].value));
    else toast.error('Could not load condition records');
    if (results[1].status === 'fulfilled') setAllergies(unwrap(results[1].value));
    else toast.error('Could not load allergy records');
    if (results[2].status === 'fulfilled') setVaccinations(unwrap(results[2].value));
    else toast.error('Could not load vaccination records');
    setLoading(false);
  };

  const cards = [
    { label: 'Condition records', count: conditions.length, icon: Stethoscope, color: 'bg-purple-100 text-purple-700', href: '/medical/conditions' },
    { label: 'Allergy records', count: allergies.length, icon: AlertTriangle, color: 'bg-red-100 text-red-700', href: '/medical/allergies' },
    { label: 'Vaccination records', count: vaccinations.length, icon: Syringe, color: 'bg-blue-100 text-blue-700', href: '/wellness/vaccinations' },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between"><div><h1 className="text-2xl font-bold text-secondary-900">Medical records</h1><p className="text-secondary-600">Review the health records stored in your HealthSphere account.</p></div><Link to="/medical/conditions"><Button leftIcon={<Plus className="h-4 w-4" />}>Add condition</Button></Link></div>
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">{cards.map((card) => <Link key={card.label} to={card.href}><Card className="h-full transition-shadow hover:shadow-md"><CardContent className="flex items-center justify-between p-5"><div><p className="text-sm text-secondary-600">{card.label}</p><p className="mt-1 text-3xl font-semibold text-secondary-900">{loading ? '—' : card.count}</p></div><div className={`flex h-11 w-11 items-center justify-center rounded-xl ${card.color}`}><card.icon className="h-5 w-5" /></div></CardContent></Card></Link>)}</div>
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card><CardHeader className="flex flex-row items-center justify-between"><CardTitle className="flex items-center gap-2"><Stethoscope className="h-5 w-5" />Conditions</CardTitle><Link className="text-sm text-primary-600 hover:underline" to="/medical/conditions">View all</Link></CardHeader><CardContent>{loading ? <p className="text-sm text-secondary-500">Loading…</p> : conditions.length === 0 ? <p className="py-6 text-center text-sm text-secondary-500">No condition records have been added.</p> : <div className="divide-y divide-secondary-100">{conditions.slice(0, 5).map((item) => <div key={item.id} className="flex items-center justify-between gap-3 py-3"><span className="font-medium text-secondary-900">{item.name}</span><Badge variant={item.status === 'active' ? 'danger' : 'secondary'}>{item.status.replace('_', ' ')}</Badge></div>)}</div>}</CardContent></Card>
        <Card><CardHeader className="flex flex-row items-center justify-between"><CardTitle className="flex items-center gap-2"><AlertTriangle className="h-5 w-5" />Allergies</CardTitle><Link className="text-sm text-primary-600 hover:underline" to="/medical/allergies">View all</Link></CardHeader><CardContent>{loading ? <p className="text-sm text-secondary-500">Loading…</p> : allergies.length === 0 ? <p className="py-6 text-center text-sm text-secondary-500">No allergy records have been added.</p> : <div className="divide-y divide-secondary-100">{allergies.slice(0, 5).map((item) => <div key={item.id} className="flex items-center justify-between gap-3 py-3"><span className="font-medium text-secondary-900">{item.allergen}</span><Badge variant={item.severity === 'severe' || item.severity === 'life_threatening' ? 'danger' : 'secondary'}>{item.severity.replace('_', ' ')}</Badge></div>)}</div>}</CardContent></Card>
        <Card><CardHeader className="flex flex-row items-center justify-between"><CardTitle className="flex items-center gap-2"><Syringe className="h-5 w-5" />Vaccination records</CardTitle><Link className="text-sm text-primary-600 hover:underline" to="/wellness/vaccinations">View all</Link></CardHeader><CardContent>{loading ? <p className="text-sm text-secondary-500">Loading…</p> : vaccinations.length === 0 ? <p className="py-6 text-center text-sm text-secondary-500">No vaccination records have been added.</p> : <div className="divide-y divide-secondary-100">{vaccinations.slice(0, 5).map((item) => <div key={item.id} className="py-3 font-medium text-secondary-900">{item.vaccine_name}</div>)}</div>}</CardContent></Card>
        <Card><CardContent className="flex h-full flex-col justify-center p-6"><ShieldCheck className="mb-3 h-9 w-9 text-primary-600" /><h2 className="font-semibold text-secondary-900">Keep records accurate</h2><p className="mt-1 text-sm text-secondary-600">HealthSphere is a record-keeping tool. It does not diagnose conditions, interpret lab results, or verify medical information.</p><Link to="/documents" className="mt-4 inline-flex items-center gap-2 text-sm font-medium text-primary-600 hover:underline"><FileText className="h-4 w-4" />Manage medical documents</Link></CardContent></Card>
      </div>
    </div>
  );
}
