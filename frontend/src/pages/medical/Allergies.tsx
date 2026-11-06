import React, { useEffect, useMemo, useState } from 'react';
import { AlertTriangle, Plus, Search, Edit2, Trash2 } from 'lucide-react';
import { api } from '../../services/api';
import { Card, CardContent, Badge, Button, Input, Modal, Select, Textarea } from '../../components/ui';
import { toast } from 'react-hot-toast';

interface FamilyMember { id: number; name: string; family_relationship: string }
interface AllergyItem {
  id: number; family_member_id: number; allergen: string; allergy_type: string;
  severity: string; reaction?: string | null; onset_date?: string | null; notes?: string | null;
  is_active: boolean;
}
const types = [
  { value: 'drug', label: 'Drug' }, { value: 'food', label: 'Food' },
  { value: 'environmental', label: 'Environmental' }, { value: 'latex', label: 'Latex' },
  { value: 'insect', label: 'Insect' }, { value: 'other', label: 'Other' },
];
const severities = ['mild', 'moderate', 'severe', 'life_threatening'].map((value) => ({ value, label: value.replace('_', ' ') }));

export function Allergies() {
  const [items, setItems] = useState<AllergyItem[]>([]);
  const [members, setMembers] = useState<FamilyMember[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<AllergyItem | null>(null);
  const [query, setQuery] = useState('');
  const [typeFilter, setTypeFilter] = useState('');
  const [form, setForm] = useState({ family_member_id: '', allergen: '', allergy_type: 'food', severity: 'moderate', reaction: '', onset_date: '', diagnosed_by: '', notes: '', is_active: true });

  useEffect(() => { void loadData(); }, []);
  const loadData = async () => {
    try {
      const [allergies, family] = await Promise.all([api.getAllergies(), api.getFamilyMembers()]);
      setItems(Array.isArray(allergies) ? allergies : allergies.items || []);
      setMembers(family || []);
    } catch (error) { toast.error('Could not load allergy records'); }
    finally { setLoading(false); }
  };
  const resetForm = () => setForm({ family_member_id: members.length === 1 ? String(members[0].id) : '', allergen: '', allergy_type: 'food', severity: 'moderate', reaction: '', onset_date: '', diagnosed_by: '', notes: '', is_active: true });
  const openNew = () => { setEditing(null); resetForm(); setModalOpen(true); };
  const openEdit = (item: AllergyItem) => { setEditing(item); setForm({ family_member_id: String(item.family_member_id), allergen: item.allergen, allergy_type: item.allergy_type, severity: item.severity, reaction: item.reaction || '', onset_date: item.onset_date?.slice(0, 10) || '', diagnosed_by: '', notes: item.notes || '', is_active: item.is_active }); setModalOpen(true); };

  const save = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!editing && !form.family_member_id) { toast.error('Select the family profile for this allergy'); return; }
    if (!form.allergen.trim()) { toast.error('Enter an allergen'); return; }
    const payload: any = { allergen: form.allergen.trim(), allergy_type: form.allergy_type, severity: form.severity, reaction: form.reaction.trim() || null, onset_date: form.onset_date || null, diagnosed_by: form.diagnosed_by.trim() || null, notes: form.notes.trim() || null, is_active: form.is_active };
    try {
      setSaving(true);
      if (editing) { await api.updateAllergy(editing.id, payload); toast.success('Allergy updated'); }
      else { await api.createAllergy({ ...payload, family_member_id: Number(form.family_member_id) }); toast.success('Allergy added'); }
      setModalOpen(false); setEditing(null); await loadData();
    } catch (error: any) { toast.error(error.response?.data?.detail || 'Could not save allergy'); }
    finally { setSaving(false); }
  };
  const remove = async (id: number) => { if (!window.confirm('Delete this allergy record?')) return; try { await api.deleteAllergy(id); toast.success('Allergy deleted'); await loadData(); } catch (error: any) { toast.error(error.response?.data?.detail || 'Could not delete allergy'); } };
  const filtered = useMemo(() => items.filter((item) => (!typeFilter || item.allergy_type === typeFilter) && (!query.trim() || `${item.allergen} ${item.reaction || ''}`.toLowerCase().includes(query.trim().toLowerCase()))), [items, typeFilter, query]);
  const memberName = (id: number) => members.find((m) => m.id === id)?.name || `Family member ${id}`;

  if (loading) return <div className="space-y-6"><h1 className="text-2xl font-bold text-secondary-900">Allergies</h1><Card className="animate-pulse"><CardContent className="h-56" /></Card></div>;
  return <div className="space-y-6">
    <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between"><div><h1 className="text-2xl font-bold text-secondary-900">Allergies</h1><p className="text-secondary-600">Record allergens, reactions and severity for family profiles.</p></div><Button onClick={openNew} leftIcon={<Plus className="h-4 w-4" />} disabled={!members.length}>Add allergy</Button></div>
    {!members.length && <p className="rounded-lg border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">Create a family profile before adding allergy records.</p>}
    <Card><CardContent className="flex flex-col gap-3 p-4 sm:flex-row"><div className="relative flex-1"><Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-secondary-400" /><Input className="pl-10" placeholder="Search allergies or reactions..." value={query} onChange={(e) => setQuery(e.target.value)} /></div><Select value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)} options={[{ value: '', label: 'All types' }, ...types]} /></CardContent></Card>
    <Card><CardContent className="p-0">{filtered.length === 0 ? <div className="py-16 text-center"><AlertTriangle className="mx-auto mb-3 h-12 w-12 text-secondary-300" /><p className="font-medium text-secondary-900">No allergy records found</p><p className="mt-1 text-sm text-secondary-600">Add an allergy record or adjust your filters.</p></div> : <div className="divide-y divide-secondary-100">{filtered.map((item) => <div key={item.id} className="flex flex-col justify-between gap-3 p-5 sm:flex-row sm:items-center"><div><div className="flex flex-wrap items-center gap-2"><h2 className="font-semibold text-secondary-900">{item.allergen}</h2><Badge variant={item.severity === 'severe' || item.severity === 'life_threatening' ? 'danger' : item.severity === 'moderate' ? 'warning' : 'secondary'}>{item.severity.replace('_', ' ')}</Badge><Badge variant="secondary">{item.allergy_type}</Badge>{!item.is_active && <Badge variant="outline">Inactive</Badge>}</div><p className="mt-1 text-sm text-secondary-600">For {memberName(item.family_member_id)}{item.onset_date ? ` · Reported ${item.onset_date.slice(0, 10)}` : ''}</p>{item.reaction && <p className="text-sm text-secondary-500">Reaction: {item.reaction}</p>}{item.notes && <p className="mt-1 text-sm text-secondary-500">{item.notes}</p>}</div><div className="flex shrink-0 gap-2 self-end sm:self-center"><Button size="sm" variant="ghost" onClick={() => openEdit(item)} aria-label="Edit allergy"><Edit2 className="h-4 w-4" /></Button><Button size="sm" variant="ghost" className="text-danger-600" onClick={() => remove(item.id)} aria-label="Delete allergy"><Trash2 className="h-4 w-4" /></Button></div></div>)}</div>}</CardContent></Card>
    <p className="text-sm text-secondary-500">Allergy records are user-entered and are not independently verified. Seek urgent medical care for a suspected severe allergic reaction.</p>
    <Modal isOpen={modalOpen} onClose={() => { setModalOpen(false); setEditing(null); }} title={editing ? 'Edit allergy' : 'Add allergy'} size="lg"><form onSubmit={save} className="space-y-4">
      {!editing && <Select label="Family profile" value={form.family_member_id} onChange={(e) => setForm((current) => ({ ...current, family_member_id: e.target.value }))} options={members.map((m) => ({ value: String(m.id), label: `${m.name} (${m.family_relationship})` }))} required />}
      <Input label="Allergen" value={form.allergen} onChange={(e) => setForm((current) => ({ ...current, allergen: e.target.value }))} required />
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2"><Select label="Type" value={form.allergy_type} onChange={(e) => setForm((current) => ({ ...current, allergy_type: e.target.value }))} options={types} /><Select label="Severity" value={form.severity} onChange={(e) => setForm((current) => ({ ...current, severity: e.target.value }))} options={severities} /><Input label="Onset date (optional)" type="date" value={form.onset_date} onChange={(e) => setForm((current) => ({ ...current, onset_date: e.target.value }))} /><Input label="Diagnosed by (optional)" value={form.diagnosed_by} onChange={(e) => setForm((current) => ({ ...current, diagnosed_by: e.target.value }))} /></div>
      <Input label="Reaction (optional)" value={form.reaction} onChange={(e) => setForm((current) => ({ ...current, reaction: e.target.value }))} /><Textarea label="Notes (optional)" rows={3} value={form.notes} onChange={(e) => setForm((current) => ({ ...current, notes: e.target.value }))} />
      <label className="flex items-center gap-2 text-sm text-secondary-700"><input type="checkbox" checked={form.is_active} onChange={(e) => setForm((current) => ({ ...current, is_active: e.target.checked }))} />Active allergy record</label>
      <div className="flex justify-end gap-3 border-t border-secondary-100 pt-4"><Button type="button" variant="outline" disabled={saving} onClick={() => setModalOpen(false)}>Cancel</Button><Button type="submit" loading={saving} disabled={saving}>{editing ? 'Save changes' : 'Add allergy'}</Button></div>
    </form></Modal>
  </div>;
}
