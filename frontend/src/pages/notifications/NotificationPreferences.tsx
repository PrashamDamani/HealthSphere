import { useEffect, useState } from 'react';
import { Bell, Save } from 'lucide-react';
import { toast } from 'react-hot-toast';
import { api } from '../../services/api';
import { Button, Card, CardContent, CardHeader, CardTitle } from '../../components/ui';

type Preferences = {
  email_enabled: boolean; push_enabled: boolean; in_app_enabled: boolean; sms_enabled: boolean;
  medication_reminders: boolean; missed_medication_alerts: boolean; appointment_reminders: boolean;
  follow_up_reminders: boolean; document_processing_updates: boolean; family_care_alerts: boolean;
  account_security_alerts: boolean; emergency_sos_alerts: boolean; health_updates: boolean;
  wellness_reminders: boolean; vaccination_reminders: boolean; screening_reminders: boolean;
  quiet_hours_start: string; quiet_hours_end: string; timezone: string; digest_enabled: boolean;
  digest_frequency: string; digest_time: string;
};

const defaults: Preferences = {
  email_enabled: true, push_enabled: true, in_app_enabled: true, sms_enabled: false,
  medication_reminders: true, missed_medication_alerts: true, appointment_reminders: true,
  follow_up_reminders: true, document_processing_updates: true, family_care_alerts: true,
  account_security_alerts: true, emergency_sos_alerts: true, health_updates: true,
  wellness_reminders: false, vaccination_reminders: true, screening_reminders: true,
  quiet_hours_start: '', quiet_hours_end: '', timezone: 'Asia/Kolkata', digest_enabled: false,
  digest_frequency: 'daily', digest_time: '08:00',
};

const channelFields: Array<[keyof Preferences, string, string]> = [
  ['email_enabled', 'Email', 'Allow email notifications'],
  ['sms_enabled', 'SMS', 'Allow text-message notifications (requires a configured SMS provider)'],
  ['push_enabled', 'Push', 'Allow push notifications (requires a configured push provider)'],
  ['in_app_enabled', 'In-app', 'Allow notifications inside HealthSphere'],
];
const categoryFields: Array<[keyof Preferences, string]> = [
  ['medication_reminders', 'Medication reminders'], ['missed_medication_alerts', 'Missed medication alerts'],
  ['appointment_reminders', 'Appointment reminders'], ['follow_up_reminders', 'Follow-up reminders'],
  ['document_processing_updates', 'Document processing updates'], ['family_care_alerts', 'Family care alerts'],
  ['account_security_alerts', 'Account security alerts'], ['emergency_sos_alerts', 'Emergency SOS alerts'],
  ['health_updates', 'Health updates'], ['wellness_reminders', 'Wellness reminders'],
  ['vaccination_reminders', 'Vaccination reminders'], ['screening_reminders', 'Screening reminders'],
];

export function NotificationPreferences() {
  const [form, setForm] = useState<Preferences>(defaults);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    (async () => {
      try {
        const rows = await api.getNotificationPreferences();
        if (rows?.[0]) setForm({ ...defaults, ...rows[0] });
      } catch (error: any) { toast.error(error.response?.data?.detail || 'Could not load notification preferences'); }
      finally { setLoading(false); }
    })();
  }, []);

  const toggle = (field: keyof Preferences) => setForm((previous) => ({ ...previous, [field]: !previous[field] }));
  const save = async (event: React.FormEvent) => {
    event.preventDefault(); setSaving(true);
    try {
      await api.updateNotificationPreference({
        ...form,
        quiet_hours_start: form.quiet_hours_start || null,
        quiet_hours_end: form.quiet_hours_end || null,
        digest_time: form.digest_time || '08:00',
      });
      toast.success('Notification preferences saved');
    } catch (error: any) { toast.error(error.response?.data?.detail || 'Could not save preferences'); }
    finally { setSaving(false); }
  };

  if (loading) return <div className="p-6">Loading notification preferences…</div>;
  return <div className="mx-auto max-w-3xl space-y-6">
    <div><h1 className="text-2xl font-bold text-secondary-900">Notification Preferences</h1><p className="text-secondary-600">Choose which notifications you prefer. Delivery depends on the email, SMS or push providers configured by the administrator.</p></div>
    <form onSubmit={save} className="space-y-6">
      <Card><CardHeader><CardTitle className="flex items-center gap-2"><Bell className="h-5 w-5" />Delivery channels</CardTitle></CardHeader><CardContent className="grid gap-4 sm:grid-cols-2">{channelFields.map(([field, label, description]) => <label key={String(field)} className="flex items-start gap-3 rounded-lg border border-secondary-200 p-3"><input type="checkbox" className="mt-1" checked={Boolean(form[field])} onChange={() => toggle(field)} /><span><span className="block font-medium">{label}</span><span className="block text-xs text-secondary-500">{description}</span></span></label>)}</CardContent></Card>
      <Card><CardHeader><CardTitle>Notification categories</CardTitle></CardHeader><CardContent className="grid gap-3 sm:grid-cols-2">{categoryFields.map(([field, label]) => <label key={String(field)} className="flex items-center gap-3 rounded-lg border border-secondary-200 p-3 text-sm"><input type="checkbox" checked={Boolean(form[field])} onChange={() => toggle(field)} />{label}</label>)}</CardContent></Card>
      <Card><CardHeader><CardTitle>Quiet hours and digest</CardTitle></CardHeader><CardContent className="grid gap-4 sm:grid-cols-2">
        <label className="text-sm font-medium">Quiet hours start<input type="time" className="mt-1 w-full rounded-lg border border-secondary-300 p-2" value={form.quiet_hours_start || ''} onChange={(e) => setForm({ ...form, quiet_hours_start: e.target.value })} /></label>
        <label className="text-sm font-medium">Quiet hours end<input type="time" className="mt-1 w-full rounded-lg border border-secondary-300 p-2" value={form.quiet_hours_end || ''} onChange={(e) => setForm({ ...form, quiet_hours_end: e.target.value })} /></label>
        <label className="text-sm font-medium">Timezone<input className="mt-1 w-full rounded-lg border border-secondary-300 p-2" value={form.timezone} onChange={(e) => setForm({ ...form, timezone: e.target.value })} required /></label>
        <label className="text-sm font-medium">Digest frequency<select className="mt-1 w-full rounded-lg border border-secondary-300 p-2" value={form.digest_frequency} onChange={(e) => setForm({ ...form, digest_frequency: e.target.value })}><option value="daily">Daily</option><option value="weekly">Weekly</option></select></label>
        <label className="flex items-center gap-2 text-sm sm:col-span-2"><input type="checkbox" checked={form.digest_enabled} onChange={() => toggle('digest_enabled')} />Enable notification digest</label>
        <label className="text-sm font-medium">Digest time<input type="time" className="mt-1 w-full rounded-lg border border-secondary-300 p-2" value={form.digest_time} onChange={(e) => setForm({ ...form, digest_time: e.target.value })} /></label>
      </CardContent></Card>
      <div className="flex justify-end"><Button type="submit" disabled={saving}><Save className="mr-2 h-4 w-4" />{saving ? 'Saving…' : 'Save preferences'}</Button></div>
    </form>
  </div>;
}
