import React, { useEffect, useMemo, useState } from 'react';
import { Plus, Search, Edit2, Trash2, Syringe } from 'lucide-react';
import { api } from '../../services/api';
import { Card, CardContent, Button, Input, Modal, Select, Textarea } from '../../components/ui';
import { toast } from 'react-hot-toast';

interface FamilyMember { id: number; name: string; family_relationship: string }
interface Vaccination {
  id: number;
  family_member_id: number;
  vaccine_name: string;
  vaccine_type?: string | null;
  manufacturer?: string | null;
  lot_number?: string | null;
  reaction?: string | null;
  notes?: string | null;
  administered_at?: string | null;
  next_due_at?: string | null;
  administered_by?: string | null;
  status: 'due' | 'up_to_date' | 'overdue' | 'exempt' | 'unknown';
}

const vaccineStatuses = [
  { value: 'due', label: 'Due' },
  { value: 'up_to_date', label: 'Up to date' },
  { value: 'overdue', label: 'Overdue' },
  { value: 'exempt', label: 'Exempt' },
  { value: 'unknown', label: 'Unknown' },
];
const asDateInput = (value?: string | null) => value ? value.slice(0, 10) : '';

const blankForm = (memberId = '') => ({
  family_member_id: memberId, vaccine_name: '', vaccine_type: '', manufacturer: '',
  lot_number: '', reaction: '', notes: '', administered_at: '', next_due_at: '',
  administered_by: '', status: 'due' as Vaccination['status'],
});

