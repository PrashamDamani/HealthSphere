import { useEffect, useState } from 'react';
import { CheckCircle, Printer, Shield } from 'lucide-react';
import { toast } from 'react-hot-toast';
import { api } from '../../services/api';
import { Button, Card, CardContent, CardHeader, CardTitle, Input } from '../../components/ui';

type FamilyMember = { id: number; name: string };
type MedicalIdRecord = {
  id: number; family_member_id: number; blood_group?: string | null; blood_group_verified: boolean;
  allergies: string[]; medications: string[]; conditions: string[]; emergency_notes?: string | null;
  organ_donor?: boolean | null; advance_directive?: boolean | null; physician_name?: string | null;
  physician_phone?: string | null; preferred_hospital?: string | null; insurance_provider?: string | null;
  insurance_policy_number?: string | null; is_active: boolean;
};
const bloodGroups = ['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-'];
const blank = { blood_group: '', allergies: '', medications: '', conditions: '', emergency_notes: '', organ_donor: '', advance_directive: '', physician_name: '', physician_phone: '', preferred_hospital: '', insurance_provider: '', insurance_policy_number: '' };

export function MedicalId() {
  const [members, setMembers] = useState<FamilyMember[]>([]);
  const [memberId, setMemberId] = useState('');
  const [record, setRecord] = useState<MedicalIdRecord | null>(null);
  const [form, setForm] = useState(blank);
  const [editing, setEditing] = useState(false);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    (async () => {
      try {
        const family = await api.getFamilyMembers();
        setMembers(family || []);
        if (family?.length) setMemberId(String(family[0].id));
      } catch (error: any) { toast.error(error.response?.data?.detail || 'Could not load family profiles'); }
      finally { setLoading(false); }
    })();
  }, []);

  const load = async (id: string) => {
    if (!id) { setRecord(null); setForm(blank); return; }
    setLoading(true);
    try {
      const data = await api.getMedicalId(Number(id));
      if (!data) {
        setRecord(null);
        setForm(blank);
        return;
      }
      setRecord(data);
      setForm({
        blood_group: data.blood_group || '', allergies: (data.allergies || []).join(', '), medications: (data.medications || []).join(', '),
        conditions: (data.conditions || []).join(', '), emergency_notes: data.emergency_notes || '',
        organ_donor: data.organ_donor == null ? '' : String(data.organ_donor), advance_directive: data.advance_directive == null ? '' : String(data.advance_directive),
        physician_name: data.physician_name || '', physician_phone: data.physician_phone || '', preferred_hospital: data.preferred_hospital || '',
        insurance_provider: data.insurance_provider || '', insurance_policy_number: data.insurance_policy_number || '',
      });
    } catch (error: any) {
      if (error.response?.status === 404) { setRecord(null); setForm(blank); }
      else toast.error(error.response?.data?.detail || 'Could not load medical ID');
    } finally { setLoading(false); }
  };

  useEffect(() => { if (memberId) void load(memberId); }, [memberId]);

  const save = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!memberId) return toast.error('Choose a family profile');
    setSaving(true);
    const list = (value: string) => value.split(',').map((item) => item.trim()).filter(Boolean);
    const optionalBoolean = (value: string) => value === '' ? null : value === 'true';
    const payload = {
      ...(record ? {} : { family_member_id: Number(memberId) }),
      blood_group: form.blood_group || null, allergies: list(form.allergies), medications: list(form.medications), conditions: list(form.conditions),
      emergency_notes: form.emergency_notes.trim() || null, organ_donor: optionalBoolean(form.organ_donor), advance_directive: optionalBoolean(form.advance_directive),
      physician_name: form.physician_name.trim() || null, physician_phone: form.physician_phone.trim() || null,
      preferred_hospital: form.preferred_hospital.trim() || null, insurance_provider: form.insurance_provider.trim() || null,
      insurance_policy_number: form.insurance_policy_number.trim() || null,
    };
    try {
      if (record) await api.updateMedicalId(record.id, payload);
      else await api.createMedicalId(payload);
      toast.success('Medical ID saved'); setEditing(false); await load(memberId);
    } catch (error: any) { toast.error(error.response?.data?.detail || 'Could not save medical ID'); }
    finally { setSaving(false); }
  };

  if (loading && !members.length) return <div className="p-6">Loading medical ID…</div>;

  return <div className="mx-auto max-w-4xl space-y-6">
    <div className="flex flex-wrap items-center justify-between gap-3"><div><h1 className="text-2xl font-bold text-secondary-900">Emergency Medical ID</h1><p className="text-secondary-600">Key medical information saved for a selected family profile.</p></div>{!editing && record && <Button variant="outline" onClick={() => window.print()}><Printer className="mr-2 h-4 w-4" />Print</Button>}</div>
    {!members.length ? <Card><CardContent className="p-6">Create a family profile before setting up a medical ID.</CardContent></Card> : <>
      <Card><CardContent className="p-4"><label className="text-sm font-medium">Family profile<select className="mt-1 w-full rounded-lg border border-secondary-300 p-2" value={memberId} onChange={(e) => { setMemberId(e.target.value); setEditing(false); }}><option value="">Select profile</option>{members.map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}</select></label></CardContent></Card>
      {loading ? <Card><CardContent className="p-8">Loading profile…</CardContent></Card> : editing ? <Card><CardHeader><CardTitle>{record ? 'Edit medical ID' : 'Create medical ID'}</CardTitle></CardHeader><CardContent><form onSubmit={save} className="grid grid-cols-1 gap-4 md:grid-cols-2">
        <label className="text-sm font-medium">Blood group<select className="mt-1 w-full rounded-lg border border-secondary-300 p-2" value={form.blood_group} onChange={(e) => setForm({ ...form, blood_group: e.target.value })}><option value="">Not specified</option>{bloodGroups.map((b) => <option key={b}>{b}</option>)}</select></label>
        <label className="text-sm font-medium">Organ donor<select className="mt-1 w-full rounded-lg border border-secondary-300 p-2" value={form.organ_donor} onChange={(e) => setForm({ ...form, organ_donor: e.target.value })}><option value="">Not specified</option><option value="true">Yes</option><option value="false">No</option></select></label>
        <label className="text-sm font-medium">Advance directive<select className="mt-1 w-full rounded-lg border border-secondary-300 p-2" value={form.advance_directive} onChange={(e) => setForm({ ...form, advance_directive: e.target.value })}><option value="">Not specified</option><option value="true">Yes</option><option value="false">No</option></select></label>
        <label className="text-sm font-medium">Allergies (comma-separated)<Input value={form.allergies} onChange={(e: any) => setForm({ ...form, allergies: e.target.value })} /></label>
        <label className="text-sm font-medium">Current medications (comma-separated)<Input value={form.medications} onChange={(e: any) => setForm({ ...form, medications: e.target.value })} /></label>
        <label className="text-sm font-medium">Medical conditions (comma-separated)<Input value={form.conditions} onChange={(e: any) => setForm({ ...form, conditions: e.target.value })} /></label>
        <label className="text-sm font-medium">Physician name<Input value={form.physician_name} onChange={(e: any) => setForm({ ...form, physician_name: e.target.value })} /></label>
        <label className="text-sm font-medium">Physician phone<Input value={form.physician_phone} onChange={(e: any) => setForm({ ...form, physician_phone: e.target.value })} /></label>
        <label className="text-sm font-medium">Preferred hospital<Input value={form.preferred_hospital} onChange={(e: any) => setForm({ ...form, preferred_hospital: e.target.value })} /></label>
        <label className="text-sm font-medium">Insurance provider<Input value={form.insurance_provider} onChange={(e: any) => setForm({ ...form, insurance_provider: e.target.value })} /></label>
        <label className="text-sm font-medium">Insurance policy number<Input value={form.insurance_policy_number} onChange={(e: any) => setForm({ ...form, insurance_policy_number: e.target.value })} /></label>
        <label className="text-sm font-medium md:col-span-2">Emergency notes<textarea rows={3} className="mt-1 w-full rounded-lg border border-secondary-300 p-2" value={form.emergency_notes} onChange={(e) => setForm({ ...form, emergency_notes: e.target.value })} /></label>
        <div className="flex justify-end gap-2 md:col-span-2"><Button type="button" variant="outline" onClick={() => { setEditing(false); void load(memberId); }}>Cancel</Button><Button type="submit" disabled={saving}>{saving ? 'Saving…' : 'Save medical ID'}</Button></div>
      </form></CardContent></Card> : <Card><CardHeader><CardTitle className="flex items-center gap-2"><Shield className="h-5 w-5" />Medical information</CardTitle></CardHeader><CardContent>
        {record ? <div className="space-y-4"><div className="rounded-lg bg-secondary-50 p-4"><p className="text-xs text-secondary-500">Blood group (not independently verified)</p><p className="text-2xl font-bold">{record.blood_group || 'Not provided'}</p>{record.blood_group_verified && <span className="mt-1 inline-flex items-center gap-1 text-xs text-green-700"><CheckCircle className="h-3 w-3" />Verified</span>}</div>
          <div className="grid grid-cols-1 gap-3 md:grid-cols-2">{[['Allergies', record.allergies], ['Medications', record.medications], ['Conditions', record.conditions]].map(([title, values]) => <div key={String(title)} className="rounded-lg border border-secondary-200 p-3"><p className="text-sm text-secondary-500">{title}</p><p className="font-medium">{(values as string[]).length ? (values as string[]).join(', ') : 'Not listed'}</p></div>)}</div>
          <div className="grid grid-cols-1 gap-3 md:grid-cols-2 text-sm"><p><span className="text-secondary-500">Organ donor:</span> {record.organ_donor == null ? 'Not specified' : record.organ_donor ? 'Yes' : 'No'}</p><p><span className="text-secondary-500">Advance directive:</span> {record.advance_directive == null ? 'Not specified' : record.advance_directive ? 'Yes' : 'No'}</p><p><span className="text-secondary-500">Physician:</span> {record.physician_name || 'Not specified'} {record.physician_phone || ''}</p><p><span className="text-secondary-500">Preferred hospital:</span> {record.preferred_hospital || 'Not specified'}</p><p><span className="text-secondary-500">Insurance:</span> {record.insurance_provider || 'Not specified'} {record.insurance_policy_number || ''}</p></div>
          {record.emergency_notes && <div className="rounded-lg bg-yellow-50 p-3"><p className="text-xs font-medium text-yellow-800">Emergency notes</p><p className="text-sm text-yellow-900">{record.emergency_notes}</p></div>}
          <p className="text-xs text-secondary-500">Keep this information current and verify it with a qualified healthcare professional. It is not an emergency dispatch or public medical-record service.</p>
        </div> : <p className="py-5 text-secondary-600">No medical ID saved for this family member.</p>}
        <div className="mt-5 flex justify-end"><Button onClick={() => setEditing(true)}>{record ? 'Edit medical ID' : 'Create medical ID'}</Button></div>
      </CardContent></Card>}
    </>}
  </div>;
}
