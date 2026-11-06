import React, { useEffect, useMemo, useState } from 'react';
import { HeartPulse, Plus, Search, Edit2, Trash2 } from 'lucide-react';
import { api } from '../../services/api';
import { Card, CardContent, Badge, Button, Input, Select, Modal, Textarea } from '../../components/ui';
import { toast } from 'react-hot-toast';

interface FamilyMember { id: number; name: string; family_relationship: string }
interface VitalSign { id: number; family_member_id: number; vital_type: string; value: number; unit: string; measured_at: string; notes?: string | null; }
const vitalTypes = [
  { value: 'blood_pressure_systolic', label: 'Blood pressure — systolic', unit: 'mmHg' },
  { value: 'blood_pressure_diastolic', label: 'Blood pressure — diastolic', unit: 'mmHg' },
  { value: 'heart_rate', label: 'Heart rate', unit: 'bpm' },
  { value: 'temperature', label: 'Temperature', unit: '°C' },
  { value: 'respiratory_rate', label: 'Respiratory rate', unit: 'breaths/min' },
  { value: 'oxygen_saturation', label: 'Oxygen saturation', unit: '%' },
  { value: 'blood_glucose', label: 'Blood glucose', unit: 'mg/dL' },
  { value: 'weight', label: 'Weight', unit: 'kg' },
  { value: 'height', label: 'Height', unit: 'cm' },
  { value: 'bmi', label: 'BMI', unit: 'kg/m²' },
];
const localInput = (date = new Date()) => new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0, 16);

