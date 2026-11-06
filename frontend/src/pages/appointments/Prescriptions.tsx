import React, { useEffect, useMemo, useState } from 'react';
import { Pill, Plus, Search, Edit2, Trash2 } from 'lucide-react';
import { api } from '../../services/api';
import { Card, CardContent, Button, Input, Select, Modal, Textarea, Badge } from '../../components/ui';
import { toast } from 'react-hot-toast';

interface FamilyMember {
  id: number;
  name: string;
  family_relationship: string;
}

interface Prescription {
  id: number;
  family_member_id: number;
  medication_name: string;
  dosage: string;
  frequency: string;
  duration_days: number;
  quantity: number;
  refills: number;
  refills_remaining: number;
  prescribing_provider: string;
  pharmacy?: string | null;
  instructions?: string | null;
  status: 'active' | 'completed' | 'cancelled';
  prescribed_date: string;
}

type PrescriptionForm = {
  family_member_id: string;
  medication_name: string;
  dosage: string;
  frequency: string;
  duration_days: string;
  quantity: string;
  refills: string;
  refills_remaining: string;
  prescribing_provider: string;
  pharmacy: string;
  instructions: string;
  status: Prescription['status'];
};

const blankForm = (memberId = ''): PrescriptionForm => ({
  family_member_id: memberId,
  medication_name: '',
  dosage: '',
  frequency: '',
  duration_days: '7',
  quantity: '7',
  refills: '0',
  refills_remaining: '0',
  prescribing_provider: '',
  pharmacy: '',
  instructions: '',
  status: 'active',
});

const statuses = [
  { value: '', label: 'All statuses' },
  { value: 'active', label: 'Active' },
  { value: 'completed', label: 'Completed' },
  { value: 'cancelled', label: 'Cancelled' },
];

