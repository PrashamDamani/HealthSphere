import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Users, UserPlus, Shield, MoreVertical, Edit2, Trash2 } from 'lucide-react';
import { api } from '../../services/api';
import { Card, CardContent, CardHeader, CardTitle, Badge, Button, Modal, Input } from '../../components/ui';
import { toast } from 'react-hot-toast';
import { getInitials } from '../../utils';

interface FamilyMember {
  id: string;
  name: string;
  email: string;
  role: 'patient' | 'caretaker' | 'family';
  relationship: string;
  permissions: { view: boolean; medication: boolean; health_records: boolean; caretaker: boolean };
  avatar_url?: string;
  date_of_birth?: string;
  gender?: string;
  blood_type?: string;
  is_primary: boolean;
  joined_at?: string;
}

export function FamilyMembers() {
  const [members, setMembers] = useState<FamilyMember[]>([]);
  const [loading, setLoading] = useState(true);
  const [editModalOpen, setEditModalOpen] = useState(false);
  const [editingMember, setEditingMember] = useState<FamilyMember | null>(null);
  const [editForm, setEditForm] = useState({ relationship: '', permissions: { view: true, medication: false, health_records: false, caretaker: false } });

  useEffect(() => {
    loadMembers();
  }, []);

  const loadMembers = async () => {
    try {
      const res = await api.getFamilyMembers() as FamilyMember[];
      setMembers(res);
    } catch (error) {
      toast.error('Failed to load members');
    } finally {
      setLoading(false);
    }
  };

  const handleEdit = (member: FamilyMember) => {
    setEditingMember(member);
    setEditForm({
      relationship: member.relationship,
      permissions: member.permissions,
    });
    setEditModalOpen(true);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingMember) return;
    try {
      await api.updateFamilyMember(parseInt(editingMember.id, 10), editForm);
      toast.success('Member updated');
      setEditModalOpen(false);
      loadMembers();
    } catch (error) {
      toast.error('Failed to update member');
    }
  };

  const handleRemove = async (memberId: string) => {
    if (!confirm('Remove this family member? This action cannot be undone.')) return;
    try {
      await api.deleteFamilyMember(parseInt(memberId, 10));
      toast.success('Member removed');
      loadMembers();
    } catch (error) {
      toast.error('Failed to remove member');
    }
  };

  const getRoleBadge = (role: string) => {
    switch (role) {
      case 'patient': return <Badge variant="primary">Patient</Badge>;
      case 'caretaker': return <Badge variant="success">Caretaker</Badge>;
      case 'family': return <Badge variant="secondary">Family</Badge>;
      default: return <Badge variant="outline">{role}</Badge>;
    }
  };

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-secondary-900">Family Members</h1>
            <p className="text-secondary-600">View and manage all family members</p>
          </div>
          <Button variant="outline" disabled>Add Member</Button>
        </div>
        <Card className="animate-pulse"><CardContent className="h-64" /></Card>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-secondary-900">Family Members</h1>
          <p className="text-secondary-600">View and manage all family members ({members.length})</p>
        </div>
        <Link to="/family">
          <Button variant="outline" leftIcon={<Users className="w-4 h-4" />}>Back to Family</Button>
        </Link>
      </div>

      <Card>
        <CardContent className="p-0">
          {members.length === 0 ? (
            <div className="text-center py-16">
              <Users className="w-16 h-16 text-secondary-300 mx-auto mb-4" />
              <h3 className="text-lg font-medium text-secondary-900 mb-2">No family members</h3>
              <p className="text-secondary-600 mb-4">Invite family members to start sharing health information</p>
              <Link to="/family"><Button leftIcon={<UserPlus className="w-4 h-4" />}>Invite Members</Button></Link>
            </div>
          ) : (
            <div className="divide-y divide-secondary-200">
              {members.map((member) => (
                <div key={member.id} className="p-6 hover:bg-secondary-50 transition-colors">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-4">
                      <div className="w-14 h-14 rounded-full bg-primary-100 flex items-center justify-center text-primary-700 font-semibold text-lg">
                        {member.avatar_url ? <img src={member.avatar_url} alt="" className="w-14 h-14 rounded-full" /> : getInitials(member.name)}
                      </div>
                      <div>
                        <div className="flex items-center gap-3">
                          <h3 className="text-lg font-semibold text-secondary-900">{member.name}</h3>
                          {member.is_primary && <Badge variant="primary">Primary Account</Badge>}
                          {getRoleBadge(member.role)}
                        </div>
                        <p className="text-secondary-500">{member.email}</p>
                        <p className="text-sm text-secondary-400">{member.relationship} • Joined {member.joined_at ? new Date(member.joined_at).toLocaleDateString() : 'recently'}</p>
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      <Link to={`/family/permissions/${member.id}`}>
                        <Button variant="ghost" size="sm" className="gap-1" leftIcon={<Shield className="w-4 h-4" />}>Permissions</Button>
                      </Link>
                      <Button variant="ghost" size="sm" onClick={() => handleEdit(member)} className="gap-1" leftIcon={<Edit2 className="w-4 h-4" />}>Edit</Button>
                      <Button variant="ghost" size="sm" className="text-danger-600 hover:bg-danger-50" onClick={() => handleRemove(member.id)} leftIcon={<Trash2 className="w-4 h-4" />}>Remove</Button>
                    </div>
                  </div>

                  <div className="mt-4 pt-4 border-t border-secondary-200 grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                    <div>
                      <p className="text-secondary-400">Permissions</p>
                      <div className="flex flex-wrap gap-1 mt-1">
                        {member.permissions.view && <Badge variant="outline" className="text-xs">View</Badge>}
                        {member.permissions.medication && <Badge variant="outline" className="text-xs">Meds</Badge>}
                        {member.permissions.health_records && <Badge variant="outline" className="text-xs">Records</Badge>}
                        {member.permissions.caretaker && <Badge variant="outline" className="text-xs">Caretaker</Badge>}
                      </div>
                    </div>
                    {member.date_of_birth && (
                      <div>
                        <p className="text-secondary-400">Date of Birth</p>
                        <p className="font-medium">{new Date(member.date_of_birth).toLocaleDateString()}</p>
                      </div>
                    )}
                    {member.gender && (
                      <div>
                        <p className="text-secondary-400">Gender</p>
                        <p className="font-medium capitalize">{member.gender}</p>
                      </div>
                    )}
                    {member.blood_type && (
                      <div>
                        <p className="text-secondary-400">Blood Type</p>
                        <p className="font-medium">{member.blood_type}</p>
                      </div>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Edit Modal */}
      <Modal
        isOpen={editModalOpen}
        onClose={() => { setEditModalOpen(false); setEditingMember(null); }}
        title="Edit Family Member"
        description={`Update ${editingMember?.name}'s relationship and permissions`}
      >
        <form onSubmit={handleSave} className="space-y-4">
          <Input
            label="Relationship"
            placeholder="e.g., Mother, Father, Child"
            value={editForm.relationship}
            onChange={(e) => setEditForm(prev => ({ ...prev, relationship: e.target.value }))}
          />
          <fieldset className="space-y-2">
            <legend className="text-sm font-medium text-secondary-700">Permissions</legend>
            <div className="grid grid-cols-2 gap-3">
              {[
                { key: 'view', label: 'View Health Data' },
                { key: 'medication', label: 'Manage Medications' },
                { key: 'health_records', label: 'Access Health Records' },
                { key: 'caretaker', label: 'Full Caretaker Access' },
              ].map((perm) => (
                <label key={perm.key} className="flex items-center gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={editForm.permissions[perm.key as keyof typeof editForm.permissions]}
                    onChange={(e) => setEditForm(prev => ({ ...prev, permissions: { ...prev.permissions, [perm.key]: e.target.checked } }))}
                    className="w-4 h-4 rounded border-secondary-300 text-primary-600 focus:ring-primary-500"
                  />
                  <span className="text-sm text-secondary-700">{perm.label}</span>
                </label>
              ))}
            </div>
          </fieldset>
          <div className="flex justify-end gap-3 pt-4">
            <Button type="button" variant="outline" onClick={() => { setEditModalOpen(false); setEditingMember(null); }}>Cancel</Button>
            <Button type="submit">Save Changes</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}