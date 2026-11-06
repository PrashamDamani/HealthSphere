import { useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowLeft, Download, ShieldAlert, Trash2 } from 'lucide-react';
import { api } from '../../services/api';
import { Button, Card, CardContent, CardHeader, CardTitle, Input, Modal } from '../../components/ui';
import { toast } from 'react-hot-toast';
import { useAuth } from '../../context/AuthContext';
import { useNavigate } from 'react-router-dom';

export function Privacy() {
  const [exporting, setExporting] = useState(false);
  const [deactivateOpen, setDeactivateOpen] = useState(false);
  const [password, setPassword] = useState('');
  const [deactivating, setDeactivating] = useState(false);
  const { logout } = useAuth();
  const navigate = useNavigate();

  const exportData = async () => {
    setExporting(true);
    try {
      const blob = await api.exportUserData();
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement('a');
      anchor.href = url;
      anchor.download = `healthsphere-data-${new Date().toISOString().slice(0, 10)}.json`;
      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
      URL.revokeObjectURL(url);
      toast.success('Your structured data export has been downloaded');
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Could not export your data');
    } finally {
      setExporting(false);
    }
  };

  const deactivateAccount = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!password) return;
    setDeactivating(true);
    try {
      await api.deleteAccount({ password, confirm: true });
      await logout();
      navigate('/login', { replace: true });
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Account deactivation failed');
    } finally {
      setDeactivating(false);
    }
  };

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div className="flex items-center gap-4">
        <Link to="/settings"><Button variant="ghost" size="sm"><ArrowLeft className="h-4 w-4" /></Button></Link>
        <div><h1 className="text-2xl font-bold text-secondary-900">Privacy & Data</h1><p className="text-secondary-600">Export your records and manage account access</p></div>
      </div>

      <Card>
        <CardHeader><CardTitle className="flex items-center gap-2"><Download className="h-5 w-5 text-primary-600" /> Download your data</CardTitle></CardHeader>
        <CardContent className="space-y-4">
          <p className="text-sm text-secondary-600">Generate a JSON export of the structured records currently supported by HealthSphere. The export is generated on request and is limited to records associated with your account.</p>
          <div className="rounded-lg border border-secondary-200 bg-secondary-50 p-4 text-sm text-secondary-700">
            <p className="font-medium">What is not included</p>
            <p className="mt-1">Original uploaded document files, file attachments, and external records are not included in this JSON export. Download documents individually from the Documents section before relying on this export as a complete archive.</p>
          </div>
          <Button onClick={() => void exportData()} loading={exporting} leftIcon={<Download className="h-4 w-4" />}>Download JSON export</Button>
        </CardContent>
      </Card>

      <Card>
        <CardHeader><CardTitle className="flex items-center gap-2"><ShieldAlert className="h-5 w-5 text-amber-600" /> Important privacy limitations</CardTitle></CardHeader>
        <CardContent className="space-y-2 text-sm text-secondary-600">
          <p>HealthSphere is a project prototype, not a certified healthcare service. It does not claim HIPAA, GDPR, DPDP, SOC 2, or ISO 27001 certification.</p>
          <p>Uploaded documents are encrypted at rest by the application when the storage encryption key is configured. Database records are not field-level encrypted. Production deployment still requires security review, access-control testing, backups, monitoring, and legal review.</p>
          <p>The account action below deactivates the account and invalidates sessions. It does not permanently erase all associated health records, uploaded files, audit events, or backups. A verified erasure workflow is still required before using real patient data.</p>
        </CardContent>
      </Card>

      <Card>
        <CardHeader><CardTitle className="flex items-center gap-2 text-red-700"><Trash2 className="h-5 w-5" /> Deactivate account</CardTitle></CardHeader>
        <CardContent className="space-y-3">
          <p className="text-sm text-secondary-600">This marks your account inactive and revokes active sessions. It is not a permanent data-erasure operation.</p>
          <Button variant="outline" className="border-red-300 text-red-700 hover:bg-red-50" onClick={() => setDeactivateOpen(true)}>Deactivate my account</Button>
        </CardContent>
      </Card>

      <Modal isOpen={deactivateOpen} onClose={() => setDeactivateOpen(false)} title="Confirm account deactivation">
        <form onSubmit={deactivateAccount} className="space-y-4">
          <p className="text-sm text-secondary-600">Enter your password to deactivate this account. Existing health data may remain stored; this action does not perform permanent erasure.</p>
          <Input label="Password" type="password" autoComplete="current-password" required value={password} onChange={e => setPassword(e.target.value)} />
          <div className="flex justify-end gap-2"><Button type="button" variant="outline" onClick={() => setDeactivateOpen(false)}>Cancel</Button><Button type="submit" variant="danger" loading={deactivating}>Deactivate account</Button></div>
        </form>
      </Modal>
    </div>
  );
}
