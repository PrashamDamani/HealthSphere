import { useCallback, useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { Activity, AlertTriangle, Heart, Thermometer, Plus, Search, Filter } from 'lucide-react';
import { api } from '../../services/api';
import { Card, CardContent, CardHeader, CardTitle, Badge, Button, Input, Select } from '../../components/ui';
import { toast } from 'react-hot-toast';
import { formatDate } from '../../utils';

type SymptomSeverity = 'low' | 'moderate' | 'high' | 'emergency';

interface SymptomAssessment {
  id: number;
  symptoms: string[];
  intensity: number;
  duration: string;
  severity: SymptomSeverity;
  emergency_flag: boolean;
  possible_conditions: string[];
  advice: string;
  warning_signs: string[];
  recommended_action: string;
  assessed_at: string;
  follow_up_recommended: boolean;
  follow_up_timeframe?: string | null;
  notes?: string | null;
}

interface SymptomStats {
  total_assessments: number;
  urgent_assessments: number;
  follow_ups: number;
  average_intensity: number;
}

const severityPresentation: Record<SymptomSeverity, { label: string; variant: 'success' | 'warning' | 'danger' }> = {
  low: { label: 'Low', variant: 'success' },
  moderate: { label: 'Moderate', variant: 'warning' },
  high: { label: 'High', variant: 'danger' },
  emergency: { label: 'Emergency', variant: 'danger' },
};

const toStartDateTime = (value: string): string | undefined =>
  value ? new Date(`${value}T00:00:00`).toISOString() : undefined;
const toEndDateTime = (value: string): string | undefined =>
  value ? new Date(`${value}T23:59:59.999`).toISOString() : undefined;

export function SymptomsDashboard() {
  const [assessments, setAssessments] = useState<SymptomAssessment[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [severityFilter, setSeverityFilter] = useState('');
  const [followUpFilter, setFollowUpFilter] = useState('');
  const [dateRange, setDateRange] = useState({ start: '', end: '' });

  const loadSymptomsData = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.getSymptomAssessments({
        severity: severityFilter || undefined,
        start_date: toStartDateTime(dateRange.start),
        end_date: toEndDateTime(dateRange.end),
        page: 1,
        page_size: 100,
      });
      const rows = Array.isArray(res?.assessments) ? res.assessments : [];
      const normalized = rows.map((row: any): SymptomAssessment => ({
        ...row,
        id: Number(row.id),
        symptoms: Array.isArray(row.symptoms) ? row.symptoms : [],
        intensity: Number(row.intensity) || 0,
        severity: row.severity in severityPresentation ? row.severity : 'moderate',
        emergency_flag: Boolean(row.emergency_flag),
        possible_conditions: Array.isArray(row.possible_conditions) ? row.possible_conditions : [],
        advice: typeof row.advice === 'string' ? row.advice : '',
        warning_signs: Array.isArray(row.warning_signs) ? row.warning_signs : [],
        recommended_action: typeof row.recommended_action === 'string' ? row.recommended_action : '',
        follow_up_recommended: Boolean(row.follow_up_recommended),
      }));
      setAssessments(normalized);
    } catch {
      toast.error('Failed to load symptom assessments');
      setAssessments([]);
    } finally {
      setLoading(false);
    }
  }, [dateRange.end, dateRange.start, severityFilter]);

  useEffect(() => {
    void loadSymptomsData();
  }, [loadSymptomsData]);

  const filteredAssessments = useMemo(() => assessments.filter((assessment) => {
    const symptomText = assessment.symptoms.join(' ');
    const conditionsText = assessment.possible_conditions.join(' ');
    const search = searchQuery.trim().toLowerCase();
    const matchesSearch = !search || `${symptomText} ${conditionsText} ${assessment.notes ?? ''}`.toLowerCase().includes(search);
    const matchesFollowUp = !followUpFilter || String(assessment.follow_up_recommended) === followUpFilter;
    return matchesSearch && matchesFollowUp;
  }), [assessments, followUpFilter, searchQuery]);

  const stats: SymptomStats = useMemo(() => {
    const urgent = assessments.filter((item) => item.emergency_flag || item.severity === 'high' || item.severity === 'emergency').length;
    const followUps = assessments.filter((item) => item.follow_up_recommended).length;
    const averageIntensity = assessments.length
      ? Math.round((assessments.reduce((sum, item) => sum + item.intensity, 0) / assessments.length) * 10) / 10
      : 0;
    return {
      total_assessments: assessments.length,
      urgent_assessments: urgent,
      follow_ups: followUps,
      average_intensity: averageIntensity,
    };
  }, [assessments]);

  const getSeverityBadge = (severity: SymptomSeverity) => {
    const presentation = severityPresentation[severity] ?? severityPresentation.moderate;
    return <Badge variant={presentation.variant} className="text-xs">{presentation.label}</Badge>;
  };

  const today = new Date().toISOString().split('T')[0];
  const weekAgo = new Date(Date.now() - 7 * 24 * 60 * 60 * 1000).toISOString().split('T')[0];

  if (loading) {
    return (
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-secondary-900">Symptoms Dashboard</h1>
          <p className="text-secondary-600">Review symptom assessments and triage guidance</p>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[...Array(4)].map((_, i) => <Card key={i} className="animate-pulse"><CardContent className="h-24" /></Card>)}
        </div>
        <Card className="animate-pulse"><CardContent className="h-64" /></Card>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-secondary-900">Symptoms Dashboard</h1>
          <p className="text-secondary-600">Review recorded assessments ({filteredAssessments.length} shown)</p>
        </div>
        <Link to="/symptoms/assessment"><Button leftIcon={<Plus className="w-4 h-4" />}>New Assessment</Button></Link>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <Card><CardContent className="p-6"><div className="flex items-center justify-between"><div><p className="text-sm font-medium text-secondary-600">Total Assessments</p><p className="text-3xl font-bold text-secondary-900 mt-1">{stats.total_assessments}</p></div><div className="w-12 h-12 rounded-xl bg-primary-100 flex items-center justify-center"><Activity className="w-6 h-6 text-primary-600" /></div></div></CardContent></Card>
        <Card><CardContent className="p-6"><div className="flex items-center justify-between"><div><p className="text-sm font-medium text-secondary-600">High / Emergency</p><p className="text-3xl font-bold text-secondary-900 mt-1">{stats.urgent_assessments}</p></div><div className="w-12 h-12 rounded-xl bg-red-100 flex items-center justify-center"><AlertTriangle className="w-6 h-6 text-red-600" /></div></div></CardContent></Card>
        <Card><CardContent className="p-6"><div className="flex items-center justify-between"><div><p className="text-sm font-medium text-secondary-600">Follow-up Recommended</p><p className="text-3xl font-bold text-secondary-900 mt-1">{stats.follow_ups}</p></div><div className="w-12 h-12 rounded-xl bg-green-100 flex items-center justify-center"><Heart className="w-6 h-6 text-green-600" /></div></div></CardContent></Card>
        <Card><CardContent className="p-6"><div className="flex items-center justify-between"><div><p className="text-sm font-medium text-secondary-600">Average Intensity</p><p className="text-3xl font-bold text-secondary-900 mt-1">{stats.average_intensity}/10</p></div><div className="w-12 h-12 rounded-xl bg-orange-100 flex items-center justify-center"><Thermometer className="w-6 h-6 text-orange-600" /></div></div></CardContent></Card>
      </div>

      <Card><CardContent className="p-4">
        <div className="flex flex-col sm:flex-row gap-4">
          <div className="relative flex-1"><Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-secondary-400" /><Input placeholder="Search symptoms or possible conditions..." value={searchQuery} onChange={(e) => setSearchQuery(e.target.value)} className="pl-10" /></div>
          <Select placeholder="All Severity" value={severityFilter} onChange={(e) => setSeverityFilter(e.target.value)} options={[
            { value: '', label: 'All Severity' }, { value: 'low', label: 'Low' }, { value: 'moderate', label: 'Moderate' }, { value: 'high', label: 'High' }, { value: 'emergency', label: 'Emergency' },
          ]} />
          <Select placeholder="Follow-up" value={followUpFilter} onChange={(e) => setFollowUpFilter(e.target.value)} options={[
            { value: '', label: 'All follow-up states' }, { value: 'true', label: 'Follow-up recommended' }, { value: 'false', label: 'No follow-up recommended' },
          ]} />
          <div className="flex items-center gap-2"><label className="text-sm text-secondary-600">From</label><Input type="date" value={dateRange.start} onChange={(e) => setDateRange((prev) => ({ ...prev, start: e.target.value }))} className="w-40" /></div>
          <div className="flex items-center gap-2"><label className="text-sm text-secondary-600">To</label><Input type="date" value={dateRange.end} onChange={(e) => setDateRange((prev) => ({ ...prev, end: e.target.value }))} className="w-40" /></div>
          <Button variant="outline" onClick={() => { setSearchQuery(''); setSeverityFilter(''); setFollowUpFilter(''); setDateRange({ start: weekAgo, end: today }); }}><Filter className="w-4 h-4 mr-2" /> Reset</Button>
        </div>
      </CardContent></Card>

      <Card>
        <CardHeader><CardTitle className="flex items-center gap-2"><Activity className="w-5 h-5 text-primary-600" />Symptom Assessments</CardTitle></CardHeader>
        <CardContent>
          {filteredAssessments.length === 0 ? (
            <div className="text-center py-16">
              <Activity className="w-16 h-16 text-secondary-300 mx-auto mb-4" />
              <h3 className="text-lg font-medium text-secondary-900 mb-2">{searchQuery || severityFilter || followUpFilter ? 'No matching assessments' : 'No symptom assessments yet'}</h3>
              <p className="text-secondary-600 mb-4">{searchQuery || severityFilter || followUpFilter ? 'Try adjusting your filters' : 'Record an assessment to keep a history of symptoms and guidance'}</p>
              {!searchQuery && !severityFilter && !followUpFilter && <Link to="/symptoms/assessment"><Button leftIcon={<Plus className="w-4 h-4" />}>Create First Assessment</Button></Link>}
            </div>
          ) : (
            <div className="divide-y divide-secondary-200">
              {filteredAssessments.map((assessment) => (
                <div key={assessment.id} className="p-6 hover:bg-secondary-50 transition-colors">
                  <div className="flex items-start justify-between gap-4">
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-3 flex-wrap">
                        <h3 className="font-semibold text-secondary-900">{assessment.symptoms.join(', ') || 'Symptom assessment'}</h3>
                        {getSeverityBadge(assessment.severity)}
                        {assessment.emergency_flag && <Badge variant="danger" className="text-xs">Emergency flag</Badge>}
                        {assessment.follow_up_recommended && <Badge variant="warning" className="text-xs">Follow-up recommended</Badge>}
                      </div>
                      <p className="text-sm text-secondary-500 mt-1">Assessed: {formatDate(assessment.assessed_at)} · Intensity: {assessment.intensity}/10 · Duration: {assessment.duration}</p>
                      {assessment.possible_conditions.length > 0 && <p className="text-sm text-secondary-600 mt-2"><span className="font-medium">Possible conditions noted by the assessment:</span> {assessment.possible_conditions.join(', ')}</p>}
                      {assessment.advice && <p className="text-sm text-secondary-600 mt-2">{assessment.advice}</p>}
                      {assessment.notes && <p className="text-sm text-secondary-600 mt-2 italic">“{assessment.notes}”</p>}
                      {assessment.warning_signs.length > 0 && <p className="text-sm text-secondary-600 mt-2"><span className="font-medium">Warning signs:</span> {assessment.warning_signs.join(', ')}</p>}
                      {assessment.follow_up_timeframe && <p className="text-sm text-secondary-500 mt-1">Suggested follow-up timeframe: {assessment.follow_up_timeframe}</p>}
                    </div>
                    <div className="flex items-center gap-2"><Link to={`/symptoms/triage/${assessment.id}`}><Button variant="ghost" size="sm" className="p-2" aria-label="View assessment"><Activity className="w-4 h-4" /></Button></Link></div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
      <p className="text-xs text-secondary-500">Symptom assessments provide informational guidance only and are not a medical diagnosis.</p>
    </div>
  );
}
