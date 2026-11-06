import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { Activity, ArrowLeft, AlertTriangle, CheckCircle, Search, HeartPulse, Clock } from 'lucide-react';
import { api } from '../../services/api';
import { Card, CardContent, Badge, Button, Input, Select, Modal } from '../../components/ui';
import { toast } from 'react-hot-toast';
import { formatDate, formatTime } from '../../utils';

interface Assessment {
  id: number;
  family_member_id: number;
  symptoms: string[];
  intensity: number;
  duration: string;
  severity: 'low' | 'moderate' | 'high' | 'emergency';
  emergency_flag: boolean;
  possible_conditions: string[];
  advice: string;
  warning_signs: string[];
  recommended_action: string;
  assessed_at: string;
  follow_up_recommended: boolean;
  follow_up_timeframe?: string | null;
  notes?: string | null;
  disclaimer: string;
}

const severityLabels: Record<Assessment['severity'], string> = {
  emergency: 'Emergency', high: 'High', moderate: 'Moderate', low: 'Low',
};

export function TriageHistory() {
  const [records, setRecords] = useState<Assessment[]>([]);
  const [loading, setLoading] = useState(true);
  const [selected, setSelected] = useState<Assessment | null>(null);
  const [search, setSearch] = useState('');
  const [severity, setSeverity] = useState('');
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const result = await api.getTriageHistory({ page: 1, page_size: 100 });
        if (active) setRecords(Array.isArray(result?.assessments) ? result.assessments : []);
      } catch {
        if (active) toast.error('Failed to load symptom assessment history');
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => { active = false; };
  }, []);

  const filtered = useMemo(() => records.filter(record => {
    const searchText = search.trim().toLowerCase();
    const matchesSearch = !searchText || [
      ...record.symptoms, ...record.possible_conditions, record.advice, record.recommended_action,
    ].some(value => String(value || '').toLowerCase().includes(searchText));
    const date = new Date(record.assessed_at);
    const matchesSeverity = !severity || record.severity === severity;
    const matchesStart = !startDate || date >= new Date(`${startDate}T00:00:00`);
    const matchesEnd = !endDate || date < new Date(`${endDate}T23:59:59.999`);
    return matchesSearch && matchesSeverity && matchesStart && matchesEnd;
  }), [records, search, severity, startDate, endDate]);

  const counts = {
    emergency: records.filter(record => record.severity === 'emergency').length,
    high: records.filter(record => record.severity === 'high').length,
    moderate: records.filter(record => record.severity === 'moderate').length,
    low: records.filter(record => record.severity === 'low').length,
  };

  const severityBadge = (level: Assessment['severity']) => {
    const variant = level === 'emergency' || level === 'high' ? 'danger' : level === 'moderate' ? 'warning' : 'success';
    return <Badge variant={variant}>{severityLabels[level]}</Badge>;
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-4">
        <Link to="/symptoms"><Button variant="ghost" size="sm" aria-label="Back to symptoms"><ArrowLeft className="h-4 w-4" /></Button></Link>
        <div>
          <h1 className="text-2xl font-bold text-secondary-900">Symptom Assessment History</h1>
          <p className="text-secondary-600">Previously saved symptom assessments and their guidance</p>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        {(['emergency', 'high', 'moderate', 'low'] as const).map(level => (
          <Card key={level}><CardContent className="p-4">
            <p className="text-sm capitalize text-secondary-600">{severityLabels[level]}</p>
            <p className="mt-1 text-2xl font-bold text-secondary-900">{loading ? '—' : counts[level]}</p>
          </CardContent></Card>
        ))}
      </div>

      <Card><CardContent className="grid grid-cols-1 gap-3 p-4 md:grid-cols-4">
        <div className="relative md:col-span-1"><Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-secondary-400" /><Input className="pl-10" placeholder="Search symptoms or advice" value={search} onChange={event => setSearch(event.target.value)} /></div>
        <Select value={severity} onChange={event => setSeverity(event.target.value)} options={[
          { value: '', label: 'All severity levels' },
          { value: 'emergency', label: 'Emergency' },
          { value: 'high', label: 'High' },
          { value: 'moderate', label: 'Moderate' },
          { value: 'low', label: 'Low' },
        ]} />
        <Input aria-label="Start date" type="date" value={startDate} onChange={event => setStartDate(event.target.value)} />
        <Input aria-label="End date" type="date" value={endDate} onChange={event => setEndDate(event.target.value)} />
        <div className="md:col-span-4"><Button variant="outline" size="sm" onClick={() => { setSearch(''); setSeverity(''); setStartDate(''); setEndDate(''); }}>Clear filters</Button></div>
      </CardContent></Card>

      <Card><CardContent className="p-0">
        {loading ? <div className="p-10 text-center text-secondary-500">Loading assessments…</div> : filtered.length === 0 ? (
          <div className="p-12 text-center"><Activity className="mx-auto mb-3 h-10 w-10 text-secondary-300" /><h2 className="font-semibold text-secondary-900">{records.length ? 'No matching assessments' : 'No saved assessments yet'}</h2><p className="mt-1 text-sm text-secondary-600">Complete and save a symptom assessment to see it here.</p></div>
        ) : (
          <div className="divide-y divide-secondary-100">{filtered.map(record => (
            <button key={record.id} type="button" onClick={() => setSelected(record)} className="flex w-full flex-col gap-3 p-5 text-left transition-colors hover:bg-secondary-50 sm:flex-row sm:items-start sm:justify-between">
              <div className="min-w-0 flex-1">
                <div className="mb-2 flex flex-wrap items-center gap-2">{severityBadge(record.severity)}{record.emergency_flag && <Badge variant="danger"><AlertTriangle className="mr-1 inline h-3 w-3" /> Emergency flag</Badge>}</div>
                <p className="font-semibold text-secondary-900">{record.symptoms?.join(', ') || 'Symptom assessment'}</p>
                <p className="mt-1 line-clamp-2 text-sm text-secondary-600">{record.recommended_action || record.advice}</p>
                <p className="mt-2 text-xs text-secondary-500">Intensity {record.intensity}/10 · Duration {record.duration}</p>
              </div>
              <div className="flex shrink-0 items-center gap-2 text-xs text-secondary-500"><Clock className="h-4 w-4" />{formatDate(record.assessed_at)} · {formatTime(record.assessed_at)}</div>
            </button>
          ))}</div>
        )}
      </CardContent></Card>

      <Modal isOpen={!!selected} onClose={() => setSelected(null)} title="Assessment details" size="lg">
        {selected && <div className="max-h-[70vh] space-y-5 overflow-y-auto">
          <div className="flex flex-wrap items-center gap-2">{severityBadge(selected.severity)}{selected.emergency_flag && <Badge variant="danger">Emergency flag</Badge>}</div>
          <section><h3 className="mb-2 font-semibold text-secondary-900">Symptoms</h3><p className="text-secondary-700">{selected.symptoms.join(', ')}</p><p className="mt-1 text-sm text-secondary-500">Intensity {selected.intensity}/10 · Duration {selected.duration}</p></section>
          <section><h3 className="mb-2 font-semibold text-secondary-900">Guidance</h3><p className="text-secondary-700">{selected.advice}</p><p className="mt-2 font-medium text-secondary-900">Recommended action</p><p className="text-secondary-700">{selected.recommended_action}</p></section>
          {selected.warning_signs?.length > 0 && <section className="rounded-lg border border-red-200 bg-red-50 p-4"><h3 className="mb-2 flex items-center gap-2 font-semibold text-red-800"><AlertTriangle className="h-4 w-4" /> Warning signs</h3><ul className="list-disc space-y-1 pl-5 text-sm text-red-800">{selected.warning_signs.map((item, index) => <li key={index}>{item}</li>)}</ul></section>}
          {selected.possible_conditions?.length > 0 && <section><h3 className="mb-2 font-semibold text-secondary-900">Possible conditions noted</h3><ul className="list-disc pl-5 text-sm text-secondary-700">{selected.possible_conditions.map((item, index) => <li key={index}>{item}</li>)}</ul></section>}
          {selected.follow_up_recommended && <p className="text-sm text-secondary-700"><HeartPulse className="mr-1 inline h-4 w-4" />Follow-up recommended{selected.follow_up_timeframe ? `: ${selected.follow_up_timeframe}` : '.'}</p>}
          {selected.notes && <section><h3 className="mb-1 font-semibold text-secondary-900">Notes</h3><p className="whitespace-pre-wrap text-sm text-secondary-700">{selected.notes}</p></section>}
          <p className="border-t border-secondary-200 pt-3 text-xs text-secondary-500">{selected.disclaimer}</p>
          <p className="text-xs text-secondary-400">Saved {formatDate(selected.assessed_at)} at {formatTime(selected.assessed_at)}</p>
          <div className="flex justify-end"><Button variant="outline" onClick={() => setSelected(null)}>Close</Button></div>
        </div>}
      </Modal>
    </div>
  );
}
