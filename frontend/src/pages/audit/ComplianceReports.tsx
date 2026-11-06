import { useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowLeft, ClipboardList, Download, AlertTriangle } from 'lucide-react';
import { api } from '../../services/api';
import { Card, CardContent, CardHeader, CardTitle, Button } from '../../components/ui';
import { toast } from 'react-hot-toast';

interface ActivityReport {
  report_id: string;
  generated_at: string;
  summary: Record<string, unknown>;
  data: {
    total_events?: number;
    by_action?: Record<string, number>;
    by_resource_type?: Record<string, number>;
    failed_events?: Array<Record<string, unknown>>;
    data_access_events_count?: number;
    data_modification_events_count?: number;
  };
}

export function ComplianceReports() {
  const today = new Date().toISOString().slice(0, 10);
  const monthAgo = new Date(Date.now() - 30 * 24 * 60 * 60 * 1000).toISOString().slice(0, 10);
  const [startDate, setStartDate] = useState(monthAgo);
  const [endDate, setEndDate] = useState(today);
  const [report, setReport] = useState<ActivityReport | null>(null);
  const [loading, setLoading] = useState(false);

  const generate = async () => {
    if (!startDate || !endDate || startDate > endDate) {
      toast.error('Choose a valid date range.');
      return;
    }
    setLoading(true);
    try {
      const result = await api.generateComplianceReport({
        start_date: `${startDate}T00:00:00`,
        end_date: `${endDate}T23:59:59`,
      });
      setReport(result as ActivityReport);
      toast.success('Audit activity report generated.');
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Could not generate the report. Admin access is required.');
    } finally {
      setLoading(false);
    }
  };

  const download = () => {
    if (!report) return;
    const blob = new Blob([JSON.stringify(report, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement('a');
    anchor.href = url;
    anchor.download = `${report.report_id}.json`;
    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  };

  const actionEntries = Object.entries(report?.data.by_action || {}).sort((a, b) => b[1] - a[1]);

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <Link to="/audit"><Button variant="ghost" size="sm" aria-label="Back to audit dashboard"><ArrowLeft className="h-4 w-4" /></Button></Link>
        <div><h1 className="text-2xl font-bold text-secondary-900">Audit activity report</h1><p className="mt-1 text-secondary-600">Review audit events recorded by the application for a selected period.</p></div>
      </div>

      <div className="rounded-xl border border-amber-300 bg-amber-50 p-4 text-sm text-amber-900">
        <div className="flex items-start gap-2"><AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" /><p>This is an operational audit-log summary, not a HIPAA, GDPR, DPDP or security compliance assessment. It does not certify that the platform meets any law or standard.</p></div>
      </div>

      <Card>
        <CardHeader><CardTitle className="flex items-center gap-2"><ClipboardList className="h-5 w-5 text-primary-600" />Report period</CardTitle></CardHeader>
        <CardContent className="flex flex-col gap-4 sm:flex-row sm:items-end">
          <label className="flex-1 text-sm font-medium text-secondary-700">From<input className="mt-1 w-full rounded-lg border border-secondary-300 px-3 py-2" type="date" value={startDate} max={endDate || today} onChange={(e) => setStartDate(e.target.value)} /></label>
          <label className="flex-1 text-sm font-medium text-secondary-700">To<input className="mt-1 w-full rounded-lg border border-secondary-300 px-3 py-2" type="date" value={endDate} min={startDate} max={today} onChange={(e) => setEndDate(e.target.value)} /></label>
          <Button onClick={() => void generate()} loading={loading} disabled={loading}>Generate report</Button>
        </CardContent>
      </Card>

      {report && (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <Card><CardContent className="p-5"><p className="text-sm text-secondary-500">Recorded events</p><p className="mt-1 text-3xl font-semibold text-secondary-900">{report.data.total_events ?? 0}</p></CardContent></Card>
            <Card><CardContent className="p-5"><p className="text-sm text-secondary-500">Data access events</p><p className="mt-1 text-3xl font-semibold text-secondary-900">{report.data.data_access_events_count ?? 0}</p></CardContent></Card>
            <Card><CardContent className="p-5"><p className="text-sm text-secondary-500">Failed events</p><p className="mt-1 text-3xl font-semibold text-secondary-900">{report.data.failed_events?.length ?? 0}</p></CardContent></Card>
          </div>
          <Card>
            <CardHeader className="flex flex-row items-center justify-between"><CardTitle>Events by action</CardTitle><Button variant="outline" size="sm" onClick={download} leftIcon={<Download className="h-4 w-4" />}>Download JSON</Button></CardHeader>
            <CardContent>
              {actionEntries.length === 0 ? <p className="text-sm text-secondary-500">No audit events were recorded in this date range.</p> : <div className="divide-y divide-secondary-100">{actionEntries.map(([action, count]) => <div key={action} className="flex items-center justify-between py-3 text-sm"><span className="text-secondary-700">{action.replace(/_/g, ' ')}</span><span className="font-semibold tabular-nums text-secondary-900">{count}</span></div>)}</div>}
              <p className="mt-4 text-xs text-secondary-500">Report ID: {report.report_id} · Generated {new Date(report.generated_at).toLocaleString()}</p>
            </CardContent>
          </Card>
        </>
      )}
    </div>
  );
}
