import React, { useEffect, useMemo, useState } from 'react';
import { Plus, Search, Trash2, Edit2, Activity } from 'lucide-react';
import { api } from '../../services/api';
import { Card, CardContent, Badge, Button, Input, Select, Modal, Textarea } from '../../components/ui';
import { toast } from 'react-hot-toast';

interface FamilyMember { id: number; name: string; family_relationship: string }
interface WellnessLog {
  id: number; family_member_id: number; log_type: string; value?: number | null;
  value_text?: string | null; unit?: string | null; notes?: string | null; logged_at: string;
}

const logTypes = [
  { value: 'mood', label: 'Mood' }, { value: 'sleep', label: 'Sleep' },
  { value: 'exercise', label: 'Exercise' }, { value: 'nutrition', label: 'Nutrition' },
  { value: 'stress', label: 'Stress' }, { value: 'water_intake', label: 'Water intake' },
  { value: 'weight', label: 'Weight' }, { value: 'custom', label: 'Custom' },
];
const localInput = (date = new Date()) => new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0, 16);

export function WellnessLogs() {
  const [items, setItems] = useState<WellnessLog[]>([]);
  const [members, setMembers] = useState<FamilyMember[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<WellnessLog | null>(null);
  const [query, setQuery] = useState('');
  const [typeFilter, setTypeFilter] = useState('');
  const [memberFilter, setMemberFilter] = useState('');
  const [form, setForm] = useState({ family_member_id: '', log_type: 'water_intake', value: '', value_text: '', unit: '', logged_at: localInput(), notes: '' });

  useEffect(() => { void loadData(); }, []);
  const loadData = async () => {
    try {
      const [logs, family] = await Promise.all([api.getWellnessLogs(), api.getFamilyMembers()]);
      setItems(Array.isArray(logs) ? logs : logs.items || []);
      setMembers(family || []);
    } catch (error) { toast.error('Could not load wellness logs'); }
    finally { setLoading(false); }
  };

  const openNew = () => { setEditing(null); setForm({ family_member_id: members.length === 1 ? String(members[0].id) : '', log_type: 'water_intake', value: '', value_text: '', unit: '', logged_at: localInput(), notes: '' }); setModalOpen(true); };
  const openEdit = (item: WellnessLog) => { setEditing(item); setForm({ family_member_id: String(item.family_member_id), log_type: item.log_type, value: item.value === null || item.value === undefined ? '' : String(item.value), value_text: item.value_text || '', unit: item.unit || '', logged_at: localInput(new Date(item.logged_at)), notes: item.notes || '' }); setModalOpen(true); };

  const save = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!editing && !form.family_member_id) { toast.error('Select the family profile for this log'); return; }
    if (form.value.trim() === '' && !form.value_text.trim()) { toast.error('Enter a value or text entry'); return; }
    const payload: any = {
      log_type: form.log_type, value: form.value.trim() === '' ? null : Number(form.value),
      value_text: form.value_text.trim() || null, unit: form.unit.trim() || null,
      logged_at: new Date(form.logged_at).toISOString(), notes: form.notes.trim() || null,
    };
    try {
      setSaving(true);
      if (editing) { delete payload.log_type; await api.updateWellnessLog(editing.id, payload); toast.success('Wellness log updated'); }
      else { await api.createWellnessLog({ ...payload, family_member_id: Number(form.family_member_id) }); toast.success('Wellness log added'); }
      setModalOpen(false); setEditing(null); await loadData();
    } catch (error: any) { toast.error(error.response?.data?.detail || 'Could not save wellness log'); }
    finally { setSaving(false); }
  };

  const remove = async (id: number) => { if (!window.confirm('Delete this wellness log?')) return; try { await api.deleteWellnessLog(id); toast.success('Log deleted'); await loadData(); } catch (error: any) { toast.error(error.response?.data?.detail || 'Could not delete log'); } };

  const filtered = useMemo(() => items.filter((item) => {
    const matchesQuery = !query.trim() || `${item.log_type} ${item.notes || ''} ${item.value_text || ''}`.toLowerCase().includes(query.trim().toLowerCase());
    return matchesQuery && (!typeFilter || item.log_type === typeFilter) && (!memberFilter || String(item.family_member_id) === memberFilter);
  }), [items, query, typeFilter, memberFilter]);
  const memberName = (id: number) => members.find((member) => member.id === id)?.name || `Family member ${id}`;

  if (loading) return <div className="space-y-6"><h1 className="text-2xl font-bold text-secondary-900">Wellness log</h1><Card className="animate-pulse"><CardContent className="h-56" /></Card></div>;

  return <div className="space-y-6">
    <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between"><div><h1 className="text-2xl font-bold text-secondary-900">Wellness log</h1><p className="text-secondary-600">Record personal wellness notes and measurements.</p></div><Button onClick={openNew} leftIcon={<Plus className="h-4 w-4" />} disabled={!members.length}>Add log entry</Button></div>
    {!members.length && <p className="rounded-lg border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">Create a family profile before adding wellness logs.</p>}
    <Card><CardContent className="flex flex-col gap-3 p-4 sm:flex-row"><div className="relative flex-1"><Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-secondary-400" /><Input className="pl-10" placeholder="Search wellness entries..." value={query} onChange={(e) => setQuery(e.target.value)} /></div><Select value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)} options={[{ value: '', label: 'All types' }, ...logTypes]} /><Select value={memberFilter} onChange={(e) => setMemberFilter(e.target.value)} options={[{ value: '', label: 'All family profiles' }, ...members.map((m) => ({ value: String(m.id), label: m.name }))]} /></CardContent></Card>
    <Card><CardContent className="p-0">{filtered.length === 0 ? <div className="py-16 text-center"><Activity className="mx-auto mb-3 h-12 w-12 text-secondary-300" /><p className="font-medium text-secondary-900">No wellness entries found</p><p className="mt-1 text-sm text-secondary-600">Add a log entry or adjust your filters.</p></div> : <div className="divide-y divide-secondary-100">{filtered.map((item) => <div key={item.id} className="flex flex-col justify-between gap-3 p-5 sm:flex-row sm:items-center"><div><div className="flex flex-wrap items-center gap-2"><h2 className="font-semibold capitalize text-secondary-900">{item.log_type.replace('_', ' ')}</h2><Badge variant="secondary">{memberName(item.family_member_id)}</Badge></div><p className="mt-1 text-sm text-secondary-600">{item.value ?? item.value_text ?? '—'} {item.unit || ''}</p><p className="text-xs text-secondary-500">{new Date(item.logged_at).toLocaleString()}</p>{item.notes && <p className="mt-1 text-sm text-secondary-500">{item.notes}</p>}</div><div className="flex shrink-0 gap-2 self-end sm:self-center"><Button size="sm" variant="ghost" onClick={() => openEdit(item)} aria-label="Edit log"><Edit2 className="h-4 w-4" /></Button><Button size="sm" variant="ghost" className="text-danger-600" onClick={() => remove(item.id)} aria-label="Delete log"><Trash2 className="h-4 w-4" /></Button></div></div>)}</div>}</CardContent></Card>
    <p className="text-sm text-secondary-500">Entries are manually recorded and are not automatically checked against medical devices or clinical targets.</p>
    <Modal isOpen={modalOpen} onClose={() => { setModalOpen(false); setEditing(null); }} title={editing ? 'Edit wellness log' : 'Add wellness log'} size="lg"><form onSubmit={save} className="space-y-4">
      {!editing && <Select label="Family profile" value={form.family_member_id} onChange={(e) => setForm((current) => ({ ...current, family_member_id: e.target.value }))} options={members.map((m) => ({ value: String(m.id), label: `${m.name} (${m.family_relationship})` }))} required />}
      <Select label="Entry type" value={form.log_type} disabled={Boolean(editing)} onChange={(e) => setForm((current) => ({ ...current, log_type: e.target.value }))} options={logTypes} />
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2"><Input label="Numeric value (optional)" type="number" step="any" value={form.value} onChange={(e) => setForm((current) => ({ ...current, value: e.target.value }))} /><Input label="Unit (optional)" value={form.unit} onChange={(e) => setForm((current) => ({ ...current, unit: e.target.value }))} /></div>
      <Input label="Text entry (optional)" value={form.value_text} onChange={(e) => setForm((current) => ({ ...current, value_text: e.target.value }))} /><Input label="Date and time" type="datetime-local" value={form.logged_at} onChange={(e) => setForm((current) => ({ ...current, logged_at: e.target.value }))} required /><Textarea label="Notes (optional)" rows={3} value={form.notes} onChange={(e) => setForm((current) => ({ ...current, notes: e.target.value }))} />
      <div className="flex justify-end gap-3 border-t border-secondary-100 pt-4"><Button type="button" variant="outline" disabled={saving} onClick={() => setModalOpen(false)}>Cancel</Button><Button type="submit" loading={saving} disabled={saving}>{editing ? 'Save changes' : 'Add entry'}</Button></div>
    </form></Modal>
  </div>;
}
