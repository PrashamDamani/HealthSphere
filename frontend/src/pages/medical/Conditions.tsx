import React, { useEffect, useMemo, useState } from 'react';
import { Plus, Search, Edit2, Trash2, Stethoscope } from 'lucide-react';
import { api } from '../../services/api';
import { Card, CardContent, Badge, Button, Input, Modal, Select, Textarea } from '../../components/ui';
import { toast } from 'react-hot-toast';

interface FamilyMember { id: number; name: string; family_relationship: string }
interface ConditionItem {
  id: number;
  name: string;
  icd10_code?: string | null;
  diagnosed_date?: string | null;
  status: 'active' | 'resolved' | 'chronic' | 'in_remission';
  notes?: string | null;
  family_member_id: number;
  is_deleted: boolean;
}

const statusOptions = [
  { value: 'active', label: 'Active' },
  { value: 'chronic', label: 'Chronic' },
  { value: 'in_remission', label: 'In remission' },
  { value: 'resolved', label: 'Resolved' },
];

export function Conditions() {
  const [items, setItems] = useState<ConditionItem[]>([]);
  const [members, setMembers] = useState<FamilyMember[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [modalOpen, setModalOpen] = useState(false);
  const [editingItem, setEditingItem] = useState<ConditionItem | null>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [formData, setFormData] = useState({
    family_member_id: '', name: '', icd10_code: '', diagnosed_date: new Date().toISOString().slice(0, 10),
    status: 'active', notes: '',
  });

  useEffect(() => { void loadData(); }, []);

  const loadData = async () => {
    try {
      const [conditionResponse, memberResponse] = await Promise.all([api.getConditions(), api.getFamilyMembers()]);
      setItems(conditionResponse.items || []);
      setMembers(memberResponse || []);
    } catch (error) {
      toast.error('Could not load condition records or family profiles');
    } finally {
      setLoading(false);
    }
  };

  const resetForm = () => setFormData({
    family_member_id: members[0] ? String(members[0].id) : '', name: '', icd10_code: '',
    diagnosed_date: new Date().toISOString().slice(0, 10), status: 'active', notes: '',
  });

  const openNew = () => {
    setEditingItem(null);
    resetForm();
    setModalOpen(true);
  };

  const handleEdit = (item: ConditionItem) => {
    setEditingItem(item);
    setFormData({
      family_member_id: String(item.family_member_id), name: item.name, icd10_code: item.icd10_code || '',
      diagnosed_date: item.diagnosed_date?.slice(0, 10) || '', status: item.status, notes: item.notes || '',
    });
    setModalOpen(true);
  };

  const handleSubmit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!formData.family_member_id) { toast.error('Select whose record this is for'); return; }
    if (!formData.name.trim()) { toast.error('Enter a condition name'); return; }
    const payload = {
      family_member_id: Number(formData.family_member_id), name: formData.name.trim(),
      icd10_code: formData.icd10_code.trim() || null,
      diagnosed_date: formData.diagnosed_date || null,
      status: formData.status, notes: formData.notes.trim() || null,
    };
    try {
      setSaving(true);
      if (editingItem) {
        const { family_member_id: _unused, ...updatePayload } = payload;
        await api.updateCondition(editingItem.id, updatePayload);
        toast.success('Condition updated');
      } else {
        await api.createCondition(payload);
        toast.success('Condition added');
      }
      setModalOpen(false);
      setEditingItem(null);
      await loadData();
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Could not save condition');
    } finally { setSaving(false); }
  };

  const handleDelete = async (id: number) => {
    if (!window.confirm('Delete this condition record?')) return;
    try { await api.deleteCondition(id); toast.success('Condition deleted'); await loadData(); }
    catch (error: any) { toast.error(error.response?.data?.detail || 'Could not delete condition'); }
  };

  const filteredItems = useMemo(() => items.filter((item) => {
    const q = searchQuery.trim().toLowerCase();
    return (!q || item.name.toLowerCase().includes(q) || (item.icd10_code || '').toLowerCase().includes(q))
      && (!statusFilter || item.status === statusFilter);
  }), [items, searchQuery, statusFilter]);

  const memberName = (id: number) => members.find((member) => member.id === id)?.name || `Family member ${id}`;

  if (loading) return <div className="space-y-6"><h1 className="text-2xl font-bold text-secondary-900">Medical conditions</h1><Card className="animate-pulse"><CardContent className="h-56" /></Card></div>;

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div><h1 className="text-2xl font-bold text-secondary-900">Medical conditions</h1><p className="text-secondary-600">Maintain condition records for a selected family profile.</p></div>
        <Button onClick={openNew} leftIcon={<Plus className="h-4 w-4" />} disabled={members.length === 0}>Add condition</Button>
      </div>
      {members.length === 0 && <div className="rounded-lg border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">Create a family profile before adding medical records.</div>}
      <Card><CardContent className="flex flex-col gap-3 p-4 sm:flex-row">
        <div className="relative flex-1"><Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-secondary-400" /><Input className="pl-10" placeholder="Search conditions or ICD-10 codes..." value={searchQuery} onChange={(e) => setSearchQuery(e.target.value)} /></div>
        <Select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} options={[{ value: '', label: 'All statuses' }, ...statusOptions]} />
      </CardContent></Card>
      <Card><CardContent className="p-0">
        {filteredItems.length === 0 ? <div className="py-16 text-center"><Stethoscope className="mx-auto mb-3 h-12 w-12 text-secondary-300" /><p className="font-medium text-secondary-900">No condition records found</p><p className="mt-1 text-sm text-secondary-600">Add a condition record or adjust your filters.</p></div> :
          <div className="divide-y divide-secondary-100">{filteredItems.map((item) => <div key={item.id} className="flex flex-col justify-between gap-3 p-5 sm:flex-row sm:items-center">
            <div className="min-w-0"><div className="flex flex-wrap items-center gap-2"><h2 className="font-semibold text-secondary-900">{item.name}</h2><Badge variant={item.status === 'active' ? 'danger' : item.status === 'chronic' ? 'warning' : 'secondary'}>{item.status.replace('_', ' ')}</Badge></div>
              <p className="mt-1 text-sm text-secondary-600">For {memberName(item.family_member_id)}{item.icd10_code ? ` · ICD-10 ${item.icd10_code}` : ''}</p>
              {item.diagnosed_date && <p className="text-sm text-secondary-500">Diagnosed: {item.diagnosed_date.slice(0, 10)}</p>}
              {item.notes && <p className="mt-1 break-words text-sm text-secondary-500">{item.notes}</p>}
            </div>
            <div className="flex shrink-0 gap-2 self-end sm:self-center"><Button size="sm" variant="ghost" onClick={() => handleEdit(item)} aria-label="Edit condition"><Edit2 className="h-4 w-4" /></Button><Button size="sm" variant="ghost" className="text-danger-600" onClick={() => handleDelete(item.id)} aria-label="Delete condition"><Trash2 className="h-4 w-4" /></Button></div>
          </div>)}</div>}
      </CardContent></Card>
      <p className="text-sm text-secondary-500">HealthSphere stores the details you enter. It does not diagnose conditions or replace medical advice.</p>
      <Modal isOpen={modalOpen} onClose={() => { setModalOpen(false); setEditingItem(null); }} title={editingItem ? 'Edit condition' : 'Add condition'} size="lg">
        <form onSubmit={handleSubmit} className="space-y-4">
          <Select label="Family profile" value={formData.family_member_id} onChange={(e) => setFormData((current) => ({ ...current, family_member_id: e.target.value }))} options={members.map((member) => ({ value: String(member.id), label: `${member.name} (${member.family_relationship})` }))} required />
          <Input label="Condition name" value={formData.name} onChange={(e) => setFormData((current) => ({ ...current, name: e.target.value }))} required />
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2"><Input label="ICD-10 code (optional)" value={formData.icd10_code} onChange={(e) => setFormData((current) => ({ ...current, icd10_code: e.target.value }))} /><Input label="Diagnosed date" type="date" value={formData.diagnosed_date} onChange={(e) => setFormData((current) => ({ ...current, diagnosed_date: e.target.value }))} /><Select label="Status" value={formData.status} onChange={(e) => setFormData((current) => ({ ...current, status: e.target.value }))} options={statusOptions} /></div>
          <Textarea label="Notes (optional)" rows={3} value={formData.notes} onChange={(e) => setFormData((current) => ({ ...current, notes: e.target.value }))} />
          <div className="flex justify-end gap-3 border-t border-secondary-100 pt-4"><Button type="button" variant="outline" disabled={saving} onClick={() => setModalOpen(false)}>Cancel</Button><Button type="submit" loading={saving} disabled={saving}>{editingItem ? 'Save changes' : 'Add condition'}</Button></div>
        </form>
      </Modal>
    </div>
  );
}