export function VitalSigns() {
  const [items, setItems] = useState<VitalSign[]>([]);
  const [members, setMembers] = useState<FamilyMember[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<VitalSign | null>(null);
  const [query, setQuery] = useState('');
  const [typeFilter, setTypeFilter] = useState('');
  const [memberFilter, setMemberFilter] = useState('');
  const [form, setForm] = useState({ family_member_id: '', vital_type: 'heart_rate', value: '', unit: 'bpm', measured_at: localInput(), notes: '' });

  useEffect(() => { void loadData(); }, []);
  const loadData = async () => {
    try {
      const [vitals, family] = await Promise.all([api.getVitalSigns(), api.getFamilyMembers()]);
      setItems(Array.isArray(vitals) ? vitals : vitals.items || []);
      setMembers(family || []);
    } catch (error) { toast.error('Could not load vital sign records'); }
    finally { setLoading(false); }
  };

  const openNew = () => { setEditing(null); setForm({ family_member_id: members.length === 1 ? String(members[0].id) : '', vital_type: 'heart_rate', value: '', unit: 'bpm', measured_at: localInput(), notes: '' }); setModalOpen(true); };
  const openEdit = (item: VitalSign) => { setEditing(item); setForm({ family_member_id: String(item.family_member_id), vital_type: item.vital_type, value: String(item.value), unit: item.unit, measured_at: localInput(new Date(item.measured_at)), notes: item.notes || '' }); setModalOpen(true); };

  const save = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!editing && !form.family_member_id) { toast.error('Select a family profile'); return; }
    const value = Number(form.value);
    if (!Number.isFinite(value)) { toast.error('Enter a valid measurement'); return; }
    if (!form.unit.trim()) { toast.error('Enter a unit'); return; }
    const payload = { value, unit: form.unit.trim(), measured_at: new Date(form.measured_at).toISOString(), notes: form.notes.trim() || null };
    try {
      setSaving(true);
      if (editing) { await api.updateVitalSigns(editing.id, payload); toast.success('Vital sign updated'); }
      else { await api.createVitalSigns({ ...payload, vital_type: form.vital_type, family_member_id: Number(form.family_member_id) }); toast.success('Vital sign recorded'); }
      setModalOpen(false); setEditing(null); await loadData();
    } catch (error: any) { toast.error(error.response?.data?.detail || 'Could not save vital sign'); }
    finally { setSaving(false); }
  };

  const remove = async (id: number) => { if (!window.confirm('Delete this vital sign record?')) return; try { await api.deleteVitalSigns(id); toast.success('Record deleted'); await loadData(); } catch (error: any) { toast.error(error.response?.data?.detail || 'Could not delete record'); } };

  const filtered = useMemo(() => items.filter((item) => (!memberFilter || String(item.family_member_id) === memberFilter)
    && (!typeFilter || item.vital_type === typeFilter)
    && (!query.trim() || `${item.vital_type} ${item.value} ${item.unit} ${item.notes || ''}`.toLowerCase().includes(query.trim().toLowerCase()))), [items, memberFilter, typeFilter, query]);
  const memberName = (id: number) => members.find((m) => m.id === id)?.name || `Family member ${id}`;
  const getLabel = (type: string) => vitalTypes.find((option) => option.value === type)?.label || type.replace(/_/g, ' ');

  if (loading) return <div className="space-y-6"><h1 className="text-2xl font-bold text-secondary-900">Vital signs</h1><Card className="animate-pulse"><CardContent className="h-56" /></Card></div>;

  return <div className="space-y-6">
    <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between"><div><h1 className="text-2xl font-bold text-secondary-900">Vital signs</h1><p className="text-secondary-600">Record measurements manually for a selected family profile.</p></div><Button onClick={openNew} leftIcon={<Plus className="h-4 w-4" />} disabled={!members.length}>Record measurement</Button></div>
    {!members.length && <p className="rounded-lg border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">Create a family profile before recording vital signs.</p>}
    <Card><CardContent className="flex flex-col gap-3 p-4 sm:flex-row"><div className="relative flex-1"><Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-secondary-400" /><Input className="pl-10" placeholder="Search measurements..." value={query} onChange={(e) => setQuery(e.target.value)} /></div><Select value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)} options={[{ value: '', label: 'All measurement types' }, ...vitalTypes.map(({ value, label }) => ({ value, label }))]} /><Select value={memberFilter} onChange={(e) => setMemberFilter(e.target.value)} options={[{ value: '', label: 'All family profiles' }, ...members.map((m) => ({ value: String(m.id), label: m.name }))]} /></CardContent></Card>
    <Card><CardContent className="p-0">{filtered.length === 0 ? <div className="py-16 text-center"><HeartPulse className="mx-auto mb-3 h-12 w-12 text-secondary-300" /><p className="font-medium text-secondary-900">No vital sign records found</p><p className="mt-1 text-sm text-secondary-600">Record a measurement or adjust your filters.</p></div> : <div className="divide-y divide-secondary-100">{filtered.map((item) => <div key={item.id} className="flex flex-col justify-between gap-3 p-5 sm:flex-row sm:items-center"><div><h2 className="font-semibold capitalize text-secondary-900">{getLabel(item.vital_type)}</h2><p className="mt-1 text-xl font-semibold text-secondary-800">{item.value} {item.unit}</p><p className="text-sm text-secondary-500">{memberName(item.family_member_id)} · {new Date(item.measured_at).toLocaleString()}</p>{item.notes && <p className="mt-1 text-sm text-secondary-500">{item.notes}</p>}</div><div className="flex shrink-0 gap-2 self-end sm:self-center"><Button size="sm" variant="ghost" onClick={() => openEdit(item)} aria-label="Edit measurement"><Edit2 className="h-4 w-4" /></Button><Button size="sm" variant="ghost" className="text-danger-600" onClick={() => remove(item.id)} aria-label="Delete measurement"><Trash2 className="h-4 w-4" /></Button></div></div>)}</div>}</CardContent></Card>
    <p className="text-sm text-secondary-500">Measurements are user-entered records. HealthSphere does not determine whether a value is normal or provide medical interpretation.</p>
    <Modal isOpen={modalOpen} onClose={() => { setModalOpen(false); setEditing(null); }} title={editing ? 'Edit vital sign' : 'Record vital sign'} size="lg"><form onSubmit={save} className="space-y-4">
      {!editing && <Select label="Family profile" value={form.family_member_id} onChange={(e) => setForm((current) => ({ ...current, family_member_id: e.target.value }))} options={members.map((m) => ({ value: String(m.id), label: `${m.name} (${m.family_relationship})` }))} required />}
      <Select label="Measurement type" value={form.vital_type} disabled={Boolean(editing)} onChange={(e) => { const option = vitalTypes.find((v) => v.value === e.target.value); setForm((current) => ({ ...current, vital_type: e.target.value, unit: option?.unit || '' })); }} options={vitalTypes.map(({ value, label }) => ({ value, label }))} />
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2"><Input label="Value" type="number" step="any" value={form.value} onChange={(e) => setForm((current) => ({ ...current, value: e.target.value }))} required /><Input label="Unit" value={form.unit} onChange={(e) => setForm((current) => ({ ...current, unit: e.target.value }))} required /></div>
      <Input label="Measured date and time" type="datetime-local" value={form.measured_at} onChange={(e) => setForm((current) => ({ ...current, measured_at: e.target.value }))} required /><Textarea label="Notes (optional)" rows={3} value={form.notes} onChange={(e) => setForm((current) => ({ ...current, notes: e.target.value }))} />
      <div className="flex justify-end gap-3 border-t border-secondary-100 pt-4"><Button type="button" variant="outline" disabled={saving} onClick={() => setModalOpen(false)}>Cancel</Button><Button type="submit" loading={saving} disabled={saving}>{editing ? 'Save changes' : 'Record measurement'}</Button></div>
    </form></Modal>
  </div>;
}
