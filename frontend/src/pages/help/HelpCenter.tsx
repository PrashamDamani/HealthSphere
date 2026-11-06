import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Search,
  CreditCard,
  Star,
  BookOpen,
  LifeBuoy,
  ChevronDown,
  ChevronUp,
  ArrowLeft,
  Shield,
  Users,
  FileText,
  Pill,
  Calendar,
  Activity,
  AlertTriangle,
  Settings,
} from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle, Button, Input, Badge, Accordion, AccordionItem, AccordionTrigger, AccordionContent } from '../../components/ui';
import { cn } from '../../utils';

interface FAQItem {
  id: string;
  category: string;
  question: string;
  answer: string;
  popular?: boolean;
}

interface HelpArticle {
  id: string;
  title: string;
  description: string;
  category: string;
  readTime: string;
  popular?: boolean;
  content?: string;
}


const FAQ_CATEGORIES = [
  { id: 'all', label: 'All', icon: BookOpen },
  { id: 'getting-started', label: 'Getting Started', icon: BookOpen },
  { id: 'account', label: 'Account & Security', icon: Shield },
  { id: 'family', label: 'Family Management', icon: Users },
  { id: 'medical', label: 'Medical Records', icon: FileText },
  { id: 'medications', label: 'Medications', icon: Pill },
  { id: 'appointments', label: 'Appointments', icon: Calendar },
  { id: 'wellness', label: 'Wellness & Vitals', icon: Activity },
  { id: 'emergency', label: 'Emergency', icon: AlertTriangle },
  { id: 'billing', label: 'Billing & Plans', icon: CreditCard },
  { id: 'technical', label: 'Technical Issues', icon: Settings },
];

