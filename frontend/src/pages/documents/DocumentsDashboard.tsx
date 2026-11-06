import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { FileText, Upload, Search, Eye, Download, Trash2, FileCheck, FileSpreadsheet, Image, AlertTriangle } from 'lucide-react';
import { api } from '../../services/api';
import { Card, CardContent, CardHeader, CardTitle, Badge, Button, Input, Modal, Select } from '../../components/ui';
import { toast } from 'react-hot-toast';
import { formatDate, formatFileSize, getFileIcon } from '../../utils';

interface DocumentItem {
  id: number;
  family_member_id: number;
  title: string;
  file_name: string;
  file_size: number;
  mime_type: string;
  category: string;
  description?: string;
  tags: string[];
  status: string;
  ocr_text?: string;
  ocr_confidence?: number;
  created_at: string;
}

interface FamilyProfile { id: number; name: string }

const categories = ['lab_report', 'prescription', 'insurance', 'xray', 'scan', 'discharge_summary', 'vaccination', 'medical_certificate', 'allergy_record', 'medical_history', 'general'];

export function DocumentsDashboard() {
  const [items, setItems] = useState<DocumentItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploadModalOpen, setUploadModalOpen] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [uploadForm, setUploadForm] = useState({ family_member_id: '', category: 'general', description: '', tags: '' });
  const [familyProfiles, setFamilyProfiles] = useState<FamilyProfile[]>([]);
  const [searchQuery, setSearchQuery] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('');

  useEffect(() => {
    void loadDocuments();
    void loadFamilyProfiles();
  }, []);

  const loadDocuments = async () => {
    try {
      const res = await api.getDocuments();
      setItems(Array.isArray(res) ? res : []);
    } catch {
      toast.error('Failed to load documents');
    } finally {
      setLoading(false);
    }
  };

  const loadFamilyProfiles = async () => {
    try {
      const members = await api.getFamilyMembers();
      const activeMembers = Array.isArray(members) ? members : [];
      setFamilyProfiles(activeMembers);
      if (activeMembers.length) setUploadForm(previous => ({ ...previous, family_member_id: previous.family_member_id || String(activeMembers[0].id) }));
    } catch {
      toast.error('Could not load family profiles. Add a profile before uploading documents.');
    }
  };

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      setSelectedFile(e.target.files[0]);
    }
  };

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFile) { toast.error('Please select a file'); return; }
    if (!uploadForm.family_member_id) { toast.error('Select the family profile this document belongs to'); return; }
    if (selectedFile.size > 10 * 1024 * 1024) { toast.error('File must be 10 MB or smaller'); return; }

    setUploading(true);
    setUploadProgress(0);
    try {
      await api.uploadDocument(selectedFile, {
        family_member_id: Number(uploadForm.family_member_id),
        category: uploadForm.category,
        description: uploadForm.description,
        tags: uploadForm.tags.split(',').map(tag => tag.trim()).filter(Boolean),
      }, setUploadProgress);
      toast.success('Document uploaded successfully');
      setUploadModalOpen(false);
      setSelectedFile(null);
      setUploadForm(previous => ({ ...previous, category: 'general', description: '', tags: '' }));
      setUploadProgress(0);
      await loadDocuments();
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Upload failed');
    } finally {
      setUploading(false);
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm('Delete this document?')) return;
    try {
      await api.deleteDocument(parseInt(id, 10));
      toast.success('Document deleted');
      loadDocuments();
    } catch (error) {
      toast.error('Failed to delete document');
    }
  };

  const handleDownload = async (id: string, filename: string) => {
    try {
      const blob = await api.downloadDocument(parseInt(id, 10));
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
    } catch (error) {
      toast.error('Failed to download document');
    }
  };

  const handleOCR = async (id: number) => {
    try {
      toast.loading('Processing OCR...', { id: 'ocr' });
      await api.processOCR(id);
      toast.success('OCR processing complete!', { id: 'ocr' });
      loadDocuments();
    } catch (error) {
      toast.error('OCR processing failed', { id: 'ocr' });
    }
  };

  const filteredItems = items.filter(item => {
    const matchesSearch = item.file_name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      item.description?.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesCategory = !categoryFilter || item.category === categoryFilter;
    return matchesSearch && matchesCategory;
  });

  const getCategoryBadge = (category: string) => {
    switch (category) {
      case 'lab_report': return <Badge variant="primary" className="text-xs"><FileSpreadsheet className="w-3 h-3 mr-1" /> Lab Report</Badge>;
      case 'prescription': return <Badge variant="success" className="text-xs"><FileText className="w-3 h-3 mr-1" /> Prescription</Badge>;
      case 'insurance': return <Badge variant="secondary" className="text-xs"><FileText className="w-3 h-3 mr-1" /> Insurance</Badge>;
      case 'medical_history': return <Badge variant="info" className="text-xs"><FileText className="w-3 h-3 mr-1" /> Medical History</Badge>;
      case 'xray':
      case 'scan': return <Badge variant="warning" className="text-xs"><Image className="w-3 h-3 mr-1" /> Imaging</Badge>;
      default: return <Badge variant="outline" className="text-xs">{category}</Badge>;
    }
  };

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-secondary-900">Documents</h1>
            <p className="text-secondary-600">Secure document storage with OCR processing</p>
          </div>
          <Button disabled leftIcon={<Upload className="w-4 h-4" />}>Upload</Button>
        </div>
        <Card className="animate-pulse"><CardContent className="h-64" /></Card>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-secondary-900">Documents</h1>
          <p className="text-secondary-600">Secure document storage with OCR processing ({filteredItems.length} of {items.length})</p>
        </div>
        <Button leftIcon={<Upload className="w-4 h-4" />} onClick={() => setUploadModalOpen(true)}>
          Upload Document
        </Button>
      </div>

      {/* Filters */}
      <Card>
        <CardContent className="p-4">
          <div className="flex flex-col sm:flex-row gap-4">
            <div className="relative flex-1">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-secondary-400" />
              <Input
                placeholder="Search documents..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="pl-10"
              />
            </div>
            <Select
              placeholder="All Categories"
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
              options={[{ value: '', label: 'All Categories' }, ...categories.map(c => ({ value: c, label: c.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase()) }))]}
            />
          </div>
        </CardContent>
      </Card>

      {/* Document List */}
      <Card>
        <CardContent className="p-0">
          {filteredItems.length === 0 ? (
            <div className="text-center py-16">
              <FileText className="w-16 h-16 text-secondary-300 mx-auto mb-4" />
              <h3 className="text-lg font-medium text-secondary-900 mb-2">{searchQuery || categoryFilter ? 'No matching documents' : 'No documents yet'}</h3>
              <p className="text-secondary-600 mb-4">{searchQuery || categoryFilter ? 'Try adjusting your filters' : 'Upload your first document to get started'}</p>
              {!searchQuery && !categoryFilter && <Button leftIcon={<Upload className="w-4 h-4" />} onClick={() => setUploadModalOpen(true)}>Upload First Document</Button>}
            </div>
          ) : (
            <div className="divide-y divide-secondary-200">
              {filteredItems.map((item) => (
                <div key={item.id} className="p-6 hover:bg-secondary-50 transition-colors">
                  <div className="flex items-center justify-between gap-4">
                    <div className="flex items-center gap-4">
                      <div className="w-12 h-12 rounded-xl bg-secondary-100 flex items-center justify-center">
                        {getFileIcon(item.mime_type) === 'image' ? (
                          <Image className="w-6 h-6 text-secondary-600" />
                        ) : getFileIcon(item.mime_type) === 'file-spreadsheet' ? (
                          <FileSpreadsheet className="w-6 h-6 text-secondary-600" />
                        ) : (
                          <FileText className="w-6 h-6 text-secondary-600" />
                        )}
                      </div>
                      <div>
                        <div className="flex items-center gap-3">
                          <h3 className="font-semibold text-secondary-900">{item.file_name}</h3>
                          {getCategoryBadge(item.category)}
                          {item.status === 'processed' && <Badge variant="success" className="text-xs"><FileCheck className="w-3 h-3 mr-1" /> Processed</Badge>}
                          {item.status !== 'processed' && <Badge variant="warning" className="text-xs"><AlertTriangle className="w-3 h-3 mr-1" /> {item.status}</Badge>}
                        </div>
                        <p className="text-sm text-secondary-500">
                          {formatFileSize(item.file_size)} • {item.mime_type} • Uploaded {formatDate(item.created_at)}
                        </p>
                        {item.description && <p className="text-sm text-secondary-500 mt-1">{item.description}</p>}
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      <Button variant="ghost" size="sm" onClick={() => handleDownload(String(item.id), item.file_name)} className="p-2" aria-label="Download"><Download className="w-4 h-4" /></Button>
                      {item.status !== 'processed' && (
                        <Button variant="ghost" size="sm" onClick={() => handleOCR(item.id)} className="p-2" aria-label="Process OCR"><Eye className="w-4 h-4" /></Button>
                      )}
                      <Button variant="ghost" size="sm" className="text-danger-600 hover:bg-danger-50" onClick={() => handleDelete(String(item.id))} aria-label="Delete"><Trash2 className="w-4 h-4" /></Button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Upload Modal */}
      <Modal
        isOpen={uploadModalOpen}
        onClose={() => { setUploadModalOpen(false); setSelectedFile(null); setUploadProgress(0); }}
        title="Upload Document"
        description="Maximum file size: 10 MB. Supported formats: PDF, JPEG, PNG, WEBP, TIFF and text files."
      >
        <form onSubmit={handleUpload} className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-secondary-700 mb-2">Select File</label>
            <input
              type="file"
              onChange={handleFileSelect}
              accept=".pdf,.jpg,.jpeg,.png,.webp,.tif,.tiff,.txt"
              className="w-full p-3 border border-secondary-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500/20"
              required
              disabled={uploading}
            />
            {selectedFile && (
              <p className="mt-2 text-sm text-secondary-600">
                {selectedFile.name} ({formatFileSize(selectedFile.size)})
              </p>
            )}
          </div>

          <Select
            label="Family profile"
            value={uploadForm.family_member_id}
            onChange={(e) => setUploadForm(prev => ({ ...prev, family_member_id: e.target.value }))}
            options={[{ value: '', label: 'Select a family profile' }, ...familyProfiles.map(profile => ({ value: String(profile.id), label: profile.name }))]}
            required
          />

          <Select
            label="Category"
            value={uploadForm.category}
            onChange={(e) => setUploadForm(prev => ({ ...prev, category: e.target.value }))}
            options={categories.map(c => ({ value: c, label: c.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase()) }))}
          />

          <Input
            label="Description (Optional)"
            placeholder="Brief description of the document"
            value={uploadForm.description}
            onChange={(e) => setUploadForm(prev => ({ ...prev, description: e.target.value }))}
          />

          <Input
            label="Tags (Optional, comma-separated)"
            placeholder="e.g., cardiology, 2024, follow-up"
            value={uploadForm.tags}
            onChange={(e) => setUploadForm(prev => ({ ...prev, tags: e.target.value }))}
          />

          {uploading && (
            <div>
              <div className="flex justify-between text-sm mb-1">
                <span>Uploading...</span>
                <span>{uploadProgress}%</span>
              </div>
              <div className="w-full bg-secondary-200 rounded-full h-2">
                <div
                  className="bg-primary-600 h-2 rounded-full transition-all duration-300"
                  style={{ width: `${uploadProgress}%` }}
                />
              </div>
            </div>
          )}

          <div className="flex justify-end gap-3 pt-4">
            <Button type="button" variant="outline" onClick={() => { setUploadModalOpen(false); setSelectedFile(null); setUploadProgress(0); }} disabled={uploading}>Cancel</Button>
            <Button type="submit" leftIcon={<Upload className="w-4 h-4" />} disabled={uploading || !selectedFile || !uploadForm.family_member_id || familyProfiles.length === 0}>
              {uploading ? 'Uploading...' : 'Upload Document'}
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}