export function Vaccinations() {
  const [items, setItems] = useState<Vaccination[]>([]);
  const [members, setMembers] = useState<FamilyMember[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<Vaccination | null>(null);
  const [query, setQuery] = useState('');
  const [memberFilter, setMemberFilter] = useState('');
  const [form, setForm] = useState(blankForm());

  useEffect(() => { void loadData(); }, []);

  const loadData = async () => {
    try {
      const [vaccinations, family] = await Promise.all([api.getVaccinations(), api.getFamilyMembers()]);
      setItems(Array.isArray(vaccinations) ? vaccinations : vaccinations.items || []);
      setMembers(family || []);
    } catch (error) {
      toast.error('Could not load vaccination records');
    } finally { setLoading(false); }
  };

  const openNew = () => {
    setEditing(null);
    setForm(blankForm(members.length === 1 ? String(members[0].id) : ''));
    setModalOpen(true);
  };

  const openEdit = (item: Vaccination) => {
    setEditing(item);
    setForm({
      family_member_id: String(item.family_member_id), vaccine_name: item.vaccine_name,
      vaccine_type: item.vaccine_type || '', manufacturer: item.manufacturer || '',
      lot_number: item.lot_number || '', reaction: item.reaction || '', notes: item.notes || '',
      administered_at: asDateInput(item.administered_at), next_due_at: asDateInput(item.next_due_at),
      administered_by: item.administered_by || '', status: item.status || 'unknown',
    });
    setModalOpen(true);
  };

  const save = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!form.family_member_id) { toast.error('Select the family profile for this record'); return; }
    if (!form.vaccine_name.trim()) { toast.error('Enter a vaccine name'); return; }
    const payload = {
      family_member_id: Number(form.family_member_id), vaccine_name: form.vaccine_name.trim(),
      vaccine_type: form.vaccine_type.trim() || null, manufacturer: form.manufacturer.trim() || null,
      lot_number: form.lot_number.trim() || null, reaction: form.reaction.trim() || null,
      notes: form.notes.trim() || null,
      administered_at: form.administered_at ? new Date(`${form.administered_at}T00:00:00`).toISOString() : null,
      next_due_at: form.next_due_at ? new Date(`${form.next_due_at}T00:00:00`).toISOString() : null,
      administered_by: form.administered_by.trim() || null, status: form.status,
    };
    try {
      setSaving(true);
      if (editing) {
        const { family_member_id: _memberId, ...updatePayload } = payload;
        await api.updateVaccination(editing.id, updatePayload);
        toast.success('Vaccination record updated');
      } else {
        await api.createVaccination(payload);
        toast.success('Vaccination record added');
      }
      setModalOpen(false);
      setEditing(null);
      await loadData();
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Could not save vaccination record');
    } finally { setSaving(false); }
  };

  const remove = async (id: number) => {
    if (!window.confirm('Delete this vaccination record?')) return;
    try { await api.deleteVaccination(id); toast.success('Record deleted'); await loadData(); }
    catch (error: any) { toast.error(error.response?.data?.detail || 'Could not delete record'); }
  };

  const filtered = useMemo(() => items.filter((item) => {
    const q = query.trim().toLowerCase();
    return (!memberFilter || String(item.family_member_id) === memberFilter)
      && (!q || [item.vaccine_name, item.vaccine_type, item.manufacturer, item.lot_number].some((value) => (value || '').toLowerCase().includes(q)));
  }), [items, query, memberFilter]);

  const memberName = (id: number) => members.find((member) => member.id === id)?.name || `Family member ${id}`;

  if (loading) return <div className="space-y-6"><h1 className="text-2xl font-bold text-secondary-900">Vaccination records</h1><Card className="animate-pulse"><CardContent className="h-56" /></Card></div>;

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div><h1 className="text-2xl font-bold text-secondary-900">Vaccination records</h1><p className="text-secondary-600">Store vaccine details and notes for each family profile.</p></div>
        <Button onClick={openNew} leftIcon={<Plus className="h-4 w-4" />} disabled={!members.length}>Add vaccination</Button>
      </div>
      {!members.length && <div className="rounded-lg border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">Create a family profile before adding vaccination records.</div>}
      <Card><CardContent className="flex flex-col gap-3 p-4 sm:flex-row">
        <div className="relative flex-1"><Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-secondary-400" /><Input className="pl-10" placeholder="Search vaccines, type, or manufacturer..." value={query} onChange={(e) => setQuery(e.target.value)} /></div>
        <Select value={memberFilter} onChange={(e) => setMemberFilter(e.target.value)} options={[{ value: '', label: 'All family profiles' }, ...members.map((member) => ({ value: String(member.id), label: member.name }))]} />
      </CardContent></Card>
      <Card><CardContent className="p-0">
        {filtered.length === 0 ? <div className="py-16 text-center"><Syringe className="mx-auto mb-3 h-12 w-12 text-secondary-300" /><p className="font-medium text-secondary-900">No vaccination records found</p><p className="mt-1 text-sm text-secondary-600">Add a record or adjust your filters.</p></div> :
          <div className="divide-y divide-secondary-100">{filtered.map((item) => <div key={item.id} className="flex flex-col justify-between gap-3 p-5 sm:flex-row sm:items-center">
            <div className="flex min-w-0 items-start gap-3"><div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-blue-100"><Syringe className="h-5 w-5 text-blue-600" /></div><div className="min-w-0"><h2 className="font-semibold text-secondary-900">{item.vaccine_name}</h2><p className="text-sm text-secondary-600">For {memberName(item.family_member_id)}</p><p className="mt-1 text-sm text-secondary-500">{[item.vaccine_type, item.manufacturer, item.lot_number ? `Lot ${item.lot_number}` : ''].filter(Boolean).join(' · ') || 'No additional details recorded'}</p>{item.reaction && <p className="mt-1 text-sm text-secondary-600">Reported reaction: {item.reaction}</p>}{item.notes && <p className="mt-1 text-sm text-secondary-500">{item.notes}</p>}</div></div>
            <div className="flex shrink-0 gap-2 self-end sm:self-center"><Button size="sm" variant="ghost" onClick={() => openEdit(item)} aria-label="Edit vaccination"><Edit2 className="h-4 w-4" /></Button><Button size="sm" variant="ghost" className="text-danger-600" onClick={() => remove(item.id)} aria-label="Delete vaccination"><Trash2 className="h-4 w-4" /></Button></div>
          </div>)}</div>}
      </CardContent></Card>
      <p className="text-sm text-secondary-500">These records are manually entered. HealthSphere does not verify vaccine schedules or determine which vaccinations are medically required.</p>
      <Modal isOpen={modalOpen} onClose={() => { setModalOpen(false); setEditing(null); }} title={editing ? 'Edit vaccination record' : 'Add vaccination record'} size="lg">
        <form onSubmit={save} className="space-y-4">
          <Select label="Family profile" value={form.family_member_id} onChange={(e) => setForm((current) => ({ ...current, family_member_id: e.target.value }))} options={members.map((member) => ({ value: String(member.id), label: `${member.name} (${member.family_relationship})` }))} required />
          <Input label="Vaccine name" value={form.vaccine_name} onChange={(e) => setForm((current) => ({ ...current, vaccine_name: e.target.value }))} required />
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2"><Input label="Vaccine type (optional)" value={form.vaccine_type} onChange={(e) => setForm((current) => ({ ...current, vaccine_type: e.target.value }))} /><Input label="Manufacturer (optional)" value={form.manufacturer} onChange={(e) => setForm((current) => ({ ...current, manufacturer: e.target.value }))} /><Input label="Lot number (optional)" value={form.lot_number} onChange={(e) => setForm((current) => ({ ...current, lot_number: e.target.value }))} /><Input label="Administered date (optional)" type="date" value={form.administered_at} onChange={(e) => setForm((current) => ({ ...current, administered_at: e.target.value }))} /><Input label="Next due date (optional)" type="date" value={form.next_due_at} onChange={(e) => setForm((current) => ({ ...current, next_due_at: e.target.value }))} /><Input label="Administered by (optional)" value={form.administered_by} onChange={(e) => setForm((current) => ({ ...current, administered_by: e.target.value }))} /><Select label="Record status" value={form.status} onChange={(e) => setForm((current) => ({ ...current, status: e.target.value as Vaccination['status'] }))} options={vaccineStatuses} /></div>
          <Input label="Reported reaction (optional)" value={form.reaction} onChange={(e) => setForm((current) => ({ ...current, reaction: e.target.value }))} />
          <Textarea label="Notes (optional)" rows={3} value={form.notes} onChange={(e) => setForm((current) => ({ ...current, notes: e.target.value }))} />
          <div className="flex justify-end gap-3 border-t border-secondary-100 pt-4"><Button type="button" variant="outline" disabled={saving} onClick={() => setModalOpen(false)}>Cancel</Button><Button type="submit" loading={saving} disabled={saving}>{editing ? 'Save changes' : 'Add record'}</Button></div>
        </form>
      </Modal>
    </div>
  );
}