const FAQS: FAQItem[] = [
  {
    id: '1',
    category: 'getting-started',
    question: 'How do I create a HealthSphere account?',
    answer: 'Click "Get Started Free" on the homepage or "Sign Up" in the top right. You\'ll need to provide your email, create a password, and verify your email address. Depending on the deployment settings, you may need to verify your email before signing in. You can then add household profiles under your account.',
    popular: true,
  },
  {
    id: '2',
    category: 'getting-started',
    question: 'Is HealthSphere free to use?',
    answer: 'HealthSphere is an early-stage project build. There is no paid plan, free-trial period, payment collection, or service-level commitment in this version.',
    popular: true,
  },
  {
    id: '3',
    category: 'getting-started',
    question: 'What browsers and devices are supported?',
    answer: 'The interface is a responsive website intended for modern desktop and mobile browsers. There are no separate iOS or Android apps and offline access is not provided.',
    popular: true,
  },
  {
    id: '4',
    category: 'account',
    question: 'How do I enable two-factor authentication (2FA)?',
    answer: 'Two-factor authentication is not implemented in this version. Use a unique strong password, secure your email account, and revoke sessions you no longer recognise.',
    popular: true,
  },
  {
    id: '5',
    category: 'account',
    question: 'I forgot my password. How do I reset it?',
    answer: 'Click "Forgot Password" on the login page. Enter your email address and we\'ll send you a secure reset link. The reset link expires after the validity period configured by the site operator. If you don\'t see the email, check your spam folder.',
    popular: true,
  },
  {
    id: '6',
    category: 'account',
    question: 'How do I manage active sessions?',
    answer: 'Open Settings -> Security to review active sessions and revoke individual sessions. Revoking all sessions ends the current session as well, so you will need to sign in again.',
  },
  {
    id: '7',
    category: 'family',
    question: 'How do I invite a family member?',
    answer: 'Open Family to add a household profile under your account. The current version does not send invitations or create separate logins for family members.',
    popular: true,
  },
  {
    id: '8',
    category: 'family',
    question: 'What are the different permission levels?',
    answer: 'The current family feature manages profiles under one signed-in owner account. It does not yet provide role-based sharing or separate permission levels for other people.',
  },
  {
    id: '9',
    category: 'family',
    question: 'Can I remove a family member?',
    answer: 'The account owner can manage and remove household profiles from Family. This does not remove the owner account or guarantee erasure of records already retained in backups or audit systems.',
  },
  {
    id: '10',
    category: 'medical',
    question: 'How do I add a medical condition?',
    answer: 'Go to Medical Records -> Conditions -> Add Condition. You can search ICD-10 codes, add custom conditions, set status (active/resolved), onset date, severity, and add notes. Conditions can be linked to medications and appointments.',
    popular: true,
  },
  {
    id: '11',
    category: 'medical',
    question: 'Can I import medical records from another provider?',
    answer: 'You can upload supported document files through Documents. This version does not provide CCDA/FHIR/EHR migration. OCR depends on server-side OCR tools being installed and enabled; extracted text must be checked manually.',
  },
  {
    id: '12',
    category: 'medical',
    question: 'How do allergies interact with medications?',
    answer: 'Allergies can be recorded in Medical Records. This version does not provide a clinically validated allergy-to-medication interaction checker. Do not use it to decide whether a medicine is safe.',
  },
  {
    id: '13',
    category: 'medications',
    question: 'How do I set up a complex medication schedule?',
    answer: 'Open Medications -> Schedules to record dose times and the days of the week for each medication. The schedule is an organiser only; it does not validate a prescription or support clinical dose calculations for PRN or tapered regimens. Follow the instructions from your prescriber.',
    popular: true,
  },
  {
    id: '14',
    category: 'medications',
    question: 'What happens if I miss a dose?',
    answer: 'In Adherence Tracking, you can manually record a dose as taken, skipped, or missed. The application does not automatically detect missed doses, notify caregivers, deduct stock, or calculate when a refill is due.',
  },
  {
    id: '15',
    category: 'medications',
    question: 'How do drug interaction alerts work?',
    answer: 'Medication records and schedules can be stored, but this version does not include a verified drug-interaction database or a clinical medication-safety engine. Confirm medicine choices and changes with a qualified clinician or pharmacist.',
  },
  {
    id: '16',
    category: 'appointments',
    question: 'How do I book an appointment?',
    answer: 'Open Appointments and create an appointment record with the available doctor, date, time, and details. This is record keeping only; it does not connect to a clinic booking system or guarantee reminders by SMS or push notification.',
    popular: true,
  },
  {
    id: '17',
    category: 'appointments',
    question: 'Can I sync appointments with my calendar?',
    answer: 'Automatic Google Calendar, Apple Calendar, and Outlook synchronisation is not implemented in this version. Appointment records remain inside HealthSphere.',
  },
  {
    id: '18',
    category: 'appointments',
    question: 'How do telehealth appointments work?',
    answer: 'Telehealth video calling and secure video links are not implemented. Appointment records are for tracking appointments arranged outside HealthSphere.',
  },
  {
    id: '19',
    category: 'wellness',
    question: 'What vital signs can I track?',
    answer: 'The wellness area supports recording the vital-sign types exposed in the form and reviewing saved entries. It is a personal log, not a medical monitoring device; do not rely on its ranges or charts for diagnosis or urgent decisions.',
    popular: true,
  },
  {
    id: '20',
    category: 'wellness',
    question: 'How do preventive screening reminders work?',
    answer: 'In Wellness -> Screenings, record a screening, its date, and any follow-up information. The current version does not calculate personalised screening schedules from clinical guidelines.',
  },
  {
    id: '21',
    category: 'wellness',
    question: 'Can I connect fitness trackers or health apps?',
    answer: 'Direct integrations with Apple Health, Google Fit, Fitbit, Garmin, and Withings are not implemented. You can enter wellness and vital-sign records manually.',
  },
  {
    id: '22',
    category: 'emergency',
    question: 'How does the SOS button work?',
    answer: 'The emergency section stores emergency contacts, Medical ID information, and SOS event records. This project does not currently provide verified SMS/push delivery or dispatch emergency services. Do not rely on it for life-safety alerts.',
    popular: true,
  },
  {
    id: '23',
    category: 'emergency',
    question: 'What information is in my Medical ID?',
    answer: 'Medical ID stores the information entered on the Medical ID page. It is available inside the signed-in website; it is not exposed on a device lock screen for first responders.',
  },
  {
    id: '24',
    category: 'emergency',
    question: 'Can emergency contacts access my records?',
    answer: 'Emergency contacts are stored as contact information. Separate family sharing permissions and automated alert delivery are not implemented; do not assume contacts can access records or will receive an alert.',
  },
  {
    id: '25',
    category: 'billing',
    question: 'Is billing available?',
    answer: 'No. Subscription plans, payment processing, and invoices are not implemented in this version.',
  },
  {
    id: '26',
    category: 'billing',
    question: 'Can I buy a subscription?',
    answer: 'No. This version does not include subscription billing or plan management.',
  },
  {
    id: '27',
    category: 'technical',
    question: 'How do I export my data?',
    answer: 'Use Settings -> Privacy or Data Export to download the structured JSON data currently supported. The export does not include original uploaded file contents or provide CSV, PDF, or FHIR bundles.',
  },
  {
    id: '28',
    category: 'technical',
    question: 'Is my data encrypted?',
    answer: 'Uploaded document files are encrypted by the application storage service when the storage encryption key is configured. Transport encryption depends on deploying the site behind correctly configured HTTPS. This project has not undergone an independent security assessment and does not claim SOC 2, ISO 27001, HIPAA, GDPR, or DPDP certification.',
    popular: true,
  },
  {
    id: '29',
    category: 'technical',
    question: 'What happens to my data if I delete my account?',
    answer: 'The current account action deactivates the account; it does not yet guarantee permanent erasure of all related health records, uploaded files, backups, or audit data. The JSON export includes structured records, not the original uploaded file contents. Do not enter real patient information until a verified data-retention and deletion process is in place.',
  },
  {
    id: '30',
    category: 'technical',
    question: 'How do I report a bug or suggest a feature?',
    answer: 'There is no connected support ticket system, public roadmap, or verified support mailbox in this source package. Report issues to the project maintainer through the channel where you obtained this build. Do not include medical records or sensitive personal information in bug reports.',
  },
];

