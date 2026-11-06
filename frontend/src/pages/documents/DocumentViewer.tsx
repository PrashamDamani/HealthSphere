import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { FileText, ArrowLeft, Download, Eye, Trash2, Tag, Clock, FileCheck } from 'lucide-react';
import { api } from '../../services/api';
import { Card, CardContent, CardHeader, CardTitle, Badge, Button, Modal } from '../../components/ui';
import { toast } from 'react-hot-toast';
import { formatDate, formatFileSize } from '../../utils';

interface DocumentRecord {
  id: number;
  title: string;
  file_name: string;
  file_size: number;
  mime_type: string;
  category: string;
  description?: string | null;
  tags: string[];
  ocr_text?: string | null;
  ocr_confidence?: number | null;
  status: string;
  created_at: string;
}

export function DocumentViewer() {
  const { id } = useParams<{ id: string }>();
  const [record, setRecord] = useState<DocumentRecord | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [ocrModalOpen, setOcrModalOpen] = useState(false);

  const loadDocument = async (documentId: number, active: () => boolean = () => true) => {
    const result = await api.getDocument(documentId);
    if (!active()) return;
    setRecord(result);
    const blob = await api.downloadDocument(documentId);
    if (!active()) return;
    const objectUrl = URL.createObjectURL(blob);
    setPreviewUrl(previous => {
      if (previous) URL.revokeObjectURL(previous);
      return objectUrl;
    });
  };

  useEffect(() => {
    let active = true;
    setLoading(true);
    if (!id || !/^\d+$/.test(id)) {
      setRecord(null);
      setLoading(false);
      return () => { active = false; };
    }
    loadDocument(Number(id), () => active)
      .catch(() => { if (active) toast.error('Could not load this document'); })
      .finally(() => { if (active) setLoading(false); });
    return () => {
      active = false;
      setPreviewUrl(previous => { if (previous) URL.revokeObjectURL(previous); return null; });
    };
  }, [id]);

  const handleDownload = async () => {
    if (!record) return;
    try {
      const blob = await api.downloadDocument(record.id);
      const url = URL.createObjectURL(blob);
      const anchor = window.document.createElement('a');
      anchor.href = url;
      anchor.download = record.file_name;
      window.document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
      URL.revokeObjectURL(url);
    } catch {
      toast.error('Failed to download document');
    }
  };

  const handleDelete = async () => {
    if (!record || !window.confirm('Delete this document?')) return;
    try {
      await api.deleteDocument(record.id);
      toast.success('Document deleted');
      window.location.href = '/documents';
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Failed to delete document');
    }
  };

  const handleOCR = async () => {
    if (!record) return;
    try {
      toast.loading('Processing document…', { id: 'document-ocr' });
      await api.processOCR(record.id);
      await loadDocument(record.id);
      setOcrModalOpen(true);
      toast.success('OCR processing finished', { id: 'document-ocr' });
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'OCR processing failed. Check that OCR is enabled on the server.', { id: 'document-ocr' });
    }
  };

  const categoryLabel = (category: string) => category.replace(/_/g, ' ').replace(/\b\w/g, character => character.toUpperCase());

  if (loading) return <div className="space-y-6"><div className="flex items-center gap-4"><Link to="/documents"><Button variant="ghost" size="sm"><ArrowLeft className="h-4 w-4" /></Button></Link><div className="h-6 w-48 animate-pulse rounded bg-secondary-200" /></div><Card className="animate-pulse"><CardContent className="h-64" /></Card></div>;

  if (!record) return <div className="py-16 text-center"><FileText className="mx-auto mb-4 h-16 w-16 text-secondary-300" /><h2 className="mb-2 text-lg font-semibold text-secondary-900">Document not found</h2><Link to="/documents"><Button leftIcon={<ArrowLeft className="h-4 w-4" />}>Back to documents</Button></Link></div>;

  return <div className="space-y-6">
    <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center"><div className="flex items-center gap-4"><Link to="/documents"><Button variant="ghost" size="sm"><ArrowLeft className="h-4 w-4" /></Button></Link><div><h1 className="text-2xl font-bold text-secondary-900">{record.file_name}</h1><p className="text-secondary-600">{record.mime_type} · {formatFileSize(record.file_size)}</p></div></div><div className="flex gap-2"><Button variant="outline" onClick={handleDownload} leftIcon={<Download className="h-4 w-4" />}>Download</Button><Button variant="ghost" className="text-danger-600" onClick={handleDelete}><Trash2 className="mr-1 h-4 w-4" />Delete</Button></div></div>

    <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
      <div className="space-y-6 lg:col-span-2">
        <Card><CardHeader className="flex flex-row items-center justify-between"><CardTitle>Document preview</CardTitle>{record.status !== 'processed' && <Button variant="outline" size="sm" onClick={handleOCR} leftIcon={<Eye className="h-4 w-4" />}>Run OCR</Button>}</CardHeader><CardContent>
          {previewUrl && record.mime_type.startsWith('image/') ? <img src={previewUrl} alt={record.file_name} className="mx-auto max-h-[650px] max-w-full rounded-lg object-contain" /> : previewUrl && record.mime_type === 'application/pdf' ? <iframe src={previewUrl} className="h-[650px] w-full rounded-lg border border-secondary-200" title={record.file_name} /> : <div className="py-12 text-center"><FileText className="mx-auto mb-3 h-12 w-12 text-secondary-300" /><p className="text-secondary-600">Preview is not available for this format.</p><Button variant="outline" className="mt-3" onClick={handleDownload}>Download to view</Button></div>}
        </CardContent></Card>
        {record.ocr_text && <Card><CardHeader className="flex flex-row items-center justify-between"><CardTitle>Extracted text</CardTitle>{record.ocr_confidence != null && <Badge variant={record.ocr_confidence >= 0.8 ? 'success' : 'warning'}>Confidence {(record.ocr_confidence * 100).toFixed(1)}%</Badge>}</CardHeader><CardContent><pre className="max-h-96 overflow-y-auto whitespace-pre-wrap rounded-lg bg-secondary-50 p-4 text-sm text-secondary-700">{record.ocr_text}</pre></CardContent></Card>}
        {record.description && <Card><CardHeader><CardTitle>Description</CardTitle></CardHeader><CardContent><p className="text-secondary-700">{record.description}</p></CardContent></Card>}
      </div>

      <div className="space-y-6"><Card><CardHeader><CardTitle>Document details</CardTitle></CardHeader><CardContent className="space-y-4 text-sm">
        <div><p className="text-secondary-500">Category</p><p className="font-medium text-secondary-900">{categoryLabel(record.category)}</p></div>
        <div><p className="text-secondary-500">File type</p><p className="font-medium text-secondary-900">{record.mime_type}</p></div>
        <div><p className="text-secondary-500">File size</p><p className="font-medium text-secondary-900">{formatFileSize(record.file_size)}</p></div>
        <div><p className="text-secondary-500">Uploaded</p><p className="font-medium text-secondary-900">{formatDate(record.created_at)}</p></div>
        <div><p className="text-secondary-500">OCR status</p><Badge variant={record.status === 'processed' ? 'success' : record.status === 'failed' ? 'danger' : 'warning'}>{record.status === 'processed' ? <><FileCheck className="mr-1 inline h-3 w-3" />Processed</> : <><Clock className="mr-1 inline h-3 w-3" />{record.status}</>}</Badge></div>
      </CardContent></Card>
      {record.tags?.length > 0 && <Card><CardHeader><CardTitle className="flex items-center gap-2"><Tag className="h-5 w-5 text-primary-600" />Tags</CardTitle></CardHeader><CardContent className="flex flex-wrap gap-2">{record.tags.map(tag => <Badge key={tag} variant="outline">{tag}</Badge>)}</CardContent></Card>}</div>
    </div>

    <Modal isOpen={ocrModalOpen} onClose={() => setOcrModalOpen(false)} title="Extracted document text" size="lg"><div className="space-y-4"><pre className="max-h-[60vh] overflow-y-auto whitespace-pre-wrap rounded-lg bg-secondary-50 p-4 text-sm">{record.ocr_text || 'No text was extracted.'}</pre><div className="flex justify-end"><Button variant="outline" onClick={() => setOcrModalOpen(false)}>Close</Button></div></div></Modal>
  </div>;
}
