import React, { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { Pill, Plus, Search, Edit2, Trash2, Clock, Package } from 'lucide-react';
import { api } from '../../services/api';
import { Card, CardContent, Badge, Button, Input, Modal, Select, Textarea } from '../../components/ui';
import { toast } from 'react-hot-toast';

interface MedicationItem {
  id: number | string;
  name: string;
  generic_name?: string | null;
  dosage: string;
  frequency: string;
  route: string;
  start_date: string;
  end_date?: string | null;
  prescribing_doctor?: string | null;
  pharmacy?: string | null;
  prescription_number?: string | null;
  indication?: string | null;
  instructions?: string | null;
  status: string;
  is_active: boolean;
  quantity?: number | null;
  refills_remaining?: number | null;
}

interface MedicationForm {
  name: string;
  generic_name: string;
  dosage: string;
  route: string;
  frequency: string;
  start_date: string;
  end_date: string;
  prescribing_doctor: string;
  pharmacy: string;
  prescription_number: string;
  indication: string;
  instructions: string;
  quantity: string;
  refills_remaining: string;
  is_active: boolean;
}

const routes = [
  'oral', 'topical', 'injection', 'inhalation', 'sublingual', 'rectal', 'transdermal', 'other',
];

const emptyForm = (): MedicationForm => ({
  name: '',
  generic_name: '',
  dosage: '',
  route: 'oral',
  frequency: '',
  start_date: new Date().toISOString().slice(0, 10),
  end_date: '',
  prescribing_doctor: '',
  pharmacy: '',
  prescription_number: '',
  indication: '',
  instructions: '',
  quantity: '',
  refills_remaining: '',
  is_active: true,
});

const nullableInteger = (value: string) => value.trim() === '' ? null : Number.parseInt(value, 10);

export function MedicationList() {
  const [items, setItems] = useState<MedicationItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [modalOpen, setModalOpen] = useState(false);
  const [editingItem, setEditingItem] = useState<MedicationItem | null>(null);
  const [formData, setFormData] = useState<MedicationForm>(emptyForm);
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState('active');

  useEffect(() => {
    void loadMedications();
  }, []);

  const loadMedications = async () => {
    try {
      const response = await api.getMedications({ include_inactive: true });
      setItems(response.items || []);
    } catch (error) {
      toast.error('Failed to load medications');
    } finally {
      setLoading(false);
    }
  };

  const resetForm = () => setFormData(emptyForm());

  const handleOpenModal = () => {
    setEditingItem(null);
    resetForm();
    setModalOpen(true);
  };

  const handleEdit = (item: MedicationItem) => {
    setEditingItem(item);
    setFormData({
      name: item.name || '',
      generic_name: item.generic_name || '',
      dosage: item.dosage || '',
      route: item.route || 'oral',
      frequency: item.frequency || '',
      start_date: item.start_date?.slice(0, 10) || new Date().toISOString().slice(0, 10),
      end_date: item.end_date?.slice(0, 10) || '',
      prescribing_doctor: item.prescribing_doctor || '',
      pharmacy: item.pharmacy || '',
      prescription_number: item.prescription_number || '',
      indication: item.indication || '',
      instructions: item.instructions || '',
      quantity: item.quantity === null || item.quantity === undefined ? '' : String(item.quantity),
      refills_remaining: item.refills_remaining === null || item.refills_remaining === undefined ? '' : String(item.refills_remaining),
      is_active: item.is_active,
    });
    setModalOpen(true);
  };

  const handleSubmit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!formData.name.trim() || !formData.dosage.trim() || !formData.frequency.trim()) {
      toast.error('Name, dosage, and frequency are required');
      return;
    }
    if (!/^\d+(?:\.\d+)?\s*[a-zA-Zµμ]+$/.test(formData.dosage.trim())) {
      toast.error('Enter dosage with a unit, for example 10mg or 0.5ml');
      return;
    }

    const payload = {
      name: formData.name.trim(),
      generic_name: formData.generic_name.trim() || null,
      dosage: formData.dosage.trim(),
      route: formData.route,
      frequency: formData.frequency.trim(),
      start_date: formData.start_date,
      end_date: formData.end_date || null,
      prescribing_doctor: formData.prescribing_doctor.trim() || null,
      pharmacy: formData.pharmacy.trim() || null,
      prescription_number: formData.prescription_number.trim() || null,
      indication: formData.indication.trim() || null,
      instructions: formData.instructions.trim() || null,
      quantity: nullableInteger(formData.quantity),
      refills_remaining: nullableInteger(formData.refills_remaining),
      status: formData.is_active ? 'active' : 'discontinued',
      is_active: formData.is_active,
    };

    try {
      setSaving(true);
      if (editingItem) {
        await api.updateMedication(Number(editingItem.id), payload);
        toast.success('Medication updated');
      } else {
        await api.createMedication(payload);
        toast.success('Medication added');
      }
      setModalOpen(false);
      setEditingItem(null);
      resetForm();
      await loadMedications();
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Failed to save medication');
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (id: number | string) => {
    if (!window.confirm('Remove this medication from the active list?')) return;
    try {
      await api.deleteMedication(Number(id));
      toast.success('Medication removed');
      await loadMedications();
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Failed to remove medication');
    }
  };

  const filteredItems = useMemo(() => items.filter((item) => {
    const query = searchQuery.trim().toLowerCase();
    const matchesSearch = !query || item.name.toLowerCase().includes(query) || (item.generic_name || '').toLowerCase().includes(query);
    const matchesStatus = !statusFilter || (statusFilter === 'active' ? item.is_active : !item.is_active);
    return matchesSearch && matchesStatus;
  }), [items, searchQuery, statusFilter]);

  if (loading) {
    return <div className="space-y-6"><h1 className="text-2xl font-bold text-secondary-900">Medications</h1><Card className="animate-pulse"><CardContent className="h-64" /></Card></div>;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-secondary-900">Medications</h1>
          <p className="text-secondary-600">Manage medication records ({filteredItems.length} shown)</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link to="/medications/stock"><Button variant="outline" leftIcon={<Package className="h-4 w-4" />}>Medication stock</Button></Link>
          <Button leftIcon={<Plus className="h-4 w-4" />} onClick={handleOpenModal}>Add Medication</Button>
        </div>
      </div>

      <Card>
        <CardContent className="flex flex-col gap-4 p-4 sm:flex-row">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-secondary-400" />
            <Input placeholder="Search medications..." value={searchQuery} onChange={(event) => setSearchQuery(event.target.value)} className="pl-10" />
          </div>
          <Select value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)} options={[
            { value: 'active', label: 'Active' }, { value: 'inactive', label: 'Inactive' }, { value: '', label: 'All statuses' },
          ]} />
        </CardContent>
      </Card>

      <Card>
        <CardContent className="p-0">
          {filteredItems.length === 0 ? (
            <div className="py-16 text-center">
              <Pill className="mx-auto mb-4 h-16 w-16 text-secondary-300" />
              <h2 className="mb-2 text-lg font-medium text-secondary-900">{searchQuery || statusFilter ? 'No matching medications' : 'No medications yet'}</h2>
              <p className="mb-4 text-secondary-600">{searchQuery || statusFilter ? 'Try adjusting your filters.' : 'Add a medication record to get started.'}</p>
              {!searchQuery && statusFilter !== 'inactive' && <Button leftIcon={<Plus className="h-4 w-4" />} onClick={handleOpenModal}>Add Medication</Button>}
            </div>
          ) : (
            <div className="divide-y divide-secondary-200">
              {filteredItems.map((item) => (
                <div key={item.id} className="flex flex-col justify-between gap-4 p-5 sm:flex-row sm:items-center">
                  <div className="flex min-w-0 items-start gap-4">
                    <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-blue-100"><Pill className="h-6 w-6 text-blue-600" /></div>
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <h2 className="font-semibold text-secondary-900">{item.name}</h2>
                        {item.generic_name && <span className="text-sm text-secondary-500">({item.generic_name})</span>}
                        <Badge variant={item.is_active ? 'success' : 'secondary'}>{item.is_active ? 'Active' : 'Inactive'}</Badge>
                      </div>
                      <p className="mt-1 text-sm text-secondary-600">{item.dosage} · {item.route} · {item.frequency}</p>
                      <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-sm text-secondary-500">
                        {item.prescribing_doctor && <span>Prescriber: {item.prescribing_doctor}</span>}
                        {item.pharmacy && <span>Pharmacy: {item.pharmacy}</span>}
                        {item.quantity !== null && item.quantity !== undefined && <span>Recorded stock: {item.quantity}</span>}
                        {item.refills_remaining !== null && item.refills_remaining !== undefined && <span>{item.refills_remaining} refills remaining</span>}
                      </div>
                      {item.instructions && <p className="mt-2 break-words text-sm text-secondary-500">{item.instructions}</p>}
                    </div>
                  </div>
                  <div className="flex shrink-0 items-center gap-2 self-end sm:self-center">
                    <Link to={`/medications/schedules?med=${item.id}`}><Button variant="ghost" size="sm" className="p-2" aria-label="View schedules"><Clock className="h-4 w-4" /></Button></Link>
                    <Button variant="ghost" size="sm" className="p-2" onClick={() => handleEdit(item)} aria-label="Edit medication"><Edit2 className="h-4 w-4" /></Button>
                    <Button variant="ghost" size="sm" className="p-2 text-danger-600 hover:bg-danger-50" onClick={() => handleDelete(item.id)} aria-label="Remove medication"><Trash2 className="h-4 w-4" /></Button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
        HealthSphere stores the medication details you enter. It does not verify prescriptions, recommend doses, or check drug interactions. Follow the current instructions from your clinician or pharmacist.
      </div>

      <Modal isOpen={modalOpen} onClose={() => { setModalOpen(false); setEditingItem(null); resetForm(); }} title={editingItem ? 'Edit medication record' : 'Add medication record'} size="lg">
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <Input label="Medication name" placeholder="e.g. Metformin" value={formData.name} onChange={(event) => setFormData((current) => ({ ...current, name: event.target.value }))} required />
            <Input label="Generic name (optional)" value={formData.generic_name} onChange={(event) => setFormData((current) => ({ ...current, generic_name: event.target.value }))} />
            <Input label="Dosage (include unit)" placeholder="e.g. 500mg or 5ml" value={formData.dosage} onChange={(event) => setFormData((current) => ({ ...current, dosage: event.target.value }))} required />
            <Select label="Route" value={formData.route} onChange={(event) => setFormData((current) => ({ ...current, route: event.target.value }))} options={routes.map((route) => ({ value: route, label: route.charAt(0).toUpperCase() + route.slice(1) }))} />
            <Input label="Frequency" placeholder="e.g. Twice daily" value={formData.frequency} onChange={(event) => setFormData((current) => ({ ...current, frequency: event.target.value }))} required />
            <Input label="Start date" type="date" value={formData.start_date} onChange={(event) => setFormData((current) => ({ ...current, start_date: event.target.value }))} required />
            <Input label="End date (optional)" type="date" value={formData.end_date} onChange={(event) => setFormData((current) => ({ ...current, end_date: event.target.value }))} />
            <Input label="Prescriber (optional)" value={formData.prescribing_doctor} onChange={(event) => setFormData((current) => ({ ...current, prescribing_doctor: event.target.value }))} />
            <Input label="Pharmacy (optional)" value={formData.pharmacy} onChange={(event) => setFormData((current) => ({ ...current, pharmacy: event.target.value }))} />
            <Input label="Prescription number (optional)" value={formData.prescription_number} onChange={(event) => setFormData((current) => ({ ...current, prescription_number: event.target.value }))} />
            <Input label="Recorded quantity (optional)" type="number" min="0" step="1" value={formData.quantity} onChange={(event) => setFormData((current) => ({ ...current, quantity: event.target.value }))} />
            <Input label="Refills remaining (optional)" type="number" min="0" step="1" value={formData.refills_remaining} onChange={(event) => setFormData((current) => ({ ...current, refills_remaining: event.target.value }))} />
          </div>
          <Input label="Indication / reason (optional)" value={formData.indication} onChange={(event) => setFormData((current) => ({ ...current, indication: event.target.value }))} />
          <Textarea label="Instructions from prescriber (optional)" placeholder="Enter the instructions exactly as provided by your clinician or pharmacist." value={formData.instructions} onChange={(event) => setFormData((current) => ({ ...current, instructions: event.target.value }))} rows={3} />
          <label className="flex items-center gap-2 text-sm text-secondary-700">
            <input type="checkbox" checked={formData.is_active} onChange={(event) => setFormData((current) => ({ ...current, is_active: event.target.checked }))} className="h-4 w-4 rounded border-secondary-300 text-primary-600 focus:ring-primary-500" />
            Active medication record
          </label>
          <div className="flex justify-end gap-3 border-t border-secondary-100 pt-4">
            <Button type="button" variant="outline" disabled={saving} onClick={() => { setModalOpen(false); setEditingItem(null); resetForm(); }}>Cancel</Button>
            <Button type="submit" loading={saving} disabled={saving}>{editingItem ? 'Save changes' : 'Add medication'}</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
