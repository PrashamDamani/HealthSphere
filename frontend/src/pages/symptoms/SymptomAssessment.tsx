import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ArrowLeft, Heart, Brain, Utensils, Bone, Eye, Ear, Smile, Frown, Plus, ChevronDown, ChevronUp, Save, Loader2 } from 'lucide-react';
import { api } from '../../services/api';
import { Card, CardContent, Badge, Button, Input, Textarea } from '../../components/ui';
import { toast } from 'react-hot-toast';
import { cn } from '../../utils';

const BODY_LOCATIONS = [
  { id: 'head', label: 'Head', icon: Brain },
  { id: 'neck', label: 'Neck', icon: Brain },
  { id: 'chest', label: 'Chest', icon: Heart },
  { id: 'abdomen', label: 'Abdomen', icon: Utensils },
  { id: 'back', label: 'Back', icon: Bone },
  { id: 'arm_left', label: 'Left Arm', icon: Bone },
  { id: 'arm_right', label: 'Right Arm', icon: Bone },
  { id: 'leg_left', label: 'Left Leg', icon: Bone },
  { id: 'leg_right', label: 'Right Leg', icon: Bone },
  { id: 'eye_left', label: 'Left Eye', icon: Eye },
  { id: 'eye_right', label: 'Right Eye', icon: Eye },
  { id: 'ear_left', label: 'Left Ear', icon: Ear },
  { id: 'ear_right', label: 'Right Ear', icon: Ear },
  { id: 'throat', label: 'Throat', icon: Brain },
  { id: 'general', label: 'General/Whole Body', icon: Smile },
  { id: 'lungs', label: 'Lungs/Chest', icon: Heart },
];

const COMMON_SYMPTOMS = [
  'Headache', 'Fever', 'Cough', 'Fatigue', 'Nausea', 'Dizziness',
  'Shortness of breath', 'Chest pain', 'Abdominal pain', 'Back pain',
  'Joint pain', 'Muscle aches', 'Sore throat', 'Runny nose',
  'Loss of appetite', 'Insomnia', 'Anxiety', 'Depression',
  'Rash', 'Swelling', 'Numbness', 'Tingling', 'Vision changes',
  'Hearing changes', 'Palpitations', 'Constipation', 'Diarrhea',
];

