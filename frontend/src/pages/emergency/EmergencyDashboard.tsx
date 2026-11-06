import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { Activity, Bell, Heart, Phone, Shield, User } from 'lucide-react';
import { toast } from 'react-hot-toast';
import { api } from '../../services/api';
import { Button, Card, CardContent, CardHeader, CardTitle } from '../../components/ui';
import { formatDate, formatTime } from '../../utils';

type FamilyMember = { id: number; name: string };
type EmergencyContact = { id: number; family_member_id: number; name: string; contact_relationship: string; phone: string; is_primary: boolean };
type MedicalId = { blood_group?: string | null; allergies: string[]; conditions: string[]; medications: string[]; emergency_notes?: string | null };
type SOSEvent = { id: number; family_member_id: number; message?: string | null; location?: string | null; status: string; created_at: string; notified_contacts: number[] };

export function EmergencyDashboard() {
  const [members, setMembers] = useState<FamilyMember[]>([]);
  const [memberId, setMemberId] = useState('');
  const [contacts, setContacts] = useState<EmergencyContact[]>([]);
  const [medicalId, setMedicalId] = useState<MedicalId | null>(null);
  const [events, setEvents] = useState<SOSEvent[]>([]);
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);

  const load = async (familyMemberId?: number) => {
    try {
      const [contactRows, eventRows] = await Promise.all([
        api.getEmergencyContacts(familyMemberId ? { family_member_id: familyMemberId } : undefined),
        api.getSOSEvents(familyMemberId ? { family_member_id: familyMemberId } : undefined),
      ]);
      setContacts(contactRows || []);
      setEvents(eventRows || []);
      if (familyMemberId) {
        setMedicalId((await api.getMedicalId(familyMemberId)) || null);
      } else setMedicalId(null);
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Could not load emergency information');
    } finally { setLoading(false); }
  };

  useEffect(() => {
    (async () => {
      try {
        const family = await api.getFamilyMembers();
        setMembers(family || []);
        if (family?.length) setMemberId(String(family[0].id));
        else await load();
      } catch (error: any) { toast.error(error.response?.data?.detail || 'Could not load family profiles'); setLoading(false); }
    })();
  }, []);

  useEffect(() => { if (memberId) void load(Number(memberId)); }, [memberId]);

  const activeEvents = useMemo(() => events.filter((event) => event.status === 'active').length, [events]);
  const primaryContacts = contacts.filter((contact) => contact.is_primary);
  const completion = medicalId ? [medicalId.blood_group, medicalId.allergies?.length, medicalId.medications?.length, medicalId.conditions?.length, medicalId.emergency_notes].filter(Boolean).length * 20 : 0;
  const selectedMember = members.find((member) => String(member.id) === memberId);

  const handleSOS = async () => {
    if (!memberId) return toast.error('Create a family profile before recording an SOS event');
    if (!window.confirm('Record an SOS event for this family member? This does NOT call emergency services or automatically notify contacts.')) return;
    setSending(true);
    try {
      await api.triggerSOS({ family_member_id: Number(memberId), message: 'SOS event recorded from HealthSphere' });
      toast.success('SOS event recorded. Call your local emergency number directly for immediate help.');
      await load(Number(memberId));
    } catch (error: any) { toast.error(error.response?.data?.detail || 'Could not record SOS event'); }
    finally { setSending(false); }
  };

  if (loading) return <div className="p-6">Loading emergency information…</div>;

  return <div className="space-y-6">
    <div className="flex flex-wrap items-center justify-between gap-3"><div><h1 className="text-2xl font-bold text-secondary-900">Emergency</h1><p className="text-secondary-600">Emergency contacts, medical ID and recorded SOS events.</p></div><div className="flex gap-2"><Link to="/emergency/contacts"><Button variant="outline">Contacts</Button></Link><Link to="/emergency/medical-id"><Button variant="outline">Medical ID</Button></Link></div></div>

    {members.length > 0 && <Card><CardContent className="p-4"><label className="text-sm font-medium">Family profile<select className="mt-1 w-full rounded-lg border border-secondary-300 p-2" value={memberId} onChange={(e) => setMemberId(e.target.value)}>{members.map((member) => <option key={member.id} value={member.id}>{member.name}</option>)}</select></label></CardContent></Card>}

    <Card className="border-red-200 bg-red-50"><CardContent className="space-y-3 p-6 text-center"><div className="text-lg font-semibold text-red-900">SOS event</div><p className="text-sm text-red-800">Records an SOS event in HealthSphere. It does not call emergency services, share live GPS, or send notifications to contacts.</p><Button className="bg-red-600 text-white hover:bg-red-700" onClick={handleSOS} disabled={sending || !memberId}>{sending ? 'Recording…' : 'Record SOS event'}</Button><p className="text-xs text-red-800">For immediate danger, contact local emergency services directly. Do not rely on this feature for dispatch.</p></CardContent></Card>

    {!members.length && <Card><CardContent className="p-6">No family profiles exist yet. Add a profile before saving emergency information.</CardContent></Card>}
    <div className="grid grid-cols-1 gap-4 md:grid-cols-4">
      <Card><CardContent className="p-5"><p className="text-sm text-secondary-500">Emergency contacts</p><p className="mt-1 text-3xl font-bold">{contacts.length}</p></CardContent></Card>
      <Card><CardContent className="p-5"><p className="text-sm text-secondary-500">Primary contacts</p><p className="mt-1 text-3xl font-bold">{primaryContacts.length}</p></CardContent></Card>
      <Card><CardContent className="p-5"><p className="text-sm text-secondary-500">Active SOS events</p><p className="mt-1 text-3xl font-bold">{activeEvents}</p></CardContent></Card>
      <Card><CardContent className="p-5"><p className="text-sm text-secondary-500">Medical ID completeness</p><p className="mt-1 text-3xl font-bold">{completion}%</p></CardContent></Card>
    </div>

    <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
      <Card><CardHeader><CardTitle className="flex items-center gap-2"><User className="h-5 w-5" />Emergency contacts {selectedMember ? `for ${selectedMember.name}` : ''}</CardTitle></CardHeader><CardContent className="space-y-3">
        {contacts.length ? contacts.map((contact) => <div key={contact.id} className="flex items-center justify-between gap-3 rounded-lg border border-secondary-200 p-3"><div><p className="font-medium">{contact.name} {contact.is_primary && <span className="text-xs text-red-600">Primary</span>}</p><p className="text-sm text-secondary-500">{contact.contact_relationship} · {contact.phone}</p></div><a className="text-primary-600" href={`tel:${contact.phone}`} aria-label={`Call ${contact.name}`}><Phone className="h-5 w-5" /></a></div>) : <p className="text-sm text-secondary-500">No emergency contacts for this profile.</p>}
        <Link to="/emergency/contacts" className="inline-block text-sm text-primary-600">Manage contacts</Link>
      </CardContent></Card>
      <Card><CardHeader><CardTitle className="flex items-center gap-2"><Shield className="h-5 w-5" />Medical ID</CardTitle></CardHeader><CardContent>
        {medicalId ? <div className="space-y-2 text-sm"><p><span className="text-secondary-500">Blood group:</span> {medicalId.blood_group || 'Not provided'}</p><p><span className="text-secondary-500">Allergies:</span> {medicalId.allergies?.join(', ') || 'Not listed'}</p><p><span className="text-secondary-500">Conditions:</span> {medicalId.conditions?.join(', ') || 'Not listed'}</p><p><span className="text-secondary-500">Medications:</span> {medicalId.medications?.join(', ') || 'Not listed'}</p><Link to="/emergency/medical-id" className="inline-block pt-2 text-primary-600">Update medical ID</Link></div> : <div><p className="text-sm text-secondary-500">No medical ID exists for this profile.</p><Link to="/emergency/medical-id" className="inline-block pt-2 text-primary-600">Set up medical ID</Link></div>}
      </CardContent></Card>
    </div>

    <Card><CardHeader><CardTitle className="flex items-center gap-2"><Activity className="h-5 w-5" />Recent SOS events</CardTitle></CardHeader><CardContent className="space-y-3">
      {events.slice(0, 8).map((event) => <div key={event.id} className="rounded-lg border border-secondary-200 p-3"><div className="flex flex-wrap items-center justify-between gap-2"><p className="font-medium">Event #{event.id} · <span className="capitalize">{event.status.replace('_', ' ')}</span></p><span className="text-xs text-secondary-500">{formatDate(event.created_at)} {formatTime(event.created_at)}</span></div>{event.message && <p className="mt-1 text-sm text-secondary-600">{event.message}</p>}{event.location && <p className="mt-1 text-xs text-secondary-500">Location: {event.location}</p>}</div>)}
      {!events.length && <p className="text-sm text-secondary-500">No SOS events have been recorded.</p>}
      <Link to="/emergency/sos-events" className="inline-block text-sm text-primary-600">View all events</Link>
    </CardContent></Card>
  </div>;
}
