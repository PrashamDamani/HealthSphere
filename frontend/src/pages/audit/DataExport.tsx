import { useState } from 'react';
import { Link } from 'react-router-dom';
import { Download, ArrowLeft, ShieldCheck, FileText } from 'lucide-react';
import { api } from '../../services/api';
import { Card, CardContent, CardHeader, CardTitle, Button } from '../../components/ui';
import { toast } from 'react-hot-toast';

export function DataExport() {
  const [exporting, setExporting] = useState(false);

  const downloadExport = async () => {
    setExporting(true);
    try {
      const blob = await api.requestDataExport({ format: 'json' });
      const url = window.URL.createObjectURL(blob);
      const anchor = document.createElement('a');
      anchor.href = url;
      anchor.download = `healthsphere-data-${new Date().toISOString().slice(0, 10)}.json`;
      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
      window.setTimeout(() => window.URL.revokeObjectURL(url), 1000);
      toast.success('Your data export has been prepared.');
    } catch (error: any) {
      let message = error.response?.data?.detail || 'Could not export your data.';
      if (error.response?.data instanceof Blob) {
        try {
          const responseText = await error.response.data.text();
          const parsed = JSON.parse(responseText);
          message = parsed.detail || message;
        } catch {
          // Keep the safe fallback message if the server returned a non-JSON error.
        }
      }
      toast.error(message);
    } finally {
      setExporting(false);
    }
  };

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div className="flex items-center gap-3">
        <Link to="/settings/privacy"><Button variant="ghost" size="sm" aria-label="Back to privacy settings"><ArrowLeft className="h-4 w-4" /></Button></Link>
        <div>
          <h1 className="text-2xl font-bold text-secondary-900">Download your data</h1>
          <p className="mt-1 text-secondary-600">Get a portable JSON copy of information stored in your account.</p>
        </div>
      </div>

      <Card>
        <CardHeader><CardTitle className="flex items-center gap-2"><Download className="h-5 w-5 text-primary-600" />Personal data export</CardTitle></CardHeader>
        <CardContent className="space-y-5">
          <p className="text-sm leading-6 text-secondary-600">The export includes your account profile, family profiles and linked medical, medication, appointment, symptom, wellness, emergency, notification, consent and audit records that are currently stored for your account.</p>
          <div className="rounded-xl border border-secondary-200 bg-secondary-50 p-4">
            <div className="flex items-start gap-3"><ShieldCheck className="mt-0.5 h-5 w-5 shrink-0 text-primary-600" /><div><p className="font-medium text-secondary-900">Private, account-scoped export</p><p className="mt-1 text-sm text-secondary-600">You can export only your own account data. Password hashes, tokens and session secrets are excluded.</p></div></div>
          </div>
          <div className="rounded-xl border border-secondary-200 p-4">
            <div className="flex items-start gap-3"><FileText className="mt-0.5 h-5 w-5 shrink-0 text-secondary-500" /><div><p className="font-medium text-secondary-900">Uploaded files are separate</p><p className="mt-1 text-sm text-secondary-600">The JSON file includes document metadata and extracted information, but not the original file bytes. Download original documents from the <Link className="text-primary-700 underline" to="/documents">Documents area</Link>.</p></div></div>
          </div>
          <Button onClick={() => void downloadExport()} loading={exporting} disabled={exporting} leftIcon={<Download className="h-4 w-4" />}>Download JSON export</Button>
        </CardContent>
      </Card>
      <p className="text-xs text-secondary-500">Keep the downloaded file secure. It may contain sensitive personal and health information.</p>
    </div>
  );
}
