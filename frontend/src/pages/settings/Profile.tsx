import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowLeft, Save, User } from 'lucide-react';
import { api } from '../../services/api';
import { Button, Card, CardContent, CardHeader, CardTitle, Input, Select } from '../../components/ui';
import { toast } from 'react-hot-toast';

interface ProfileForm {
  name: string;
  phone: string;
  date_of_birth: string;
  gender: string;
  blood_group: string;
  height_cm: string;
  weight_kg: string;
  timezone: string;
  preferred_language: string;
}

const initialForm: ProfileForm = {
  name: '', phone: '', date_of_birth: '', gender: '', blood_group: '', height_cm: '', weight_kg: '', timezone: 'Asia/Kolkata', preferred_language: 'en',
};

const timezones = ['Asia/Kolkata', 'UTC', 'Asia/Dubai', 'Europe/London', 'Europe/Berlin', 'America/New_York', 'America/Los_Angeles', 'Asia/Singapore', 'Asia/Tokyo'];

export function Profile() {
  const [form, setForm] = useState<ProfileForm>(initialForm);
  const [email, setEmail] = useState('');
  const [verified, setVerified] = useState(false);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    let active = true;
    api.getUserProfile().then(data => {
      if (!active) return;
      setEmail(data.email || '');
      setVerified(Boolean(data.is_verified));
      setForm({
        name: data.name || '', phone: data.phone || '', date_of_birth: data.date_of_birth?.slice(0, 10) || '',
        gender: data.gender || '', blood_group: data.blood_group || '', height_cm: data.height_cm == null ? '' : String(data.height_cm),
        weight_kg: data.weight_kg == null ? '' : String(data.weight_kg), timezone: data.timezone || 'Asia/Kolkata',
        preferred_language: data.preferred_language || 'en',
      });
    }).catch((error: any) => toast.error(error.response?.data?.detail || 'Could not load profile')).finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, []);

  const update = (field: keyof ProfileForm, value: string) => setForm(prev => ({ ...prev, [field]: value }));

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!form.name.trim()) { toast.error('Name is required'); return; }
    const height = form.height_cm.trim() ? Number(form.height_cm) : undefined;
    const weight = form.weight_kg.trim() ? Number(form.weight_kg) : undefined;
    if (height !== undefined && (!Number.isFinite(height) || height < 0 || height > 300)) { toast.error('Enter a valid height in centimetres'); return; }
    if (weight !== undefined && (!Number.isFinite(weight) || weight < 0 || weight > 500)) { toast.error('Enter a valid weight in kilograms'); return; }

    setSaving(true);
    try {
      await api.updateUserProfile({
        name: form.name.trim(), phone: form.phone.trim() || null,
        date_of_birth: form.date_of_birth ? `${form.date_of_birth}T00:00:00` : null,
        gender: form.gender || null, blood_group: form.blood_group || null,
        height_cm: height ?? null, weight_kg: weight ?? null,
        timezone: form.timezone, preferred_language: form.preferred_language,
      });
      toast.success('Profile saved');
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Could not save profile');
    } finally { setSaving(false); }
  };

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div className="flex items-center gap-4"><Link to="/settings"><Button variant="ghost" size="sm"><ArrowLeft className="h-4 w-4" /></Button></Link><div><h1 className="text-2xl font-bold text-secondary-900">Personal profile</h1><p className="text-secondary-600">Update the information stored with your account</p></div></div>
      {loading ? <Card><CardContent className="py-12 text-center text-secondary-500">Loading profile…</CardContent></Card> : (
        <form onSubmit={submit} className="space-y-6">
          <Card><CardHeader><CardTitle className="flex items-center gap-2"><User className="h-5 w-5 text-primary-600" /> Account details</CardTitle></CardHeader><CardContent className="space-y-4">
            <Input label="Full name" required maxLength={100} value={form.name} onChange={e => update('name', e.target.value)} />
            <div><Input label="Email address" type="email" value={email} disabled /><p className="mt-1 text-xs text-secondary-500">Email changes are not available from this page. Verification status: {verified ? 'verified' : 'not verified'}.</p></div>
            <Input label="Phone number" type="tel" maxLength={50} value={form.phone} onChange={e => update('phone', e.target.value)} />
          </CardContent></Card>
          <Card><CardHeader><CardTitle>Health profile</CardTitle></CardHeader><CardContent className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <Input label="Date of birth" type="date" max={new Date().toISOString().slice(0, 10)} value={form.date_of_birth} onChange={e => update('date_of_birth', e.target.value)} />
            <Select label="Gender" value={form.gender} onChange={e => update('gender', e.target.value)} options={[{ value: '', label: 'Not specified' }, { value: 'male', label: 'Male' }, { value: 'female', label: 'Female' }, { value: 'other', label: 'Other' }, { value: 'prefer_not_to_say', label: 'Prefer not to say' }]} />
            <Select label="Blood group" value={form.blood_group} onChange={e => update('blood_group', e.target.value)} options={[{ value: '', label: 'Not recorded' }, ...['A+','A-','B+','B-','AB+','AB-','O+','O-'].map(value => ({ value, label: value }))]} />
            <Input label="Height (cm)" type="number" min="0" max="300" step="0.1" value={form.height_cm} onChange={e => update('height_cm', e.target.value)} />
            <Input label="Weight (kg)" type="number" min="0" max="500" step="0.1" value={form.weight_kg} onChange={e => update('weight_kg', e.target.value)} />
          </CardContent></Card>
          <Card><CardHeader><CardTitle>Regional preferences</CardTitle></CardHeader><CardContent className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <Select label="Timezone" value={form.timezone} onChange={e => update('timezone', e.target.value)} options={timezones.map(value => ({ value, label: value.replace(/_/g, ' ') }))} />
            <Select label="Preferred language" value={form.preferred_language} onChange={e => update('preferred_language', e.target.value)} options={[{ value: 'en', label: 'English' }, { value: 'hi', label: 'Hindi' }]} />
          </CardContent></Card>
          <div className="flex justify-end gap-3"><Link to="/settings"><Button type="button" variant="outline">Cancel</Button></Link><Button type="submit" loading={saving} leftIcon={<Save className="h-4 w-4" />}>Save profile</Button></div>
        </form>
      )}
    </div>
  );
}