export function Prescriptions() {
  const [prescriptions, setPrescriptions] = useState<Prescription[]>([]);
  const [members, setMembers] = useState<FamilyMember[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<Prescription | null>(null);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [form, setForm] = useState<PrescriptionForm>(blankForm());

  useEffect(() => { void loadData(); }, []);

  const loadData = async () => {
    setLoading(true);
    try {
      const [rxResponse, familyResponse] = await Promise.all([
        api.getPrescriptions({ include_inactive: true, page: 1, per_page: 100 }),
        api.getFamilyMembers(),
      ]);
      setPrescriptions(Array.isArray(rxResponse) ? rxResponse : (rxResponse?.items || []));
      setMembers(Array.isArray(familyResponse) ? familyResponse : []);
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Could not load prescriptions');
    } finally {
      setLoading(false);
    }
  };

  const filtered = useMemo(() => prescriptions.filter((rx) => {
    const q = search.trim().toLowerCase();
    const matchesSearch = !q || [rx.medication_name, rx.prescribing_provider, rx.pharmacy || '']
      .some((value) => value.toLowerCase().includes(q));
    return matchesSearch && (!statusFilter || rx.status === statusFilter);
  }), [prescriptions, search, statusFilter]);

  const memberName = (id: number) => members.find((member) => member.id === id)?.name || `Family profile ${id}`;

  const openNew = () => {
    setEditing(null);
    setForm(blankForm(members.length === 1 ? String(members[0].id) : ''));
    setModalOpen(true);
  };

  const openEdit = (rx: Prescription) => {
    setEditing(rx);
    setForm({
      family_member_id: String(rx.family_member_id),
      medication_name: rx.medication_name,
      dosage: rx.dosage,
      frequency: rx.frequency,
      duration_days: String(rx.duration_days),
      quantity: String(rx.quantity),
      refills: String(rx.refills),
      refills_remaining: String(rx.refills_remaining),
      prescribing_provider: rx.prescribing_provider,
      pharmacy: rx.pharmacy || '',
      instructions: rx.instructions || '',
      status: rx.status,
    });
    setModalOpen(true);
  };

  const save = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!editing && !form.family_member_id) {
      toast.error('Select the family profile for this prescription');
      return;
    }
    if (!form.medication_name.trim() || !form.dosage.trim() || !form.frequency.trim() || !form.prescribing_provider.trim()) {
      toast.error('Complete the medication, dosage, frequency and prescriber fields');
      return;
    }
    const refills = Math.max(0, Number(form.refills));
    const remaining = Math.max(0, Number(form.refills_remaining));
    if (remaining > refills) {
      toast.error('Remaining refills cannot exceed total refills');
      return;
    }

    const payload = {
      medication_name: form.medication_name.trim(),
      dosage: form.dosage.trim(),
      frequency: form.frequency.trim(),
      duration_days: Number(form.duration_days),
      quantity: Number(form.quantity),
      refills,
      refills_remaining: remaining,
      prescribing_provider: form.prescribing_provider.trim(),
      pharmacy: form.pharmacy.trim() || null,
      instructions: form.instructions.trim() || null,
      status: form.status,
    };

    setSaving(true);
    try {
      if (editing) {
        await api.updatePrescription(editing.id, payload);
        toast.success('Prescription updated');
      } else {
        await api.createPrescription({ ...payload, family_member_id: Number(form.family_member_id) });
        toast.success('Prescription added');
      }
      setModalOpen(false);
      setEditing(null);
      await loadData();
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Could not save prescription');
    } finally {
      setSaving(false);
    }
  };

  const remove = async (id: number) => {
    if (!window.confirm('Delete this prescription record?')) return;
    try {
      await api.deletePrescription(id);
      toast.success('Prescription deleted');
      await loadData();
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Could not delete prescription');
    }
  };

  if (loading) {
    return <div className="space-y-6"><h1 className="text-2xl font-bold text-secondary-900">Prescriptions</h1><Card className="animate-pulse"><CardContent className="h-56" /></Card></div>;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-secondary-900">Prescriptions</h1>
          <p className="text-secondary-600">Keep the prescription details provided by your healthcare professional in one place.</p>
        </div>
        <Button onClick={openNew} leftIcon={<Plus className="h-4 w-4" />} disabled={!members.length}>Add prescription</Button>
      </div>
      {!members.length && <p className="rounded-lg border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">Create a family profile before adding prescriptions.</p>}
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
        <Card><CardContent className="p-4"><p className="text-sm text-secondary-600">Total records</p><p className="text-2xl font-semibold">{prescriptions.length}</p></CardContent></Card>
        <Card><CardContent className="p-4"><p className="text-sm text-secondary-600">Active</p><p className="text-2xl font-semibold">{prescriptions.filter((rx) => rx.status === 'active').length}</p></CardContent></Card>
        <Card><CardContent className="p-4"><p className="text-sm text-secondary-600">Completed / cancelled</p><p className="text-2xl font-semibold">{prescriptions.filter((rx) => rx.status !== 'active').length}</p></CardContent></Card>
      </div>
      <Card><CardContent className="flex flex-col gap-3 p-4 sm:flex-row">
        <div className="relative flex-1"><Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-secondary-400" /><Input className="pl-10" placeholder="Search medication or prescriber..." value={search} onChange={(event) => setSearch(event.target.value)} /></div>
        <Select value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)} options={statuses} />
      </CardContent></Card>
      <Card><CardContent className="p-0">
        {!filtered.length ? <div className="py-16 text-center"><Pill className="mx-auto mb-3 h-12 w-12 text-secondary-300" /><p className="font-medium text-secondary-900">No prescription records found</p><p className="mt-1 text-sm text-secondary-600">Add a record or adjust your filters.</p></div> :
          <div className="divide-y divide-secondary-100">{filtered.map((rx) => <div key={rx.id} className="flex flex-col justify-between gap-3 p-5 sm:flex-row sm:items-start">
            <div className="min-w-0"><div className="flex flex-wrap items-center gap-2"><h2 className="font-semibold text-secondary-900">{rx.medication_name}</h2><Badge variant={rx.status === 'active' ? 'success' : rx.status === 'completed' ? 'primary' : 'secondary'}>{rx.status}</Badge></div>
              <p className="mt-1 text-sm text-secondary-600">{rx.dosage} · {rx.frequency} · {rx.duration_days} days · {memberName(rx.family_member_id)}</p>
              <p className="text-sm text-secondary-500">Quantity: {rx.quantity} · Refills remaining: {rx.refills_remaining} of {rx.refills}</p>
              <p className="text-sm text-secondary-500">Prescribed by {rx.prescribing_provider}{rx.pharmacy ? ` · ${rx.pharmacy}` : ''}</p>
              {rx.instructions && <p className="mt-1 whitespace-pre-wrap text-sm text-secondary-600">{rx.instructions}</p>}
              <p className="mt-1 text-xs text-secondary-400">Recorded {new Date(rx.prescribed_date).toLocaleDateString()}</p>
            </div>
            <div className="flex shrink-0 gap-2 self-end sm:self-start"><Button size="sm" variant="ghost" onClick={() => openEdit(rx)} aria-label="Edit prescription"><Edit2 className="h-4 w-4" /></Button><Button size="sm" variant="ghost" className="text-danger-600" onClick={() => void remove(rx.id)} aria-label="Delete prescription"><Trash2 className="h-4 w-4" /></Button></div>
          </div>)}</div>}
      </CardContent></Card>
      <p className="text-sm text-secondary-500">Prescription records are for organisation only. HealthSphere does not issue prescriptions, verify treatment or request refills from pharmacies.</p>
      <Modal isOpen={modalOpen} onClose={() => { setModalOpen(false); setEditing(null); }} title={editing ? 'Edit prescription record' : 'Add prescription record'} size="lg">
        <form onSubmit={save} className="space-y-4">
          {editing ? <div className="rounded-lg bg-secondary-50 p-3 text-sm text-secondary-700">Family profile: {memberName(editing.family_member_id)}</div> : <Select label="Family profile" value={form.family_member_id} onChange={(event) => setForm((current) => ({ ...current, family_member_id: event.target.value }))} options={members.map((member) => ({ value: String(member.id), label: `${member.name} (${member.family_relationship})` }))} required />}
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <Input label="Medication name" value={form.medication_name} onChange={(event) => setForm((current) => ({ ...current, medication_name: event.target.value }))} required />
            <Input label="Dosage" placeholder="e.g. 500 mg" value={form.dosage} onChange={(event) => setForm((current) => ({ ...current, dosage: event.target.value }))} required />
            <Input label="Frequency" placeholder="e.g. Twice daily" value={form.frequency} onChange={(event) => setForm((current) => ({ ...current, frequency: event.target.value }))} required />
            <Input label="Duration (days)" type="number" min="1" value={form.duration_days} onChange={(event) => setForm((current) => ({ ...current, duration_days: event.target.value }))} required />
            <Input label="Quantity" type="number" min="1" value={form.quantity} onChange={(event) => setForm((current) => ({ ...current, quantity: event.target.value }))} required />
            <Input label="Total refills" type="number" min="0" value={form.refills} onChange={(event) => setForm((current) => ({ ...current, refills: event.target.value, refills_remaining: Math.min(Number(current.refills_remaining), Number(event.target.value)).toString() }))} required />
            <Input label="Refills remaining" type="number" min="0" max={form.refills} value={form.refills_remaining} onChange={(event) => setForm((current) => ({ ...current, refills_remaining: event.target.value }))} required />
            <Input label="Prescribing professional" value={form.prescribing_provider} onChange={(event) => setForm((current) => ({ ...current, prescribing_provider: event.target.value }))} required />
            <Input label="Pharmacy (optional)" value={form.pharmacy} onChange={(event) => setForm((current) => ({ ...current, pharmacy: event.target.value }))} />
            {editing && <Select label="Status" value={form.status} onChange={(event) => setForm((current) => ({ ...current, status: event.target.value as Prescription['status'] }))} options={statuses.filter((option) => option.value)} />}
          </div>
          <Textarea label="Instructions (optional)" rows={3} value={form.instructions} onChange={(event) => setForm((current) => ({ ...current, instructions: event.target.value }))} />
          <div className="flex justify-end gap-3 border-t border-secondary-100 pt-4"><Button type="button" variant="outline" disabled={saving} onClick={() => setModalOpen(false)}>Cancel</Button><Button type="submit" loading={saving} disabled={saving}>{editing ? 'Save changes' : 'Add prescription'}</Button></div>
        </form>
      </Modal>
    </div>
  );
}
