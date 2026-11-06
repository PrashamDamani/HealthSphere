import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { Calendar, Pill, CheckCircle, XCircle, AlertTriangle, TrendingUp, Filter, Download, Plus, Clock } from 'lucide-react';
import { api } from '../../services/api';
import { Card, CardContent, CardHeader, CardTitle, Badge, Button, Input, Select, Modal, Textarea } from '../../components/ui';
import { toast } from 'react-hot-toast';
import { formatDate, formatTime, cn } from '../../utils';

interface MedicationOption { id: number; name: string; dosage: string }
interface AdherenceLog {
  id: number;
  medication_id: number;
  schedule_id?: number | null;
  scheduled_time: string;
  actual_time?: string | null;
  status: 'taken' | 'missed' | 'skipped';
  notes?: string | null;
}
interface LogForm {
  medication_id: string;
  scheduled_time: string;
  actual_time: string;
  status: 'taken' | 'missed' | 'skipped';
  notes: string;
}

const localDateTimeValue = (date: Date) => {
  const local = new Date(date.getTime() - date.getTimezoneOffset() * 60000);
  return local.toISOString().slice(0, 16);
};
const isoStart = (value: string) => value ? new Date(`${value}T00:00:00`).toISOString() : undefined;
const isoEnd = (value: string) => value ? new Date(`${value}T23:59:59.999`).toISOString() : undefined;
const csvCell = (value: unknown) => `"${String(value ?? '').replace(/"/g, '""')}"`;

