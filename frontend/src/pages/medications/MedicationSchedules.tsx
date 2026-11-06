import React, { useEffect, useMemo, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { Clock, Plus, Search, Edit2, Trash2, Pill, Bell } from 'lucide-react';
import { api } from '../../services/api';
import { Card, CardContent, Button, Input, Modal, Select, Textarea, Badge } from '../../components/ui';
import { toast } from 'react-hot-toast';
import { formatTime } from '../../utils';

interface MedicationOption { id: number; name: string; dosage: string }
interface ScheduleItem {
  id: number;
  medication_id: number;
  medication_name: string;
  medication_dosage: string;
  time_of_day: string;
  days_of_week: number[];
  reminder_enabled: boolean;
  reminder_minutes_before: number;
  notes?: string | null;
}
interface ScheduleForm {
  medication_id: string;
  time_of_day: string;
  days_of_week: number[];
  reminder_enabled: boolean;
  reminder_minutes_before: number;
  notes: string;
}

// The API stores weekdays as Monday=0 through Sunday=6.
const dayNames = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
const fullDayNames = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
const emptyForm = (medicationId = ''): ScheduleForm => ({
  medication_id: medicationId,
  time_of_day: '08:00',
  days_of_week: [0, 1, 2, 3, 4],
  reminder_enabled: true,
  reminder_minutes_before: 0,
  notes: '',
});

export function MedicationSchedules() {
  const [searchParams] = useSearchParams();
  const medFilter = searchParams.get('med') || '';
  const [items, setItems] = useState<ScheduleItem[]>([]);
  const [medications, setMedications] = useState<MedicationOption[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [modalOpen, setModalOpen] = useState(false);
  const [editingItem, setEditingItem] = useState<ScheduleItem | null>(null);
  const [formData, setFormData] = useState<ScheduleForm>(() => emptyForm(medFilter));
  const [searchQuery, setSearchQuery] = useState('');

  useEffect(() => { void loadData(); }, [medFilter]);

  const loadData = async () => {
    setLoading(true);
    try {
      const medsResponse = await api.getMedications({ include_inactive: false });
      const meds: MedicationOption[] = medsResponse.items || [];
      setMedications(meds);
      const results = await Promise.allSettled(meds.map((med) => api.getMedicationSchedules(med.id)));
      const allSchedules = results.flatMap((result, index) => {
        if (result.status !== 'fulfilled') return [];
        const schedules = result.value;
        return schedules.map((schedule: any) => ({
          ...schedule,
          medication_name: meds[index].name,
          medication_dosage: meds[index].dosage,
        }));
      });
      setItems(allSchedules);
    } catch (error) {
      toast.error('Failed to load medication schedules');
    } finally {
      setLoading(false);
    }
  };

  const resetForm = () => setFormData(emptyForm(medFilter));

  const handleSubmit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!editingItem && !formData.medication_id) {
      toast.error('Select a medication');
      return;
    }
    if (formData.days_of_week.length === 0) {
      toast.error('Choose at least one day');
      return;
    }

    const payload = {
      time_of_day: formData.time_of_day,
      days_of_week: formData.days_of_week,
      reminder_enabled: formData.reminder_enabled,
      reminder_minutes_before: formData.reminder_enabled ? formData.reminder_minutes_before : 0,
      notes: formData.notes.trim() || null,
    };

    try {
      setSaving(true);
      if (editingItem) {
        await api.updateMedicationSchedule(editingItem.id, payload);
        toast.success('Schedule updated');
      } else {
        await api.createMedicationSchedule(Number(formData.medication_id), payload);
        toast.success('Schedule added');
      }
      setModalOpen(false);
      setEditingItem(null);
      resetForm();
      await loadData();
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Failed to save schedule');
    } finally {
      setSaving(false);
    }
  };

  const handleEdit = (item: ScheduleItem) => {
    setEditingItem(item);
    setFormData({
      medication_id: String(item.medication_id),
      time_of_day: item.time_of_day,
      days_of_week: [...item.days_of_week],
      reminder_enabled: item.reminder_enabled,
      reminder_minutes_before: item.reminder_minutes_before || 0,
      notes: item.notes || '',
    });
    setModalOpen(true);
  };

  const handleDelete = async (id: number) => {
    if (!window.confirm('Delete this medication schedule?')) return;
    try {
      await api.deleteMedicationSchedule(id);
      toast.success('Schedule deleted');
      await loadData();
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Failed to delete schedule');
    }
  };

  const openAddModal = () => {
    setEditingItem(null);
    resetForm();
    setModalOpen(true);
  };

  const filteredItems = useMemo(() => items
    .filter((item) => !medFilter || String(item.medication_id) === medFilter)
    .filter((item) => item.medication_name.toLowerCase().includes(searchQuery.trim().toLowerCase()))
    .sort((a, b) => a.time_of_day.localeCompare(b.time_of_day)), [items, medFilter, searchQuery]);

  const toggleDay = (day: number) => setFormData((current) => ({
    ...current,
    days_of_week: current.days_of_week.includes(day)
      ? current.days_of_week.filter((value) => value !== day)
      : [...current.days_of_week, day].sort((a, b) => a - b),
  }));

  if (loading) return <div className="space-y-6"><h1 className="text-2xl font-bold text-secondary-900">Medication schedules</h1><Card className="animate-pulse"><CardContent className="h-64" /></Card></div>;

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div><h1 className="text-2xl font-bold text-secondary-900">Medication schedules</h1><p className="text-secondary-600">Record the days and times shown on the current prescription ({filteredItems.length} schedules)</p></div>
        <Button onClick={openAddModal} leftIcon={<Plus className="h-4 w-4" />} disabled={medications.length === 0}>Add schedule</Button>
      </div>

      <Card><CardContent className="p-4"><div className="relative"><Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-secondary-400" /><Input placeholder="Search medication schedules..." value={searchQuery} onChange={(event) => setSearchQuery(event.target.value)} className="pl-10" /></div></CardContent></Card>

      {medications.length === 0 ? (
        <Card><CardContent className="p-10 text-center"><Pill className="mx-auto mb-3 h-12 w-12 text-secondary-300" /><p className="mb-3 text-secondary-700">Add an active medication record before creating a schedule.</p><Link to="/medications/list"><Button>Add medication</Button></Link></CardContent></Card>
      ) : filteredItems.length === 0 ? (
        <Card><CardContent className="p-10 text-center"><Clock className="mx-auto mb-3 h-12 w-12 text-secondary-300" /><p className="mb-3 text-secondary-700">No schedules recorded yet.</p><Button onClick={openAddModal}>Add first schedule</Button></CardContent></Card>
      ) : (
        <Card><CardContent className="divide-y divide-secondary-200 p-0">{filteredItems.map((item) => (
          <div key={item.id} className="flex flex-col gap-4 p-5 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex min-w-0 items-start gap-4"><div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-green-100"><Pill className="h-5 w-5 text-green-600" /></div><div className="min-w-0"><div className="flex flex-wrap items-center gap-2"><h2 className="font-semibold text-secondary-900">{item.medication_name}</h2><Badge variant={item.reminder_enabled ? 'success' : 'secondary'}>{item.reminder_enabled ? 'Reminder enabled' : 'Reminder off'}</Badge></div><p className="text-sm text-secondary-500">{item.medication_dosage} · {formatTime(item.time_of_day)}</p><div className="mt-2 flex flex-wrap gap-2">{item.days_of_week.map((day) => <Badge key={day} variant="outline">{dayNames[day]}</Badge>)}</div>{item.notes && <p className="mt-2 text-sm text-secondary-600">{item.notes}</p>}</div></div>
            <div className="flex shrink-0 items-center gap-2 self-end sm:self-center">{item.reminder_enabled && item.reminder_minutes_before > 0 && <span className="mr-2 flex items-center gap-1 text-xs text-secondary-500"><Bell className="h-3 w-3" />{item.reminder_minutes_before} min before</span>}<Button variant="ghost" size="sm" onClick={() => handleEdit(item)} aria-label="Edit schedule"><Edit2 className="h-4 w-4" /></Button><Button variant="ghost" size="sm" className="text-danger-600" onClick={() => handleDelete(item.id)} aria-label="Delete schedule"><Trash2 className="h-4 w-4" /></Button></div>
          </div>
        ))}</CardContent></Card>
      )}

      <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">Schedules are organisational records, not clinical instructions. Check the current prescription. Reminder settings control in-app reminder generation; delivery to a device or emergency contact is not guaranteed.</div>

      <Modal isOpen={modalOpen} onClose={() => { setModalOpen(false); setEditingItem(null); resetForm(); }} title={editingItem ? 'Edit schedule' : 'Add medication schedule'} size="lg">
        <form onSubmit={handleSubmit} className="space-y-4">
          <Select label="Medication" value={formData.medication_id} onChange={(event) => setFormData((current) => ({ ...current, medication_id: event.target.value }))} options={medications.map((med) => ({ value: String(med.id), label: `${med.name} (${med.dosage})` }))} disabled={Boolean(editingItem)} required />
          <Input label="Time of day" type="time" value={formData.time_of_day} onChange={(event) => setFormData((current) => ({ ...current, time_of_day: event.target.value }))} required />
          <div><p className="mb-2 text-sm font-medium text-secondary-700">Days of week</p><div className="flex flex-wrap gap-2">{fullDayNames.map((day, index) => <label key={day} className={`flex cursor-pointer items-center gap-2 rounded-lg border px-3 py-2 ${formData.days_of_week.includes(index) ? 'border-primary-500 bg-primary-50 text-primary-700' : 'border-secondary-200 text-secondary-700'}`}><input type="checkbox" checked={formData.days_of_week.includes(index)} onChange={() => toggleDay(index)} className="h-4 w-4 rounded border-secondary-300 text-primary-600" /><span className="text-sm">{day}</span></label>)}</div></div>
          <label className="flex items-center gap-2 text-sm text-secondary-700"><input type="checkbox" checked={formData.reminder_enabled} onChange={(event) => setFormData((current) => ({ ...current, reminder_enabled: event.target.checked }))} className="h-4 w-4 rounded border-secondary-300 text-primary-600" />Enable in-app reminder generation</label>
          {formData.reminder_enabled && <Select label="Reminder lead time" value={String(formData.reminder_minutes_before)} onChange={(event) => setFormData((current) => ({ ...current, reminder_minutes_before: Number(event.target.value) }))} options={[{ value: '0', label: 'At scheduled time' }, { value: '5', label: '5 minutes before' }, { value: '10', label: '10 minutes before' }, { value: '15', label: '15 minutes before' }, { value: '30', label: '30 minutes before' }, { value: '60', label: '1 hour before' }]} />}
          <Textarea label="Notes (optional)" rows={3} value={formData.notes} onChange={(event) => setFormData((current) => ({ ...current, notes: event.target.value }))} placeholder="Additional notes from the prescription" />
          <div className="flex justify-end gap-3 border-t border-secondary-100 pt-4"><Button type="button" variant="outline" disabled={saving} onClick={() => { setModalOpen(false); setEditingItem(null); resetForm(); }}>Cancel</Button><Button type="submit" loading={saving} disabled={saving}>{editingItem ? 'Save changes' : 'Add schedule'}</Button></div>
        </form>
      </Modal>
    </div>
  );
}
