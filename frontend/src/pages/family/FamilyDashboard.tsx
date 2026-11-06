import { FormEvent, useCallback, useEffect, useState } from 'react';
import { Users, UserPlus, Trash2, CalendarDays, Droplets, RefreshCw } from 'lucide-react';
import { api } from '../../services/api';
import { Card, CardContent, CardHeader, CardTitle, Badge, Button } from '../../components/ui';
import { toast } from 'react-hot-toast';
import { formatDate, getInitials } from '../../utils';

interface FamilyMember {
  id: number;
  user_id: number;
  name: string;
  date_of_birth?: string | null;
  gender?: string | null;
  blood_group?: string | null;
  family_relationship: string;
  height_cm?: number | null;
  weight_kg?: number | null;
  medical_notes?: string | null;
  is_active: boolean;
  created_at: string;
}

const emptyForm = {
  name: '', family_relationship: 'child', date_of_birth: '', gender: '',
  blood_group: '', height_cm: '', weight_kg: '', medical_notes: '',
};

export function FamilyDashboard() {
  const [members, setMembers] = useState<FamilyMember[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState(emptyForm);

  const loadMembers = useCallback(async () => {
    try {
      const result = await api.getFamilyMembers();
      setMembers(result as FamilyMember[]);
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Could not load family profiles.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { void loadMembers(); }, [loadMembers]);

  const handleCreate = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!form.name.trim()) {
      toast.error('Enter the family member’s name.');
      return;
    }
    setSaving(true);
    try {
      await api.createFamilyMember({
        name: form.name.trim(),
        family_relationship: form.family_relationship,
        date_of_birth: form.date_of_birth ? new Date(`${form.date_of_birth}T00:00:00`).toISOString() : null,
        gender: form.gender || null,
        blood_group: form.blood_group || null,
        height_cm: form.height_cm ? Number(form.height_cm) : null,
        weight_kg: form.weight_kg ? Number(form.weight_kg) : null,
        medical_notes: form.medical_notes.trim() || null,
      });
      toast.success('Family profile created.');
      setForm(emptyForm);
      setShowForm(false);
      await loadMembers();
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Could not create the family profile.');
    } finally {
      setSaving(false);
    }
  };

  const handleRemove = async (member: FamilyMember) => {
    if (!window.confirm(`Remove ${member.name} from your family profiles?`)) return;
    try {
      await api.deleteFamilyMember(member.id);
      toast.success('Family profile removed.');
      await loadMembers();
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Could not remove this profile.');
    }
  };

  const fieldClass = 'w-full rounded-lg border border-secondary-300 bg-white px-3 py-2 text-sm text-secondary-900 shadow-sm focus:border-primary-500 focus:outline-none focus:ring-2 focus:ring-primary-100';

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-secondary-900">Family health profiles</h1>
          <p className="mt-1 text-secondary-600">Keep each family member’s health information in a separate profile.</p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" onClick={() => void loadMembers()} aria-label="Refresh profiles"><RefreshCw className="h-4 w-4" /></Button>
          <Button leftIcon={<UserPlus className="h-4 w-4" />} onClick={() => setShowForm((open) => !open)}>
            {showForm ? 'Close form' : 'Add family profile'}
          </Button>
        </div>
      </div>

      {showForm && (
        <Card>
          <CardHeader><CardTitle>Add a family profile</CardTitle></CardHeader>
          <CardContent>
            <form className="grid grid-cols-1 gap-4 md:grid-cols-2" onSubmit={handleCreate}>
              <label className="text-sm font-medium text-secondary-700">Full name *
                <input className={fieldClass} required maxLength={100} value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
              </label>
              <label className="text-sm font-medium text-secondary-700">Relationship *
                <select className={fieldClass} value={form.family_relationship} onChange={(e) => setForm({ ...form, family_relationship: e.target.value })}>
                  {['self', 'spouse', 'partner', 'child', 'parent', 'sibling', 'grandparent', 'grandchild', 'other'].map((value) => <option key={value} value={value}>{value.charAt(0).toUpperCase() + value.slice(1)}</option>)}
                </select>
              </label>
              <label className="text-sm font-medium text-secondary-700">Date of birth
                <input type="date" className={fieldClass} value={form.date_of_birth} max={new Date().toISOString().slice(0, 10)} onChange={(e) => setForm({ ...form, date_of_birth: e.target.value })} />
              </label>
              <label className="text-sm font-medium text-secondary-700">Gender
                <select className={fieldClass} value={form.gender} onChange={(e) => setForm({ ...form, gender: e.target.value })}>
                  <option value="">Not specified</option><option value="female">Female</option><option value="male">Male</option><option value="other">Other</option><option value="prefer_not_to_say">Prefer not to say</option>
                </select>
              </label>
              <label className="text-sm font-medium text-secondary-700">Blood group
                <select className={fieldClass} value={form.blood_group} onChange={(e) => setForm({ ...form, blood_group: e.target.value })}>
                  <option value="">Not recorded</option>{['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-'].map((value) => <option key={value}>{value}</option>)}
                </select>
              </label>
              <label className="text-sm font-medium text-secondary-700">Height (cm)
                <input type="number" min="0" max="300" step="0.1" className={fieldClass} value={form.height_cm} onChange={(e) => setForm({ ...form, height_cm: e.target.value })} />
              </label>
              <label className="text-sm font-medium text-secondary-700">Weight (kg)
                <input type="number" min="0" max="500" step="0.1" className={fieldClass} value={form.weight_kg} onChange={(e) => setForm({ ...form, weight_kg: e.target.value })} />
              </label>
              <label className="text-sm font-medium text-secondary-700 md:col-span-2">Medical notes
                <textarea rows={3} maxLength={5000} className={fieldClass} value={form.medical_notes} onChange={(e) => setForm({ ...form, medical_notes: e.target.value })} placeholder="Optional notes relevant to this profile" />
              </label>
              <div className="flex justify-end gap-2 md:col-span-2">
                <Button type="button" variant="outline" onClick={() => setShowForm(false)}>Cancel</Button>
                <Button type="submit" loading={saving} disabled={saving}>Save profile</Button>
              </div>
            </form>
          </CardContent>
        </Card>
      )}

      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle className="flex items-center gap-2"><Users className="h-5 w-5 text-primary-600" />Profiles ({members.length})</CardTitle>
        </CardHeader>
        <CardContent>
          {loading ? <div className="py-12 text-center text-secondary-500">Loading family profiles…</div> : members.length === 0 ? (
            <div className="py-12 text-center">
              <Users className="mx-auto mb-3 h-12 w-12 text-secondary-300" />
              <h3 className="font-semibold text-secondary-900">No family profiles yet</h3>
              <p className="mt-1 text-sm text-secondary-600">Add a separate profile for a child, parent or other family member.</p>
              <Button className="mt-4" onClick={() => setShowForm(true)} leftIcon={<UserPlus className="h-4 w-4" />}>Add first profile</Button>
            </div>
          ) : (
            <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
              {members.map((member) => (
                <div key={member.id} className="flex items-start justify-between rounded-xl border border-secondary-200 p-4">
                  <div className="flex min-w-0 items-start gap-3">
                    <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-primary-100 font-semibold text-primary-700">{getInitials(member.name)}</div>
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-2"><p className="font-semibold text-secondary-900">{member.name}</p>{member.family_relationship === 'self' && <Badge variant="primary">Your profile</Badge>}</div>
                      <p className="mt-1 text-sm capitalize text-secondary-600">{member.family_relationship}</p>
                      <div className="mt-2 flex flex-wrap gap-3 text-xs text-secondary-500">
                        {member.date_of_birth && <span className="inline-flex items-center gap-1"><CalendarDays className="h-3.5 w-3.5" />{formatDate(member.date_of_birth)}</span>}
                        {member.blood_group && <span className="inline-flex items-center gap-1"><Droplets className="h-3.5 w-3.5" />{member.blood_group}</span>}
                      </div>
                    </div>
                  </div>
                  {member.family_relationship !== 'self' && <Button variant="ghost" size="sm" className="text-danger-600" onClick={() => void handleRemove(member)} aria-label={`Remove ${member.name}`}><Trash2 className="h-4 w-4" /></Button>}
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
      <p className="text-xs text-secondary-500">Family profiles are managed under your account. Account-to-account invitations and sharing are not enabled in this version.</p>
    </div>
  );
}