export function AdherenceTracking() {
  const today = new Date().toISOString().slice(0, 10);
  const thirtyDaysAgo = new Date(Date.now() - 29 * 24 * 60 * 60 * 1000).toISOString().slice(0, 10);
  const [medications, setMedications] = useState<MedicationOption[]>([]);
  const [logs, setLogs] = useState<AdherenceLog[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [modalOpen, setModalOpen] = useState(false);
  const [dateRange, setDateRange] = useState({ start: thirtyDaysAgo, end: today });
  const [medicationFilter, setMedicationFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [form, setForm] = useState<LogForm>({
    medication_id: '',
    scheduled_time: localDateTimeValue(new Date()),
    actual_time: localDateTimeValue(new Date()),
    status: 'taken',
    notes: '',
  });

  const loadAdherenceData = useCallback(async () => {
    setLoading(true);
    try {
      const [medicationResponse, logResponse] = await Promise.all([
        api.getMedications({ include_inactive: true }),
        api.getAdherenceLogs({
          start_date: isoStart(dateRange.start),
          end_date: isoEnd(dateRange.end),
          per_page: 500,
        }),
      ]);
      setMedications(medicationResponse.items || []);
      setLogs(logResponse.items || []);
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Failed to load adherence records');
    } finally {
      setLoading(false);
    }
  }, [dateRange]);

  useEffect(() => { void loadAdherenceData(); }, [loadAdherenceData]);

  const medicationById = useMemo(() => new Map(medications.map((med) => [med.id, med])), [medications]);
  const filteredLogs = useMemo(() => logs.filter((log) =>
    (!medicationFilter || String(log.medication_id) === medicationFilter) &&
    (!statusFilter || log.status === statusFilter),
  ), [logs, medicationFilter, statusFilter]);

  const stats = useMemo(() => {
    const taken = filteredLogs.filter((log) => log.status === 'taken').length;
    const missed = filteredLogs.filter((log) => log.status === 'missed').length;
    const skipped = filteredLogs.filter((log) => log.status === 'skipped').length;
    const total = filteredLogs.length;
    return { total, taken, missed, skipped, rate: total ? Math.round((taken / total) * 100) : 0 };
  }, [filteredLogs]);

  const handleAddLog = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!form.medication_id || !form.scheduled_time) {
      toast.error('Select a medication and scheduled date/time');
      return;
    }
    try {
      setSaving(true);
      await api.logAdherence(Number(form.medication_id), {
        scheduled_time: new Date(form.scheduled_time).toISOString(),
        actual_time: form.status === 'taken' && form.actual_time ? new Date(form.actual_time).toISOString() : null,
        status: form.status,
        notes: form.notes.trim() || null,
      });
      toast.success('Dose entry saved');
      setModalOpen(false);
      setForm({ medication_id: '', scheduled_time: localDateTimeValue(new Date()), actual_time: localDateTimeValue(new Date()), status: 'taken', notes: '' });
      await loadAdherenceData();
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Could not save dose entry');
    } finally {
      setSaving(false);
    }
  };

  const exportCsv = () => {
    const headers = ['Medication', 'Dosage', 'Scheduled time', 'Status', 'Actual time', 'Notes'];
    const rows = filteredLogs.map((log) => {
      const med = medicationById.get(log.medication_id);
      return [med?.name || `Medication ${log.medication_id}`, med?.dosage || '', log.scheduled_time, log.status, log.actual_time || '', log.notes || ''];
    });
    const content = [headers, ...rows].map((row) => row.map(csvCell).join(',')).join('\r\n');
    const blob = new Blob([content], { type: 'text/csv;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `healthsphere-dose-log-${today}.csv`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  };

  const setQuickRange = (days: number) => {
    const end = new Date();
    const start = new Date(Date.now() - (days - 1) * 24 * 60 * 60 * 1000);
    setDateRange({ start: start.toISOString().slice(0, 10), end: end.toISOString().slice(0, 10) });
  };

  if (loading) return <div className="space-y-6"><h1 className="text-2xl font-bold text-secondary-900">Dose log</h1><Card className="animate-pulse"><CardContent className="h-56" /></Card></div>;

  const cards = [
    { label: 'Visible entries', value: stats.total, icon: Calendar, style: 'bg-blue-100 text-blue-600' },
    { label: 'Marked taken', value: stats.taken, icon: CheckCircle, style: 'bg-green-100 text-green-600' },
    { label: 'Marked missed', value: stats.missed, icon: XCircle, style: 'bg-red-100 text-red-600' },
    { label: 'Marked skipped', value: stats.skipped, icon: AlertTriangle, style: 'bg-secondary-100 text-secondary-600' },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div><h1 className="text-2xl font-bold text-secondary-900">Medication dose log</h1><p className="text-secondary-600">Manually record doses and review the entries you have made.</p></div>
        <div className="flex flex-wrap gap-2"><Button variant="outline" leftIcon={<Download className="h-4 w-4" />} onClick={exportCsv} disabled={filteredLogs.length === 0}>Export visible entries</Button><Button leftIcon={<Plus className="h-4 w-4" />} onClick={() => { setForm({ medication_id: medications[0] ? String(medications[0].id) : '', scheduled_time: localDateTimeValue(new Date()), actual_time: localDateTimeValue(new Date()), status: 'taken', notes: '' }); setModalOpen(true); }} disabled={medications.length === 0}>Record dose</Button></div>
      </div>

      <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">These are manually entered records, not automatically detected doses. HealthSphere does not infer that a dose was missed from a schedule, and these statistics describe only the entries currently loaded.</div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {cards.map((card) => <Card key={card.label}><CardContent className="flex items-center justify-between p-5"><div><p className="text-sm text-secondary-600">{card.label}</p><p className="mt-1 text-3xl font-semibold text-secondary-900">{card.value}</p></div><div className={cn('flex h-11 w-11 items-center justify-center rounded-xl', card.style)}><card.icon className="h-5 w-5" /></div></CardContent></Card>)}
      </div>
      <Card><CardContent className="flex flex-col gap-3 p-5 sm:flex-row sm:items-center sm:justify-between"><div><p className="text-sm text-secondary-600">Taken among visible entries</p><p className="text-3xl font-semibold text-secondary-900">{stats.rate}%</p></div><div className="flex flex-wrap gap-2"><Button size="sm" variant="outline" onClick={() => setQuickRange(7)}>Last 7 days</Button><Button size="sm" variant="outline" onClick={() => setQuickRange(30)}>Last 30 days</Button><Button size="sm" variant="outline" onClick={() => setQuickRange(90)}>Last 90 days</Button></div></CardContent></Card>

      <Card><CardContent className="grid grid-cols-1 gap-3 p-4 sm:grid-cols-3"><div><label className="mb-1 block text-sm text-secondary-600">From</label><Input type="date" value={dateRange.start} onChange={(event) => setDateRange((current) => ({ ...current, start: event.target.value }))} /></div><div><label className="mb-1 block text-sm text-secondary-600">To</label><Input type="date" value={dateRange.end} onChange={(event) => setDateRange((current) => ({ ...current, end: event.target.value }))} /></div><div><label className="mb-1 block text-sm text-secondary-600">Medication</label><Select value={medicationFilter} onChange={(event) => setMedicationFilter(event.target.value)} options={[{ value: '', label: 'All medications' }, ...medications.map((med) => ({ value: String(med.id), label: med.name }))]} /></div><div><label className="mb-1 block text-sm text-secondary-600">Status</label><Select value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)} options={[{ value: '', label: 'All statuses' }, { value: 'taken', label: 'Taken' }, { value: 'missed', label: 'Missed' }, { value: 'skipped', label: 'Skipped' }]} /></div><div className="flex items-end"><Button variant="outline" leftIcon={<Filter className="h-4 w-4" />} onClick={() => { setMedicationFilter(''); setStatusFilter(''); }}>Clear filters</Button></div></CardContent></Card>

      <Card><CardHeader><CardTitle className="flex items-center gap-2"><Pill className="h-5 w-5 text-primary-600" />Recorded doses</CardTitle></CardHeader><CardContent>
        {filteredLogs.length === 0 ? <div className="py-12 text-center"><Pill className="mx-auto mb-3 h-12 w-12 text-secondary-300" /><p className="mb-2 font-medium text-secondary-900">No dose entries for these filters</p><p className="text-sm text-secondary-600">Record a dose to start building your log.</p></div> : <div className="overflow-x-auto"><table className="w-full min-w-[680px]"><thead><tr className="border-b border-secondary-200 text-left"><th className="p-3 text-sm font-semibold text-secondary-600">Scheduled</th><th className="p-3 text-sm font-semibold text-secondary-600">Medication</th><th className="p-3 text-sm font-semibold text-secondary-600">Status</th><th className="p-3 text-sm font-semibold text-secondary-600">Actual time</th><th className="p-3 text-sm font-semibold text-secondary-600">Notes</th></tr></thead><tbody className="divide-y divide-secondary-100">{filteredLogs.map((log) => { const medication = medicationById.get(log.medication_id); return <tr key={log.id} className="hover:bg-secondary-50"><td className="p-3 text-sm"><div>{formatDate(log.scheduled_time)}</div><div className="text-secondary-500">{formatTime(log.scheduled_time)}</div></td><td className="p-3 text-sm"><p className="font-medium text-secondary-900">{medication?.name || `Medication ${log.medication_id}`}</p><p className="text-secondary-500">{medication?.dosage || ''}</p></td><td className="p-3"><Badge variant={log.status === 'taken' ? 'success' : log.status === 'missed' ? 'danger' : 'secondary'}>{log.status}</Badge></td><td className="p-3 text-sm text-secondary-600">{log.actual_time ? `${formatDate(log.actual_time)} ${formatTime(log.actual_time)}` : '—'}</td><td className="max-w-xs p-3 text-sm text-secondary-500">{log.notes || '—'}</td></tr>; })}</tbody></table></div>}
      </CardContent></Card>

      <Modal isOpen={modalOpen} onClose={() => setModalOpen(false)} title="Record a medication dose" size="lg"><form onSubmit={handleAddLog} className="space-y-4">
        <Select label="Medication" value={form.medication_id} onChange={(event) => setForm((current) => ({ ...current, medication_id: event.target.value }))} options={medications.map((med) => ({ value: String(med.id), label: `${med.name} (${med.dosage})` }))} required />
        <Input label="Scheduled date and time" type="datetime-local" value={form.scheduled_time} onChange={(event) => setForm((current) => ({ ...current, scheduled_time: event.target.value }))} required />
        <Select label="Dose status" value={form.status} onChange={(event) => setForm((current) => ({ ...current, status: event.target.value as LogForm['status'] }))} options={[{ value: 'taken', label: 'Taken' }, { value: 'missed', label: 'Missed' }, { value: 'skipped', label: 'Skipped' }]} />
        {form.status === 'taken' && <Input label="Actual time taken" type="datetime-local" value={form.actual_time} onChange={(event) => setForm((current) => ({ ...current, actual_time: event.target.value }))} />}
        <Textarea label="Notes (optional)" rows={3} value={form.notes} onChange={(event) => setForm((current) => ({ ...current, notes: event.target.value }))} placeholder="Optional context for this record" />
        <div className="flex justify-end gap-3 border-t border-secondary-100 pt-4"><Button variant="outline" type="button" disabled={saving} onClick={() => setModalOpen(false)}>Cancel</Button><Button type="submit" loading={saving} disabled={saving}>Save dose entry</Button></div>
      </form></Modal>
    </div>
  );
}
