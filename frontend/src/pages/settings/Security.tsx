import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ArrowLeft, KeyRound, Laptop, LogOut, Shield, Trash2 } from 'lucide-react';
import { api } from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import { Badge, Button, Card, CardContent, CardHeader, CardTitle, Input, Modal } from '../../components/ui';
import { toast } from 'react-hot-toast';
import { formatDate, formatTime } from '../../utils';

interface Session {
  id: number;
  user_id: number;
  user_agent?: string | null;
  ip_address?: string | null;
  created_at: string;
  last_used_at?: string | null;
  expires_at: string;
  is_active: boolean;
  current: boolean;
}

export function Security() {
  const navigate = useNavigate();
  const { logout } = useAuth();
  const [sessions, setSessions] = useState<Session[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [passwordModalOpen, setPasswordModalOpen] = useState(false);
  const [passwordForm, setPasswordForm] = useState({ current_password: '', new_password: '', confirm_password: '' });

  const loadSessions = async () => {
    try {
      const result = await api.getActiveSessions();
      setSessions(result?.items ?? []);
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Could not load active sessions');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { void loadSessions(); }, []);

  const changePassword = async (event: React.FormEvent) => {
    event.preventDefault();
    if (passwordForm.new_password !== passwordForm.confirm_password) {
      toast.error('The new passwords do not match');
      return;
    }
    setSaving(true);
    try {
      await api.changePassword(passwordForm.current_password, passwordForm.new_password, passwordForm.confirm_password);
      toast.success('Password changed. Sign in again with your new password.');
      setPasswordModalOpen(false);
      setPasswordForm({ current_password: '', new_password: '', confirm_password: '' });
      await logout();
      navigate('/login', { replace: true });
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Password change failed');
    } finally {
      setSaving(false);
    }
  };

  const revokeSession = async (session: Session) => {
    if (session.current) return;
    if (!window.confirm('Sign out this session?')) return;
    try {
      await api.revokeSession(String(session.id));
      toast.success('Session revoked');
      await loadSessions();
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Could not revoke session');
    }
  };

  const revokeAllSessions = async () => {
    if (!window.confirm('This signs out every active session, including this browser. Continue?')) return;
    try {
      await api.revokeAllSessions();
      await logout();
      navigate('/login', { replace: true });
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Could not sign out all sessions');
    }
  };

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div className="flex items-center gap-4">
        <Link to="/settings"><Button variant="ghost" size="sm"><ArrowLeft className="h-4 w-4" /></Button></Link>
        <div><h1 className="text-2xl font-bold text-secondary-900">Security</h1><p className="text-secondary-600">Manage your password and signed-in sessions</p></div>
      </div>

      <Card>
        <CardHeader><CardTitle className="flex items-center gap-2"><KeyRound className="h-5 w-5 text-primary-600" /> Password</CardTitle></CardHeader>
        <CardContent className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <p className="max-w-xl text-sm text-secondary-600">Use a unique password. Changing it revokes existing sessions, so you will need to sign in again.</p>
          <Button onClick={() => setPasswordModalOpen(true)}>Change password</Button>
        </CardContent>
      </Card>

      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle className="flex items-center gap-2"><Laptop className="h-5 w-5 text-primary-600" /> Active sessions</CardTitle>
          <Badge variant="outline">{sessions.length} active</Badge>
        </CardHeader>
        <CardContent className="space-y-4">
          {loading ? <p className="py-6 text-center text-secondary-500">Loading sessions…</p> : sessions.length === 0 ? <p className="py-6 text-center text-secondary-500">No active sessions were returned.</p> : (
            <div className="divide-y divide-secondary-100">
              {sessions.map(session => (
                <div key={session.id} className="flex flex-col gap-3 py-4 sm:flex-row sm:items-center sm:justify-between">
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <p className="font-medium text-secondary-900">{session.user_agent || 'Unknown browser or device'}</p>
                      {session.current && <Badge variant="success">This session</Badge>}
                    </div>
                    <p className="mt-1 text-sm text-secondary-500">IP: {session.ip_address || 'Not recorded'}</p>
                    <p className="text-sm text-secondary-500">Started {formatDate(session.created_at)} at {formatTime(session.created_at)} · Last used {session.last_used_at ? `${formatDate(session.last_used_at)} ${formatTime(session.last_used_at)}` : 'Not recorded'}</p>
                    <p className="text-xs text-secondary-400">Expires {formatDate(session.expires_at)}</p>
                  </div>
                  <Button size="sm" variant="outline" disabled={session.current} onClick={() => void revokeSession(session)} leftIcon={<Trash2 className="h-4 w-4" />}>Revoke</Button>
                </div>
              ))}
            </div>
          )}
          <div className="flex flex-col gap-3 border-t border-secondary-200 pt-4 sm:flex-row sm:items-center sm:justify-between">
            <p className="text-sm text-secondary-500">Revoking all sessions also signs you out of this browser.</p>
            <Button variant="outline" onClick={() => void revokeAllSessions()} leftIcon={<LogOut className="h-4 w-4" />}>Sign out all sessions</Button>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader><CardTitle className="flex items-center gap-2"><Shield className="h-5 w-5 text-primary-600" /> Security limitations</CardTitle></CardHeader>
        <CardContent className="space-y-2 text-sm text-secondary-600">
          <p>Two-factor authentication is not implemented in this version and is intentionally not shown as an available setting.</p>
          <p>Session records show the IP address and user-agent provided by the connecting client. These values are not a verified device identity or physical location.</p>
        </CardContent>
      </Card>

      <Modal isOpen={passwordModalOpen} onClose={() => setPasswordModalOpen(false)} title="Change password">
        <form onSubmit={changePassword} className="space-y-4">
          <Input label="Current password" type="password" autoComplete="current-password" required value={passwordForm.current_password} onChange={e => setPasswordForm(prev => ({ ...prev, current_password: e.target.value }))} />
          <Input label="New password" type="password" autoComplete="new-password" minLength={11} required value={passwordForm.new_password} onChange={e => setPasswordForm(prev => ({ ...prev, new_password: e.target.value }))} />
          <Input label="Confirm new password" type="password" autoComplete="new-password" minLength={11} required value={passwordForm.confirm_password} onChange={e => setPasswordForm(prev => ({ ...prev, confirm_password: e.target.value }))} />
          <p className="text-xs text-secondary-500">Use at least 11 characters, including upper- and lowercase letters, a number, and a special character.</p>
          <div className="flex justify-end gap-2"><Button type="button" variant="outline" onClick={() => setPasswordModalOpen(false)}>Cancel</Button><Button type="submit" loading={saving}>Change password</Button></div>
        </form>
      </Modal>
    </div>
  );
}
