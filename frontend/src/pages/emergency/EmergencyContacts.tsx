import { useCallback, useEffect, useMemo, useState } from 'react';
import { Plus, Search, Phone, Mail, Trash2, Pencil, Users } from 'lucide-react';
import { toast } from 'react-hot-toast';
import { api } from '../../services/api';
import { Button, Card, CardContent, CardHeader, CardTitle, Input } from '../../components/ui';

type FamilyMember = { id: number; name: string };
type EmergencyContact = {
  id: number;
  family_member_id: number;
  name: string;
  contact_relationship: string;
  phone: string;
  email?: string | null;
  address?: string | null;
  is_primary: boolean;
  can_receive_alerts: boolean;
  can_make_decisions: boolean;
  notes?: string | null;
};

const RELATIONSHIPS = ['Spouse/Partner', 'Parent', 'Child', 'Sibling', 'Grandparent', 'Grandchild', 'Aunt/Uncle', 'Niece/Nephew', 'Cousin', 'Friend', 'Neighbor', 'Caregiver', 'Doctor', 'Other'];
const emptyForm = { family_member_id: '', name: '', contact_relationship: '', phone: '', email: '', address: '', is_primary: false, can_receive_alerts: true, can_make_decisions: false, notes: '' };

export function EmergencyContacts() {
  const [members, setMembers] = useState<FamilyMember[]>([]);
  const [contacts, setContacts] = useState<EmergencyContact[]>([]);
  const [form, setForm] = useState(emptyForm);
  const [editing, setEditing] = useState<number | null>(null);
  const [search, setSearch] = useState('');
  const [showForm, setShowForm] = useState(false);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    try {
      const [family, contactRows] = await Promise.all([api.getFamilyMembers(), api.getEmergencyContacts()]);
      setMembers(family || []);
      setContacts(contactRows || []);
      if (family?.length === 1) {
        setForm((current) => current.family_member_id ? current : ({ ...current, family_member_id: String(family[0].id) }));
      }
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Could not load emergency contacts');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { void load(); }, [load]);

  const memberName = useCallback((id: number) => members.find((member) => member.id === id)?.name || `Family member #${id}`, [members]);
  const filtered = useMemo(() => contacts.filter((contact) => `${contact.name} ${contact.contact_relationship} ${contact.phone} ${memberName(contact.family_member_id)}`.toLowerCase().includes(search.toLowerCase())), [contacts, search, memberName]);

  const startCreate = () => {
    setEditing(null);
    setForm({ ...emptyForm, family_member_id: members.length === 1 ? String(members[0].id) : '' });
    setShowForm(true);
  };

  const startEdit = (contact: EmergencyContact) => {
    setEditing(contact.id);
    setForm({
      family_member_id: String(contact.family_member_id), name: contact.name, contact_relationship: contact.contact_relationship,
      phone: contact.phone, email: contact.email || '', address: contact.address || '', is_primary: contact.is_primary,
      can_receive_alerts: contact.can_receive_alerts, can_make_decisions: contact.can_make_decisions, notes: contact.notes || '',
    });
    setShowForm(true);
  };

  const save = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!editing && !form.family_member_id) return toast.error('Choose the family member this contact is for');
    if (!form.name.trim() || !form.contact_relationship || !form.phone.trim()) return toast.error('Name, relationship and phone are required');
    const payload = {
      name: form.name.trim(), contact_relationship: form.contact_relationship, phone: form.phone.trim(),
      email: form.email.trim() || null, address: form.address.trim() || null, is_primary: form.is_primary,
      can_receive_alerts: form.can_receive_alerts, can_make_decisions: form.can_make_decisions, notes: form.notes.trim() || null,
      ...(!editing ? { family_member_id: Number(form.family_member_id) } : {}),
    };
    try {
      if (editing) await api.updateEmergencyContact(editing, payload);
      else await api.createEmergencyContact(payload);
      toast.success(editing ? 'Emergency contact updated' : 'Emergency contact added');
      setShowForm(false); setEditing(null); setForm(emptyForm); await load();
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Could not save contact');
    }
  };

  const remove = async (id: number) => {
    if (!window.confirm('Delete this emergency contact?')) return;
    try { await api.deleteEmergencyContact(id); toast.success('Contact deleted'); await load(); }
    catch (error: any) { toast.error(error.response?.data?.detail || 'Could not delete contact'); }
  };

  if (loading) return <div className="p-6">Loading emergency contacts…</div>;

  return <div className="space-y-6">
    <div className="flex flex-wrap items-center justify-between gap-3">
      <div><h1 className="text-2xl font-bold text-secondary-900">Emergency Contacts</h1><p className="text-secondary-600">Contacts stored against a family member's profile.</p></div>
      <Button onClick={startCreate} disabled={!members.length}><Plus className="mr-2 h-4 w-4" />Add Contact</Button>
    </div>

    {!members.length && <Card><CardContent className="p-6 text-sm text-secondary-700">Add a family member before creating emergency contacts. Every contact must belong to a family profile.</CardContent></Card>}

    {showForm && <Card>
      <CardHeader><CardTitle>{editing ? 'Edit contact' : 'New emergency contact'}</CardTitle></CardHeader>
      <CardContent><form onSubmit={save} className="grid grid-cols-1 gap-4 md:grid-cols-2">
        {!editing && <label className="text-sm font-medium">Family member<select className="mt-1 w-full rounded-lg border border-secondary-300 p-2" value={form.family_member_id} onChange={(e) => setForm({ ...form, family_member_id: e.target.value })} required><option value="">Select profile</option>{members.map((member) => <option key={member.id} value={member.id}>{member.name}</option>)}</select></label>}
        <label className="text-sm font-medium">Name<Input value={form.name} onChange={(e: any) => setForm({ ...form, name: e.target.value })} required /></label>
        <label className="text-sm font-medium">Relationship<select className="mt-1 w-full rounded-lg border border-secondary-300 p-2" value={form.contact_relationship} onChange={(e) => setForm({ ...form, contact_relationship: e.target.value })} required><option value="">Select relationship</option>{RELATIONSHIPS.map((item) => <option key={item}>{item}</option>)}</select></label>
        <label className="text-sm font-medium">Phone<Input value={form.phone} onChange={(e: any) => setForm({ ...form, phone: e.target.value })} required /></label>
        <label className="text-sm font-medium">Email (optional)<Input type="email" value={form.email} onChange={(e: any) => setForm({ ...form, email: e.target.value })} /></label>
        <label className="text-sm font-medium md:col-span-2">Address (optional)<Input value={form.address} onChange={(e: any) => setForm({ ...form, address: e.target.value })} /></label>
        <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={form.is_primary} onChange={(e) => setForm({ ...form, is_primary: e.target.checked })} />Primary contact</label>
        <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={form.can_receive_alerts} onChange={(e) => setForm({ ...form, can_receive_alerts: e.target.checked })} />May receive alerts (delivery not currently enabled)</label>
        <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={form.can_make_decisions} onChange={(e) => setForm({ ...form, can_make_decisions: e.target.checked })} />Medical decision maker</label>
        <label className="text-sm font-medium md:col-span-2">Notes (optional)<textarea className="mt-1 w-full rounded-lg border border-secondary-300 p-2" rows={2} value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} /></label>
        <div className="flex justify-end gap-2 md:col-span-2"><Button type="button" variant="outline" onClick={() => setShowForm(false)}>Cancel</Button><Button type="submit">{editing ? 'Save changes' : 'Add contact'}</Button></div>
      </form></CardContent>
    </Card>}

    <Card><CardContent className="p-4"><div className="relative max-w-md"><Search className="absolute left-3 top-3 h-4 w-4 text-secondary-400" /><Input className="pl-9" placeholder="Search contacts or family member…" value={search} onChange={(e: any) => setSearch(e.target.value)} /></div></CardContent></Card>
    <div className="space-y-3">
      {filtered.map((contact) => <Card key={contact.id}><CardContent className="flex flex-wrap items-center justify-between gap-4 p-5">
        <div className="min-w-0"><div className="flex flex-wrap items-center gap-2"><h3 className="font-semibold text-secondary-900">{contact.name}</h3>{contact.is_primary && <span className="rounded-full bg-red-100 px-2 py-1 text-xs text-red-700">Primary</span>}<span className="text-sm text-secondary-500">{contact.contact_relationship}</span></div>
          <p className="mt-1 text-xs text-secondary-500">For: {memberName(contact.family_member_id)}</p>
          <div className="mt-2 flex flex-wrap gap-4 text-sm text-secondary-600"><span className="flex items-center gap-1"><Phone className="h-4 w-4" />{contact.phone}</span>{contact.email && <span className="flex items-center gap-1"><Mail className="h-4 w-4" />{contact.email}</span>}</div>
          <p className="mt-2 text-xs text-secondary-500">{contact.can_receive_alerts ? 'Marked as eligible for alerts (automatic sending is not implemented).' : 'Not marked for alerts.'}{contact.can_make_decisions ? ' Medical decision maker.' : ''}</p>
        </div>
        <div className="flex gap-2"><Button size="sm" variant="outline" onClick={() => startEdit(contact)}><Pencil className="mr-1 h-4 w-4" />Edit</Button><Button size="sm" variant="outline" onClick={() => remove(contact.id)}><Trash2 className="mr-1 h-4 w-4" />Delete</Button></div>
      </CardContent></Card>)}
      {!filtered.length && <Card><CardContent className="p-10 text-center text-secondary-500"><Users className="mx-auto mb-3 h-8 w-8" />{contacts.length ? 'No contacts match your search.' : 'No emergency contacts have been added.'}</CardContent></Card>}
    </div>
  </div>;
}