const HELP_ARTICLES: HelpArticle[] = [
  {
    id: 'getting-started-guide',
    title: 'Complete Getting Started Guide',
    description: 'Step-by-step walkthrough from account creation to managing your first family member\'s health.',
    category: 'getting-started',
    readTime: '15 min',
    popular: true,
  },
  {
    id: 'family-permissions-guide',
    title: 'Understanding Family Permissions',
    description: 'How household profiles are stored under one account and what the current sharing limitations are.',
    category: 'family',
    readTime: '8 min',
    popular: true,
  },
  {
    id: 'medication-management',
    title: 'Mastering Medication Management',
    description: 'How to create medication records and schedules. Entries are not a substitute for medication review by a clinician.',
    category: 'medications',
    readTime: '12 min',
  },
  {
    id: 'emergency-setup',
    title: 'Setting Up Emergency Access',
    description: 'Configure Medical ID, emergency contacts, SOS button, and what first responders see.',
    category: 'emergency',
    readTime: '10 min',
    popular: true,
  },
  {
    id: 'privacy-compliance',
    title: 'Privacy and data limitations',
    description: 'Understand the data controls that exist and the security work still required before real-patient use.',
    category: 'account',
    readTime: '10 min',
  },
  {
    id: 'api-integration',
    title: 'API Integration Guide',
    description: 'API reference is generated from the running backend in development mode. Webhooks and FHIR exchange are not included.',
    category: 'technical',
    readTime: '20 min',
  },
];

