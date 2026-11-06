import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { FileSpreadsheet, Plus, Search, AlertTriangle, CheckCircle, TrendingUp, TrendingDown, FolderOpen } from 'lucide-react';
import { api } from '../../services/api';
import { Card, CardContent, Badge, Button, Input, Modal, Select } from '../../components/ui';
import { toast } from 'react-hot-toast';
import { formatDate } from '../../utils';

interface LabParameter {
  id?: number;
  parameter_name: string;
  display_name?: string | null;
  value: number;
  unit: string;
  reference_range_text?: string | null;
  flag?: string | null;
}

interface LabReport {
  id: number;
  document_id: number;
  family_member_id: number;
  lab_name?: string | null;
  test_date: string;
  status: string;
  parameters: LabParameter[];
}

interface SourceDocument {
  id: number;
  family_member_id: number;
  file_name: string;
}

interface ParameterDraft {
  parameter_name: string;
  value: string;
  unit: string;
  reference_range_text: string;
  flag: string;
}

const emptyParameter = (): ParameterDraft => ({ parameter_name: '', value: '', unit: '', reference_range_text: '', flag: 'normal' });

export function LabReports() {
  const [items, setItems] = useState<LabReport[]>([]);
  const [documents, setDocuments] = useState<SourceDocument[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [modalOpen, setModalOpen] = useState(false);
  const [formData, setFormData] = useState({ document_id: '', lab_name: '', test_date: new Date().toISOString().slice(0, 10) });
  const [parameters, setParameters] = useState<ParameterDraft[]>([]);
  const [search, setSearch] = useState('');

  const loadData = async () => {
    try {
      const [reports, docs] = await Promise.all([api.getLabReports(), api.getDocuments({ category: 'lab_report' })]);
      setItems(Array.isArray(reports) ? reports : []);
      setDocuments(Array.isArray(docs) ? docs : []);
    } catch {
      toast.error('Failed to load lab reports');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { void loadData(); }, []);

  const usedDocumentIds = useMemo(() => new Set(items.map(item => item.document_id)), [items]);
  const availableDocuments = documents.filter(document => !usedDocumentIds.has(document.id));
  const documentName = (id: number) => documents.find(document => document.id === id)?.file_name || `Document #${id}`;
  const filteredItems = items.filter(item => `${item.lab_name || ''} ${documentName(item.document_id)}`.toLowerCase().includes(search.toLowerCase()));

  const resetForm = () => {
    setFormData({ document_id: '', lab_name: '', test_date: new Date().toISOString().slice(0, 10) });
    setParameters([]);
  };

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    const selectedDocument = availableDocuments.find(document => document.id === Number(formData.document_id));
    if (!selectedDocument) {
      toast.error('Choose an uploaded lab document that is not already linked to a report');
      return;
    }
    const invalidParameter = parameters.find(parameter => !parameter.parameter_name.trim() || parameter.value.trim() === '' || !Number.isFinite(Number(parameter.value)) || !parameter.unit.trim());
    if (invalidParameter) {
      toast.error('Each parameter needs a name, numeric value and unit');
      return;
    }

    setSaving(true);
    try {
      const report = await api.createLabReport({
        family_member_id: selectedDocument.family_member_id,
        document_id: selectedDocument.id,
        lab_name: formData.lab_name.trim() || null,
        test_date: new Date(`${formData.test_date}T00:00:00`).toISOString(),
        status: 'final',
      });

      const parameterResults = await Promise.allSettled(parameters.map(parameter => api.addLabParameter(report.id, {
        lab_report_id: report.id,
        parameter_name: parameter.parameter_name.trim(),
        value: Number(parameter.value),
        unit: parameter.unit.trim(),
        reference_range_text: parameter.reference_range_text.trim() || null,
        flag: parameter.flag || 'normal',
      })));
      const failedParameters = parameterResults.filter(result => result.status === 'rejected').length;
      setModalOpen(false);
      resetForm();
      await loadData();
      if (failedParameters) toast.error(`Report saved, but ${failedParameters} parameter(s) could not be saved. Open the report details or retry after checking the connection.`);
      else toast.success('Lab report saved');
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Failed to save lab report');
    } finally {
      setSaving(false);
    }
  };

  const getFlagBadge = (flag?: string | null) => {
    switch (flag) {
      case 'high':
      case 'critical_high': return <Badge variant="danger" className="text-xs"><TrendingUp className="mr-1 h-3 w-3" />High</Badge>;
      case 'low':
      case 'critical_low': return <Badge variant="warning" className="text-xs"><TrendingDown className="mr-1 h-3 w-3" />Low</Badge>;
      case 'abnormal': return <Badge variant="warning" className="text-xs"><AlertTriangle className="mr-1 h-3 w-3" />Abnormal</Badge>;
      default: return <Badge variant="success" className="text-xs"><CheckCircle className="mr-1 h-3 w-3" />Normal</Badge>;
    }
  };

  if (loading) return <div className="space-y-6"><h1 className="text-2xl font-bold text-secondary-900">Lab Reports</h1><Card className="animate-pulse"><CardContent className="h-64" /></Card></div>;

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div><h1 className="text-2xl font-bold text-secondary-900">Lab Reports</h1><p className="text-secondary-600">Structured test results linked to your uploaded documents</p></div>
        <Button leftIcon={<Plus className="h-4 w-4" />} onClick={() => { resetForm(); setModalOpen(true); }} disabled={availableDocuments.length === 0}>Add Lab Report</Button>
      </div>

      <Card><CardContent className="p-4">
        <div className="relative max-w-md"><Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-secondary-400" /><Input placeholder="Search lab or document name" value={search} onChange={event => setSearch(event.target.value)} className="pl-10" /></div>
      </CardContent></Card>

      {availableDocuments.length === 0 && <Card><CardContent className="flex flex-col items-center p-6 text-center"><FolderOpen className="mb-2 h-9 w-9 text-secondary-400" /><p className="font-medium text-secondary-900">No unlinked lab documents</p><p className="mt-1 text-sm text-secondary-600">Upload a document and choose the Lab Report category before creating its structured results.</p><Link to="/documents" className="mt-3 text-sm text-primary-600 hover:underline">Open Health Vault</Link></CardContent></Card>}

      <Card><CardContent className="p-0">
        {filteredItems.length === 0 ? <div className="p-12 text-center"><FileSpreadsheet className="mx-auto mb-3 h-12 w-12 text-secondary-300" /><h2 className="font-semibold text-secondary-900">{search ? 'No matching reports' : 'No lab reports recorded'}</h2><p className="mt-1 text-sm text-secondary-600">{search ? 'Try another search term.' : 'Upload a lab document, then attach structured values here.'}</p></div> : (
          <div className="divide-y divide-secondary-100">{filteredItems.map(item => (
            <div key={item.id} className="p-5">
              <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-start">
                <div className="min-w-0"><p className="font-semibold text-secondary-900">{item.lab_name || 'Laboratory report'}</p><p className="mt-1 text-sm text-secondary-600">{documentName(item.document_id)}</p><p className="mt-1 text-xs text-secondary-500">Test date: {formatDate(item.test_date)} · {item.status}</p></div>
                <Badge variant="secondary">{item.parameters.length} result{item.parameters.length === 1 ? '' : 's'}</Badge>
              </div>
              {item.parameters.length > 0 && <div className="mt-4 overflow-x-auto"><table className="w-full min-w-[480px] text-left text-sm"><thead><tr className="border-b border-secondary-200 text-secondary-500"><th className="pb-2 pr-4 font-medium">Test</th><th className="pb-2 pr-4 font-medium">Value</th><th className="pb-2 pr-4 font-medium">Reference</th><th className="pb-2 font-medium">Flag</th></tr></thead><tbody>{item.parameters.map(parameter => <tr key={parameter.id} className="border-b border-secondary-100 last:border-0"><td className="py-2 pr-4 font-medium text-secondary-800">{parameter.display_name || parameter.parameter_name}</td><td className="py-2 pr-4 text-secondary-700">{parameter.value} {parameter.unit}</td><td className="py-2 pr-4 text-secondary-600">{parameter.reference_range_text || '—'}</td><td className="py-2">{getFlagBadge(parameter.flag)}</td></tr>)}</tbody></table></div>}
            </div>
          ))}</div>
        )}
      </CardContent></Card>

      <Modal isOpen={modalOpen} onClose={() => { setModalOpen(false); resetForm(); }} title="Add structured lab report" size="lg">
        <form onSubmit={handleSubmit} className="space-y-4">
          <Select label="Uploaded lab document" value={formData.document_id} onChange={event => setFormData(previous => ({ ...previous, document_id: event.target.value }))} options={[{ value: '', label: 'Select a document' }, ...availableDocuments.map(document => ({ value: String(document.id), label: document.file_name }))]} required />
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <Input label="Laboratory name (optional)" value={formData.lab_name} onChange={event => setFormData(previous => ({ ...previous, lab_name: event.target.value }))} placeholder="Laboratory or clinic" />
            <Input label="Test date" type="date" value={formData.test_date} onChange={event => setFormData(previous => ({ ...previous, test_date: event.target.value }))} max={new Date().toISOString().slice(0, 10)} required />
          </div>
          <div className="space-y-3">
            <div className="flex items-center justify-between"><h3 className="font-medium text-secondary-900">Test results</h3><Button type="button" size="sm" variant="outline" onClick={() => setParameters(previous => [...previous, emptyParameter()])}>Add parameter</Button></div>
            {parameters.length === 0 && <p className="text-sm text-secondary-500">You can save the report without entering values, or add numeric test results below.</p>}
            {parameters.map((parameter, index) => <div key={index} className="grid grid-cols-1 gap-3 rounded-lg border border-secondary-200 p-3 sm:grid-cols-2">
              <Input label="Parameter" value={parameter.parameter_name} onChange={event => setParameters(previous => previous.map((item, i) => i === index ? { ...item, parameter_name: event.target.value } : item))} required />
              <Input label="Numeric value" type="number" step="any" value={parameter.value} onChange={event => setParameters(previous => previous.map((item, i) => i === index ? { ...item, value: event.target.value } : item))} required />
              <Input label="Unit" placeholder="mg/dL" value={parameter.unit} onChange={event => setParameters(previous => previous.map((item, i) => i === index ? { ...item, unit: event.target.value } : item))} required />
              <Input label="Reference range (text)" placeholder="e.g. 70–100" value={parameter.reference_range_text} onChange={event => setParameters(previous => previous.map((item, i) => i === index ? { ...item, reference_range_text: event.target.value } : item))} />
              <Select label="Flag" value={parameter.flag} onChange={event => setParameters(previous => previous.map((item, i) => i === index ? { ...item, flag: event.target.value } : item))} options={[{ value: 'normal', label: 'Normal' }, { value: 'high', label: 'High' }, { value: 'low', label: 'Low' }, { value: 'abnormal', label: 'Abnormal' }, { value: 'critical_high', label: 'Critical high' }, { value: 'critical_low', label: 'Critical low' }]} />
              <div className="flex items-end"><Button type="button" variant="outline" onClick={() => setParameters(previous => previous.filter((_, i) => i !== index))}>Remove</Button></div>
            </div>)}
          </div>
          <div className="flex justify-end gap-3"><Button type="button" variant="outline" onClick={() => { setModalOpen(false); resetForm(); }}>Cancel</Button><Button type="submit" loading={saving} disabled={saving}>Save report</Button></div>
        </form>
      </Modal>
    </div>
  );
}