export function SymptomAssessment() {
  const navigate = useNavigate();
  const [step, setStep] = useState(1);
  const [formData, setFormData] = useState({
    name: '',
    severity: 3,
    body_location: '',
    started_at: new Date().toISOString().slice(0, 16),
    ended_at: '',
    duration_minutes: '',
    triggers: [] as string[],
    trigger_input: '',
    notes: '',
    associated_symptoms: [] as string[],
    associated_input: '',
  });
  const [submitting, setSubmitting] = useState(false);
  const [showAllLocations, setShowAllLocations] = useState(false);

  const updateField = (field: string, value: any) => {
    setFormData(prev => ({ ...prev, [field]: value }));
  };

  const addTrigger = () => {
    if (formData.trigger_input.trim() && !formData.triggers.includes(formData.trigger_input.trim())) {
      setFormData(prev => ({
        ...prev,
        triggers: [...prev.triggers, prev.trigger_input.trim()],
        trigger_input: '',
      }));
    }
  };

  const removeTrigger = (trigger: string) => {
    setFormData(prev => ({
      ...prev,
      triggers: prev.triggers.filter(t => t !== trigger),
    }));
  };

  const addAssociatedSymptom = () => {
    if (formData.associated_input.trim() && !formData.associated_symptoms.includes(formData.associated_input.trim())) {
      setFormData(prev => ({
        ...prev,
        associated_symptoms: [...prev.associated_symptoms, prev.associated_input.trim()],
        associated_input: '',
      }));
    }
  };

  const removeAssociatedSymptom = (symptom: string) => {
    setFormData(prev => ({
      ...prev,
      associated_symptoms: prev.associated_symptoms.filter(s => s !== symptom),
    }));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!formData.name.trim()) {
      toast.error('Please enter a symptom name');
      return;
    }
    if (!formData.body_location) {
      toast.error('Please select a body location');
      return;
    }

    setSubmitting(true);
    try {
      await api.createSymptomLog({
        name: formData.name.trim(),
        severity: formData.severity,
        body_location: formData.body_location,
        started_at: new Date(formData.started_at).toISOString(),
        ended_at: formData.ended_at ? new Date(formData.ended_at).toISOString() : undefined,
        duration_minutes: formData.duration_minutes ? parseInt(formData.duration_minutes) : undefined,
        triggers: formData.triggers,
        notes: formData.notes.trim() || undefined,
        associated_symptoms: formData.associated_symptoms,
      });
      toast.success('Symptom logged successfully!');
      navigate('/symptoms');
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Failed to log symptom');
    } finally {
      setSubmitting(false);
    }
  };

  const severityLabels = ['', 'Mild', 'Mild-Moderate', 'Moderate', 'Severe', 'Critical'];
  const severityColors = ['', 'bg-green-500', 'bg-blue-500', 'bg-yellow-500', 'bg-orange-500', 'bg-red-500'];

  const commonLocations = BODY_LOCATIONS.slice(0, 6);
  const otherLocations = BODY_LOCATIONS.slice(6);

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div className="flex items-center gap-4">
        <Link to="/symptoms"><Button variant="ghost" size="sm"><ArrowLeft className="w-4 h-4" /></Button></Link>
        <div>
          <h1 className="text-2xl font-bold text-secondary-900">Log New Symptom</h1>
          <p className="text-secondary-600">Record symptom details for tracking and analysis</p>
        </div>
      </div>

      {/* Progress Steps */}
      <div className="hidden md:flex items-center justify-between">
        {[1, 2, 3].map((s) => (
          <div key={s} className="flex items-center">
            <div className={cn(
              'w-8 h-8 rounded-full flex items-center justify-center text-sm font-medium',
              step >= s ? 'bg-primary-600 text-white' : 'bg-secondary-200 text-secondary-500'
            )}>
              {s}
            </div>
            {s < 3 && (
              <div className={cn(
                'w-20 h-1 mx-2',
                step > s ? 'bg-primary-600' : 'bg-secondary-200'
              )} />
            )}
          </div>
        ))}
      </div>
      <div className="md:hidden flex justify-between text-sm text-secondary-500">
        <span className={step === 1 ? 'font-medium text-primary-600' : ''}>Basic Info</span>
        <span className={step === 2 ? 'font-medium text-primary-600' : ''}>Details</span>
        <span className={step === 3 ? 'font-medium text-primary-600' : ''}>Review</span>
      </div>

      <Card>
        <CardContent className="p-6">
          {/* Step 1: Basic Info */}
          {step === 1 && (
            <div className="space-y-6" data-step="1">
              <div>
                <label className="block text-sm font-medium text-secondary-700 mb-2">Symptom Name *</label>
                <div className="relative">
                  <Input
                    placeholder="e.g., Headache, Fever, Chest pain..."
                    value={formData.name}
                    onChange={(e) => updateField('name', e.target.value)}
                    list="symptom-suggestions"
                  />
                  <datalist id="symptom-suggestions">
                    {COMMON_SYMPTOMS.map(s => <option key={s} value={s} />)}
                  </datalist>
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-secondary-700 mb-2">Severity *</label>
                <div className="flex items-center gap-4 flex-wrap">
                  {[1, 2, 3, 4, 5].map((level) => (
                    <button
                      key={level}
                      type="button"
                      onClick={() => updateField('severity', level)}
                      className={cn(
                        'flex flex-col items-center gap-1 p-4 rounded-xl border-2 transition-all',
                        formData.severity === level
                          ? 'border-primary-600 bg-primary-50 shadow-lg'
                          : 'border-secondary-200 hover:border-primary-300'
                      )}
                    >
                      <div className={cn('w-3 h-3 rounded-full', severityColors[level])} />
                      <span className="text-xs font-medium text-secondary-700">{severityLabels[level]}</span>
                    </button>
                  ))}
                </div>
                <p className="text-sm text-secondary-500 mt-2">How intense is this symptom? (1 = Mild, 5 = Critical)</p>
              </div>

              <div>
                <label className="block text-sm font-medium text-secondary-700 mb-2">Body Location *</label>
                <div className="flex flex-wrap gap-2">
                  {commonLocations.map(loc => (
                    <button
                      key={loc.id}
                      type="button"
                      onClick={() => updateField('body_location', loc.id)}
                      className={cn(
                        'flex items-center gap-2 px-4 py-2 rounded-lg border transition-all text-sm',
                        formData.body_location === loc.id
                          ? 'bg-primary-50 border-primary-600 text-primary-700'
                          : 'bg-white border-secondary-200 text-secondary-700 hover:border-primary-300'
                      )}
                    >
                      <loc.icon className="w-4 h-4" />
                      {loc.label}
                    </button>
                  ))}
                  <button
                    type="button"
                    onClick={() => setShowAllLocations(true)}
                    className="flex items-center gap-2 px-4 py-2 rounded-lg border bg-white border-secondary-200 text-secondary-600 hover:border-primary-300"
                  >
                    <ChevronDown className="w-4 h-4" />
                    More
                  </button>
                </div>
                {showAllLocations && (
                  <div className="flex flex-wrap gap-2 mt-2">
                    {otherLocations.map(loc => (
                      <button
                        key={loc.id}
                        type="button"
                        onClick={() => { updateField('body_location', loc.id); setShowAllLocations(false); }}
                        className="flex items-center gap-2 px-4 py-2 rounded-lg border bg-white border-secondary-200 text-secondary-700 hover:border-primary-300"
                      >
                        <loc.icon className="w-4 h-4" />
                        {loc.label}
                      </button>
                    ))}
                    <button
                      type="button"
                      onClick={() => setShowAllLocations(false)}
                      className="flex items-center gap-2 px-4 py-2 rounded-lg border bg-white border-secondary-200 text-secondary-600"
                    >
                      <ChevronUp className="w-4 h-4" /> Less
                    </button>
                  </div>
                )}
              </div>

              <div className="flex justify-end">
                <Button onClick={() => setStep(2)} leftIcon={<ArrowLeft className="w-4 h-4" />} className="ml-auto">Next</Button>
              </div>
            </div>
          )}

          {/* Step 2: Details */}
          {step === 2 && (
            <div className="space-y-6" data-step="2">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-secondary-700 mb-2">Started *</label>
                  <Input
                    type="datetime-local"
                    value={formData.started_at}
                    onChange={(e) => updateField('started_at', e.target.value)}
                    max={new Date().toISOString().slice(0, 16)}
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-secondary-700 mb-2">Ended (if resolved)</label>
                  <Input
                    type="datetime-local"
                    value={formData.ended_at}
                    onChange={(e) => updateField('ended_at', e.target.value)}
                    max={new Date().toISOString().slice(0, 16)}
                  />
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-secondary-700 mb-2">Duration (minutes, optional)</label>
                <Input
                  type="number"
                  placeholder="e.g., 30"
                  value={formData.duration_minutes}
                  onChange={(e) => updateField('duration_minutes', e.target.value)}
                  min="1"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-secondary-700 mb-2">Triggers</label>
                <div className="flex gap-2 mb-2">
                  <Input
                    placeholder="Add trigger (stress, food, exercise...)"
                    value={formData.trigger_input}
                    onChange={(e) => updateField('trigger_input', e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && (e.preventDefault(), addTrigger())}
                    className="flex-1"
                  />
                  <Button type="button" variant="outline" onClick={addTrigger}><Plus className="w-4 h-4" /></Button>
                </div>
                <div className="flex flex-wrap gap-2">
                  {formData.triggers.map((trigger, idx) => (
                    <Badge key={idx} variant="outline" className="flex items-center gap-1">
                      {trigger}
                      <button type="button" onClick={() => removeTrigger(trigger)} className="ml-1 p-0.5"><Frown className="w-3 h-3" /></button>
                    </Badge>
                  ))}
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-secondary-700 mb-2">Associated Symptoms</label>
                <div className="flex gap-2 mb-2">
                  <Input
                    placeholder="Add associated symptom"
                    value={formData.associated_input}
                    onChange={(e) => updateField('associated_input', e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && (e.preventDefault(), addAssociatedSymptom())}
                    className="flex-1"
                    list="associated-suggestions"
                  />
                  <datalist id="associated-suggestions">
                    {COMMON_SYMPTOMS.map(s => <option key={s} value={s} />)}
                  </datalist>
                  <Button type="button" variant="outline" onClick={addAssociatedSymptom}><Plus className="w-4 h-4" /></Button>
                </div>
                <div className="flex flex-wrap gap-2">
                  {formData.associated_symptoms.map((symptom, idx) => (
                    <Badge key={idx} variant="secondary" className="flex items-center gap-1">
                      {symptom}
                      <button type="button" onClick={() => removeAssociatedSymptom(symptom)} className="ml-1 p-0.5"><Frown className="w-3 h-3" /></button>
                    </Badge>
                  ))}
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-secondary-700 mb-2">Notes</label>
                <Textarea
                  placeholder="Additional details, context, or observations..."
                  value={formData.notes}
                  onChange={(e) => updateField('notes', e.target.value)}
                  rows={4}
                />
              </div>

              <div className="flex justify-between">
                <Button variant="outline" onClick={() => setStep(1)}><ArrowLeft className="w-4 h-4 mr-2" /> Back</Button>
                <Button onClick={() => setStep(3)}>Next <ArrowLeft className="w-4 h-4 -rotate-180" /></Button>
              </div>
            </div>
          )}

          {/* Step 3: Review & Submit */}
          {step === 3 && (
            <div className="space-y-6" data-step="3">
              <div className="bg-secondary-50 rounded-xl p-4">
                <h4 className="font-medium text-secondary-900 mb-4">Review Your Entry</h4>
                <dl className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-sm">
                  <div><dt className="text-secondary-500">Symptom</dt><dd className="font-medium">{formData.name}</dd></div>
                  <div><dt className="text-secondary-500">Severity</dt><dd className="font-medium">{severityLabels[formData.severity]} ({formData.severity}/5)</dd></div>
                  <div><dt className="text-secondary-500">Location</dt><dd className="font-medium">{BODY_LOCATIONS.find(l => l.id === formData.body_location)?.label || 'Not selected'}</dd></div>
                  <div><dt className="text-secondary-500">Started</dt><dd className="font-medium">{formData.started_at ? new Date(formData.started_at).toLocaleString() : 'Not set'}</dd></div>
                  {formData.ended_at && <><div><dt className="text-secondary-500">Ended</dt><dd className="font-medium">{new Date(formData.ended_at).toLocaleString()}</dd></div><div><dt className="text-secondary-500">Duration</dt><dd className="font-medium">{formData.duration_minutes} minutes</dd></div></>}
                  {formData.triggers.length > 0 && <div className="sm:col-span-2"><dt className="text-secondary-500">Triggers</dt><dd className="font-medium">{formData.triggers.join(', ')}</dd></div>}
                  {formData.associated_symptoms.length > 0 && <div className="sm:col-span-2"><dt className="text-secondary-500">Associated</dt><dd className="font-medium">{formData.associated_symptoms.join(', ')}</dd></div>}
                  {formData.notes && <div className="sm:col-span-2"><dt className="text-secondary-500">Notes</dt><dd className="font-medium">{formData.notes}</dd></div>}
                </dl>
              </div>

              <div className="flex justify-between">
                <Button variant="outline" onClick={() => setStep(2)}><ArrowLeft className="w-4 h-4 mr-2" /> Back</Button>
                <Button onClick={handleSubmit} leftIcon={submitting ? <Loader2 className="w-4 h-4 animate-spin" /> : <Save className="w-4 h-4" />} disabled={submitting}>
                  {submitting ? 'Saving...' : 'Save Symptom'}
                </Button>
              </div>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}