export function HelpCenter() {
  const [activeCategory, setActiveCategory] = useState('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedArticle, setSelectedArticle] = useState<HelpArticle | null>(null);

  const filteredFAQs = FAQS.filter(faq => {
    const matchesCategory = activeCategory === 'all' || faq.category === activeCategory;
    const matchesSearch = faq.question.toLowerCase().includes(searchQuery.toLowerCase()) ||
      faq.answer.toLowerCase().includes(searchQuery.toLowerCase());
    return matchesCategory && matchesSearch;
  });



  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
      {/* Header */}
      <div className="flex items-center gap-4">
        <Link to="/dashboard"><Button variant="ghost" size="sm"><ArrowLeft className="w-4 h-4" /></Button></Link>
        <div>
          <h1 className="text-3xl font-bold text-secondary-900">Help Center</h1>
          <p className="text-secondary-600">Search the current feature guides and implementation FAQs</p>
        </div>
      </div>

      {/* Search & Quick Actions */}
      <Card>
        <CardContent className="p-6">
          <div className="flex flex-col lg:flex-row gap-6">
            <div className="relative flex-1">
              <Search className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-secondary-400" />
              <Input
                placeholder="Search help articles, FAQs, or guides..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="pl-12 text-lg"
              />
            </div>
            <div className="max-w-xs text-sm text-secondary-500" role="note">
              Support requests are not connected in this self-hosted build. Do not submit medical information here.
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Category Tabs */}
      <div className="flex flex-wrap gap-2">
        {FAQ_CATEGORIES.map(cat => (
          <button
            key={cat.id}
            onClick={() => setActiveCategory(cat.id)}
            className={cn(
              'px-4 py-2 rounded-xl text-sm font-medium transition-all',
              activeCategory === cat.id
                ? 'bg-primary-600 text-white shadow-md'
                : 'bg-white text-secondary-600 border border-secondary-200 hover:bg-secondary-50 hover:border-primary-300'
            )}
          >
            <cat.icon className="w-4 h-4 inline mr-2" />
            {cat.label}
          </button>
        ))}
      </div>

      {/* Popular Articles */}
      {activeCategory === 'all' && searchQuery === '' && (
        <div>
          <h2 className="text-xl font-semibold text-secondary-900 mb-4 flex items-center gap-2">
            <Star className="w-5 h-5 text-yellow-500" />
            Popular Guides
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {HELP_ARTICLES.filter(a => a.popular).map(article => (
              <Card key={article.id} className="hover:shadow-lg transition-shadow cursor-pointer" onClick={() => setSelectedArticle(article)}>
                <CardContent className="p-6">
                  <div className="flex items-start gap-4">
                    <div className="w-12 h-12 rounded-xl bg-primary-100 flex items-center justify-center flex-shrink-0">
                      <BookOpen className="w-6 h-6 text-primary-600" />
                    </div>
                    <div className="flex-1 min-w-0">
                      <h3 className="font-semibold text-secondary-900 mb-1">{article.title}</h3>
                      <p className="text-sm text-secondary-600 mb-3 line-clamp-2">{article.description}</p>
                      <div className="flex items-center gap-3 text-xs text-secondary-500">
                        <span>{article.readTime} read</span>
                        <Badge variant="secondary">{article.category.replace('-', ' ')}</Badge>
                      </div>
                    </div>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      )}

      {/* FAQ Accordion */}
      <div>
        <h2 className="text-xl font-semibold text-secondary-900 mb-4">
          {searchQuery ? `Search Results (${filteredFAQs.length})` : 'Frequently Asked Questions'}
        </h2>
        {filteredFAQs.length === 0 ? (
          <Card>
            <CardContent className="p-12 text-center">
              <Search className="w-12 h-12 text-secondary-300 mx-auto mb-4" />
              <h3 className="text-lg font-medium text-secondary-900 mb-2">No results found</h3>
              <p className="text-secondary-600">Try adjusting your search or browse by category</p>
            </CardContent>
          </Card>
        ) : (
          <Accordion type="single" collapsible className="space-y-3">
            {filteredFAQs.map((faq) => (
              <AccordionItem key={faq.id} value={faq.id}>
                <AccordionTrigger className={cn('text-left py-4', faq.popular && 'bg-primary-50')}>
                  <div className="flex items-center gap-3 w-full">
                    <span className="font-medium text-secondary-900 flex-1 text-left">{faq.question}</span>
                    {faq.popular && <Badge variant="secondary" className="flex-shrink-0">Popular</Badge>}
                    <ChevronDown className="w-5 h-5 text-secondary-400 flex-shrink-0" />
                  </div>
                </AccordionTrigger>
                <AccordionContent className="pb-4">
                  <p className="text-secondary-700 leading-relaxed">{faq.answer}</p>
                </AccordionContent>
              </AccordionItem>
            ))}
          </Accordion>
        )}
      </div>

      {/* Article View Modal */}
      {selectedArticle && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
          <div className="fixed inset-0 bg-black/50 animate-fade-in" onClick={() => setSelectedArticle(null)} />
          <div className="relative bg-white rounded-2xl shadow-xl max-w-3xl w-full max-h-[90vh] overflow-y-auto animate-slide-up">
            <div className="p-6 border-b border-secondary-200 flex items-center justify-between">
              <div className="flex-1">
                <Badge variant="secondary" className="mb-2">{selectedArticle.category.replace('-', ' ')}</Badge>
                <h2 className="text-xl font-bold text-secondary-900">{selectedArticle.title}</h2>
              </div>
              <button onClick={() => setSelectedArticle(null)} className="p-2 hover:bg-secondary-100 rounded-lg">
                <svg className="w-5 h-5 text-secondary-500" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" /></svg>
              </button>
            </div>
            <div className="p-6 space-y-6">
              <p className="text-secondary-700 leading-relaxed">{selectedArticle.description}</p>
              <div className="rounded-lg border border-secondary-200 bg-secondary-50 p-4 text-sm text-secondary-700">
                This build includes a guide summary only. A complete step-by-step article and downloadable PDF are not available yet. See README.md for verified setup and deployment instructions.
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Support limitations */}
      <Card className="border-t-4 border-primary-600">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <LifeBuoy className="w-5 h-5 text-primary-600" />
            Support and feedback
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-2 text-sm text-secondary-600">
          <p>This source package does not include a connected support-ticket system, published support mailbox, service hours, or response-time commitment.</p>
          <p>For a development deployment, report software issues through the repository or project maintainer. Do not attach patient records, credentials, or other sensitive information.</p>
          <p className="font-medium text-secondary-800">HealthSphere is not an emergency service. For urgent medical help, contact your local emergency number or healthcare provider.</p>
        </CardContent>
      </Card>

      <Card>
        <CardContent className="p-6 text-center">
          <p className="text-sm text-secondary-600">Feedback collection is not connected in this build. Please use the project issue tracker or contact the maintainer through the channel where you obtained this source.</p>
        </CardContent>
      </Card>
    </div>
  );
}
