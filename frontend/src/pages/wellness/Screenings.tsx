import React, { useEffect, useMemo, useState } from 'react';
import { Plus, Search, Edit2, Trash2, ClipboardList } from 'lucide-react';
import { api } from '../../services/api';
import { Card, CardContent, Badge, Button, Input, Select, Modal, Textarea } from '../../components/ui';
import { toast } from 'react-hot-toast';

interface FamilyMember { id: number; name: string; family_relationship: string }
interface Screening {
  id: number; family_member_id: number; screening_name: string; screening_type: string;
  frequency_months?: number | null; last_screened_at?: string | null; next_due_at?: string | null;
  status: 'due' | 'completed' | 'overdue' | 'not_applicable' | 'declined';
  result?: string | null; provider?: string | null; notes?: string | null;
}
const statuses = [
  { value: 'due', label: 'Due' }, { value: 'completed', label: 'Completed' },
  { value: 'overdue', label: 'Overdue' }, { value: 'not_applicable', label: 'Not applicable' },
  { value: 'declined', label: 'Declined' },
];
const localDate = (value?: string | null) => value ? value.slice(0, 10) : '';

export function Screenings() {
  const [items, setItems] = useState<Screening[]>([]);
  const [members, setMembers] = useState<FamilyMember[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<Screening | null>(null);
  const [query, setQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [memberFilter, setMemberFilter] = useState('');
  const [form, setForm] = useState({
    family_member_id: '', screening_name: '', screening_type: '', frequency_months: '12',
    last_screened_at: '', next_due_at: '', status: 'due', result: '', provider: '', notes: '',
  });

  useEffect(() => { void loadData(); }, []);
  const loadData = async () => {
    try {
      const [screenings, family] = await Promise.all([api.getScreenings(), api.getFamilyMembers()]);
      setItems(Array.isArray(screenings) ? screenings : screenings.items || []);
      setMembers(family || []);
    } catch (error) { toast.error('Could not load screening records'); }
    finally { setLoading(false); }
  };

  const openNew = () => { setEditing(null); setForm({ family_member_id: members.length === 1 ? String(members[0].id) : '', screening_name: '', screening_type: '', frequency_months: '12', last_screened_at: '', next_due_at: '', status: 'due', result: '', provider: '', notes: '' }); setModalOpen(true); };
  const openEdit = (item: Screening) => { setEditing(item); setForm({ family_member_id: String(item.family_member_id), screening_name: item.screening_name, screening_type: item.screening_type, frequency_months: item.frequency_months ? String(item.frequency_months) : '', last_screened_at: localDate(item.last_screened_at), next_due_at: localDate(item.next_due_at), status: item.status, result: item.result || '', provider: item.provider || '', notes: item.notes || '' }); setModalOpen(true); };

  const save = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!editing && !form.family_member_id) { toast.error('Select the family profile for this screening'); return; }
    if (!form.screening_name.trim() || !form.screening_type.trim()) { toast.error('Enter a screening name and type'); return; }
    const payload: any = {
      screening_name: form.screening_name.trim(), screening_type: form.screening_type.trim(),
      frequency_months: form.frequency_months ? Number(form.frequency_months) : null,
      last_screened_at: form.last_screened_at ? new Date(form.last_screened_at).toISOString() : null,
      next_due_at: form.next_due_at ? new Date(form.next_due_at).toISOString() : null,
      status: form.status, result: form.result.trim() || null, provider: form.provider.trim() || null,
      notes: form.notes.trim() || null,
    };
    try {
      setSaving(true);
      if (editing) { await api.updateScreening(editing.id, payload); toast.success('Screening updated'); }
      else { await api.createScreening({ ...payload, family_member_id: Number(form.family_member_id) }); toast.success('Screening added'); }
      setModalOpen(false); setEditing(null); await loadData();
    } catch (error: any) { toast.error(error.response?.data?.detail || 'Could not save screening'); }
    finally { setSaving(false); }
  };

  const remove = async (id: number) => { if (!window.confirm('Delete this screening record?')) return; try { await api.deleteScreening(id); toast.success('Screening deleted'); await loadData(); } catch (error: any) { toast.error(error.response?.data?.detail || 'Could not delete screening'); } };
  const filtered = useMemo(() => items.filter((item) => (!memberFilter || String(item.family_member_id) === memberFilter)
    && (!statusFilter || item.status === statusFilter)
    && (!query.trim() || `${item.screening_name} ${item.screening_type} ${item.provider || ''}`.toLowerCase().includes(query.trim().toLowerCase()))), [items, memberFilter, statusFilter, query]);
  const memberName = (id: number) => members.find((m) => m.id === id)?.name || `Family member ${id}`;

  if (loading) return <div className="space-y-6"><h1 className="text-2xl font-bold text-secondary-900">Preventive screenings</h1><Card className="animate-pulse"><CardContent className="h-56" /></Card></div>;

  return <div className="space-y-6">
    <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between"><div><h1 className="text-2xl font-bold text-secondary-900">Preventive screenings</h1><p className="text-secondary-600">Record screening history, due dates and results.</p></div><Button onClick={openNew} leftIcon={<Plus className="h-4 w-4" />} disabled={!members.length}>Add screening</Button></div>
    {!members.length && <p className="rounded-lg border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">Create a family profile before adding screening records.</p>}
    <Card><CardContent className="flex flex-col gap-3 p-4 sm:flex-row"><div className="relative flex-1"><Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-secondary-400" /><Input className="pl-10" placeholder="Search screenings..." value={query} onChange={(e) => setQuery(e.target.value)} /></div><Select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} options={[{ value: '', label: 'All statuses' }, ...statuses]} /><Select value={memberFilter} onChange={(e) => setMemberFilter(e.target.value)} options={[{ value: '', label: 'All family profiles' }, ...members.map((m) => ({ value: String(m.id), label: m.name }))]} /></CardContent></Card>
    <Card><CardContent className="p-0">{filtered.length === 0 ? <div className="py-16 text-center"><ClipboardList className="mx-auto mb-3 h-12 w-12 text-secondary-300" /><p className="font-medium text-secondary-900">No screening records found</p><p className="mt-1 text-sm text-secondary-600">Add a screening record or adjust your filters.</p></div> : <div className="divide-y divide-secondary-100">{filtered.map((item) => <div key={item.id} className="flex flex-col justify-between gap-3 p-5 sm:flex-row sm:items-center"><div><div className="flex flex-wrap items-center gap-2"><h2 className="font-semibold text-secondary-900">{item.screening_name}</h2><Badge variant={item.status === 'overdue' ? 'danger' : item.status === 'completed' ? 'success' : 'secondary'}>{item.status.replace('_', ' ')}</Badge></div><p className="mt-1 text-sm text-secondary-600">{item.screening_type} · {memberName(item.family_member_id)}</p><p className="text-sm text-secondary-500">Last screened: {item.last_screened_at ? new Date(item.last_screened_at).toLocaleDateString() : 'Not recorded'} · Next due: {item.next_due_at ? new Date(item.next_due_at).toLocaleDateString() : 'Not recorded'}</p>{item.result && <p className="mt-1 text-sm text-secondary-600">Result: {item.result}</p>}{item.provider && <p className="text-sm text-secondary-500">Provider: {item.provider}</p>}{item.notes && <p className="mt-1 text-sm text-secondary-500">{item.notes}</p>}</div><div className="flex shrink-0 gap-2 self-end sm:self-center"><Button size="sm" variant="ghost" onClick={() => openEdit(item)} aria-label="Edit screening"><Edit2 className="h-4 w-4" /></Button><Button size="sm" variant="ghost" className="text-danger-600" onClick={() => remove(item.id)} aria-label="Delete screening"><Trash2 className="h-4 w-4" /></Button></div></div>)}</div>}</CardContent></Card>
    <p className="text-sm text-secondary-500">Screening dates and statuses are manually maintained. HealthSphere does not recommend screening schedules or interpret results.</p>
    <Modal isOpen={modalOpen} onClose={() => { setModalOpen(false); setEditing(null); }} title={editing ? 'Edit screening' : 'Add screening'} size="lg"><form onSubmit={save} className="space-y-4">
      {!editing && <Select label="Family profile" value={form.family_member_id} onChange={(e) => setForm((current) => ({ ...current, family_member_id: e.target.value }))} options={members.map((m) => ({ value: String(m.id), label: `${m.name} (${m.family_relationship})` }))} required />}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2"><Input label="Screening name" value={form.screening_name} onChange={(e) => setForm((current) => ({ ...current, screening_name: e.target.value }))} required /><Input label="Screening type" value={form.screening_type} onChange={(e) => setForm((current) => ({ ...current, screening_type: e.target.value }))} required /><Input label="Repeat interval (months)" type="number" min="1" value={form.frequency_months} onChange={(e) => setForm((current) => ({ ...current, frequency_months: e.target.value }))} /><Select label="Status" value={form.status} onChange={(e) => setForm((current) => ({ ...current, status: e.target.value }))} options={statuses} /><Input label="Last screened date" type="date" value={form.last_screened_at} onChange={(e) => setForm((current) => ({ ...current, last_screened_at: e.target.value }))} /><Input label="Next due date" type="date" value={form.next_due_at} onChange={(e) => setForm((current) => ({ ...current, next_due_at: e.target.value }))} /><Input label="Result (optional)" value={form.result} onChange={(e) => setForm((current) => ({ ...current, result: e.target.value }))} /><Input label="Provider (optional)" value={form.provider} onChange={(e) => setForm((current) => ({ ...current, provider: e.target.value }))} /></div>
      <Textarea label="Notes (optional)" rows={3} value={form.notes} onChange={(e) => setForm((current) => ({ ...current, notes: e.target.value }))} />
      <div className="flex justify-end gap-3 border-t border-secondary-100 pt-4"><Button type="button" variant="outline" disabled={saving} onClick={() => setModalOpen(false)}>Cancel</Button><Button type="submit" loading={saving} disabled={saving}>{editing ? 'Save changes' : 'Add screening'}</Button></div>
    </form></Modal>
  </div>;
}
