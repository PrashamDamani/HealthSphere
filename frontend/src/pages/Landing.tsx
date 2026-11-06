import React from 'react';
import { Link } from 'react-router-dom';
import {
  HeartPulse,
  Users,
  Shield,
  Smartphone,
  Database,
  Clock,
  ArrowRight,
  CheckCircle,
  BarChart3,
  Bell,
  FileText,
  Pill,
  Calendar,
  AlertTriangle,
  Activity,
  Zap,
  User,
} from 'lucide-react';
import { Button } from '../components/ui';

const features = [
  {
    icon: Users,
    title: 'Family-Centric Care',
    description: 'Create and maintain separate health profiles for people in your household under your account.',
  },
  {
    icon: FileText,
    title: 'Complete Medical Records',
    description: 'Store medical history, allergies, conditions, immunizations, and procedures with ICD-10/CPT coding support.',
  },
  {
    icon: Pill,
    title: 'Medication Management',
    description: 'Record medicines, configure schedules, and keep a history of adherence entries.',
  },
  {
    icon: Calendar,
    title: 'Appointments & Doctors',
    description: 'Keep doctor details, appointment records, and prescriptions organised in one place.',
  },
  {
    icon: AlertTriangle,
    title: 'Symptom Assessment',
    description: 'Rule-based symptom prompts and urgency guidance. This is not an AI diagnosis or a substitute for medical care.',
  },
  {
    icon: Activity,
    title: 'Wellness Tracking',
    description: 'Record wellness logs, vital signs, vaccinations, and preventive screenings over time.',
  },
  {
    icon: Bell,
    title: 'Smart Notifications',
    description: 'Review in-app notifications and configure supported notification preferences.',
  },
  {
    icon: Database,
    title: 'Documents & OCR',
    description: 'Store supported health documents securely and run OCR when the server has the required OCR tools configured. Review extracted text before relying on it.',
  },
  {
    icon: Shield,
    title: 'Audit & Compliance',
    description: 'Review recorded audit activity and export structured account data. This project is not certified as compliant with a healthcare or privacy regulation.',
  },
];

const stats = [
  { value: 'One place', label: 'Health records' },
  { value: 'Family', label: 'Health profiles' },
  { value: 'Daily', label: 'Medication schedules' },
  { value: 'Over time', label: 'Wellness history' },
];



export function Landing() {
  return (
    <div className="min-h-screen">
      {/* Hero Section */}
      <section className="relative overflow-hidden bg-gradient-to-b from-primary-50 via-white to-white">
        <nav className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6" aria-label="Main navigation">
          <div className="flex items-center justify-between">
            <Link to="/" className="flex items-center gap-2" aria-label="HealthSphere Home">
              <div className="w-10 h-10 rounded-xl bg-primary-600 flex items-center justify-center">
                <HeartPulse className="w-6 h-6 text-white" />
              </div>
              <span className="text-2xl font-bold text-secondary-900">HealthSphere</span>
            </Link>
            <div className="hidden md:flex items-center gap-8">
              <Link to="#features" className="text-secondary-600 hover:text-secondary-900 transition-colors font-medium">Features</Link>
              <Link to="#how-it-works" className="text-secondary-600 hover:text-secondary-900 transition-colors font-medium">How It Works</Link>
              
              
            </div>
            <div className="flex items-center gap-4">
              <Link to="/login" className="text-secondary-600 hover:text-secondary-900 font-medium hidden sm:block">Sign in</Link>
              <Link to="/register">
                <Button size="lg">Get Started Free</Button>
              </Link>
            </div>
          </div>
        </nav>

        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-20 lg:py-32">
          <div className="text-center max-w-4xl mx-auto">
            <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-primary-50 text-primary-700 text-sm font-medium mb-8 animate-fade-in">
              <span className="w-2 h-2 rounded-full bg-primary-500 animate-pulse" />
              <span>A connected health record and care organiser</span>
            </div>
            <h1 className="text-5xl lg:text-7xl font-bold text-secondary-900 tracking-tight mb-6 animate-slide-up">
              Healthcare Management
              <br />
              <span className="gradient-text">Built for Families</span>
            </h1>
            <p className="text-xl lg:text-2xl text-secondary-600 mb-10 max-w-2xl mx-auto animate-slide-up" style={{ animationDelay: '100ms' }}>
              Keep medical records, medicines, appointments, and wellness information organised for yourself and the people you care for. HealthSphere provides record-keeping tools, not medical diagnosis or emergency dispatch.
            </p>
            <div className="flex flex-col sm:flex-row items-center justify-center gap-4 animate-slide-up" style={{ animationDelay: '200ms' }}>
              <Link to="/register">
                <Button size="lg" className="w-full sm:w-auto gap-2" rightIcon={<ArrowRight className="w-5 h-5" />}>
                  Create Your Account
                </Button>
              </Link>
              <Link to="#how-it-works" className="btn btn-outline btn-lg w-full sm:w-auto">
                How it works
              </Link>
            </div>
            <div className="flex items-center justify-center gap-8 mt-10 text-sm text-secondary-500 animate-fade-in" style={{ animationDelay: '300ms' }}>
              <span className="flex items-center gap-2"><CheckCircle className="w-4 h-4 text-primary-600" /> No payment is collected in this prototype</span>
              <span className="flex items-center gap-2"><CheckCircle className="w-4 h-4 text-primary-600" /> Personal health organiser</span>
              <span className="flex items-center gap-2"><CheckCircle className="w-4 h-4 text-primary-600" /> You control the information you enter</span>
            </div>
          </div>

          {/* Hero Illustration/Stats */}
          <div className="mt-20 grid grid-cols-2 lg:grid-cols-4 gap-8 animate-slide-up" style={{ animationDelay: '400ms' }}>
            {stats.map((stat, index) => (
              <div key={stat.label} className="text-center p-6 bg-white rounded-2xl border border-secondary-200 hover:shadow-lg transition-shadow">
                <div className="text-4xl lg:text-5xl font-bold text-primary-600 mb-2">{stat.value}</div>
                <div className="text-secondary-600 font-medium">{stat.label}</div>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="border-y border-secondary-200 bg-secondary-50 py-8">
        <div className="mx-auto max-w-4xl px-4 text-center text-sm leading-6 text-secondary-600">
          HealthSphere is an independent project. It does not claim HIPAA, GDPR, DPDP, SOC 2, or ISO 27001 certification. Do not use it as a substitute for professional medical advice or emergency services.
        </div>
      </section>

      {/* Features Section */}
      <section id="features" className="py-24 lg:py-32 bg-white">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-3xl mx-auto mb-16">
            <h2 className="text-4xl lg:text-5xl font-bold text-secondary-900 tracking-tight mb-6">
              Everything You Need for <span className="gradient-text">Family Health Management</span>
            </h2>
            <p className="text-xl text-secondary-600">
              Tools for keeping health information organised, with clear limits on what the current version can do.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {features.map((feature, index) => (
              <article
                key={feature.title}
                className="group p-6 bg-white rounded-2xl border border-secondary-200 hover:border-primary-300 hover:shadow-xl transition-all duration-300"
                style={{ animationDelay: `${index * 100}ms` }}
              >
                <div className="w-12 h-12 rounded-xl bg-primary-100 flex items-center justify-center mb-4 group-hover:bg-primary-600 group-hover:text-white transition-colors">
                  <feature.icon className="w-6 h-6 text-primary-600 group-hover:text-white transition-colors" aria-hidden="true" />
                </div>
                <h3 className="text-xl font-semibold text-secondary-900 mb-2">{feature.title}</h3>
                <p className="text-secondary-600 leading-relaxed">{feature.description}</p>
              </article>
            ))}
          </div>
        </div>
      </section>

      {/* How It Works */}
      <section id="how-it-works" className="py-24 lg:py-32 bg-secondary-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-3xl mx-auto mb-16">
            <h2 className="text-4xl lg:text-5xl font-bold text-secondary-900 tracking-tight mb-6">
              Get Started in <span className="gradient-text">3 Simple Steps</span>
            </h2>
            <p className="text-xl text-secondary-600">
              Set up your account and begin organising health information.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            {[
              {
                step: '01',
                title: 'Create Your Account',
                description: 'Sign up with email, verify your identity, and set up your profile with basic health information.',
                icon: User,
              },
              {
                step: '02',
                title: 'Add Household Profiles',
                description: 'Create and manage health profiles for people in your household under your account. Separate account invitations are not available.',
                icon: Users,
              },
              {
                step: '03',
                title: 'Organise Health Information',
                description: 'Record medical information, medicines, appointments, and wellness entries from a modern desktop or mobile browser.',
                icon: Smartphone,
              },
            ].map((item, index) => (
              <div key={item.step} className="relative text-center p-8 bg-white rounded-2xl border border-secondary-200">
                <div className="absolute -top-4 left-1/2 -translate-x-1/2 w-12 h-12 rounded-full bg-primary-600 text-white flex items-center justify-center font-bold text-xl">
                  {item.step}
                </div>
                <div className="mt-6">
                  <div className="w-16 h-16 rounded-2xl bg-primary-100 flex items-center justify-center mx-auto mb-4">
                    <item.icon className="w-8 h-8 text-primary-600" aria-hidden="true" />
                  </div>
                  <h3 className="text-xl font-semibold text-secondary-900 mb-3">{item.title}</h3>
                  <p className="text-secondary-600">{item.description}</p>
                </div>
                {index < 2 && (
                  <div className="absolute top-1/2 right-0 w-8 h-1 bg-secondary-200" aria-hidden="true" />
                )}
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="py-24 lg:py-32 bg-primary-600">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
          <h2 className="text-4xl lg:text-5xl font-bold text-white tracking-tight mb-6">
            Ready to Take Control of Your Family's Health?
          </h2>
          <p className="text-xl text-primary-100 mb-10 max-w-2xl mx-auto">
            Create an account to organise health records and care information in one place.
          </p>
          <div className="flex flex-col sm:flex-row items-center justify-center gap-4">
            <Link to="/register">
              <Button variant="secondary" size="lg" className="w-full sm:w-auto gap-2 bg-white text-primary-700 hover:bg-primary-50" rightIcon={<ArrowRight className="w-5 h-5" />}>
                Create Your Account
              </Button>
            </Link>
            <Link to="/help" className="btn btn-outline btn-lg w-full sm:w-auto border-white text-white hover:bg-primary-700">
              Help & support
            </Link>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="bg-secondary-900 text-white py-16">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-12 mb-12">
            <div>
              <Link to="/" className="flex items-center gap-2 mb-4" aria-label="HealthSphere Home">
                <div className="w-8 h-8 rounded-lg bg-primary-500 flex items-center justify-center">
                  <HeartPulse className="w-5 h-5 text-white" />
                </div>
                <span className="text-xl font-bold">HealthSphere</span>
              </Link>
              <p className="text-secondary-400 text-sm max-w-xs">A health information organiser. No regulatory certification is claimed.</p>
            </div>
            <div>
              <h4 className="font-semibold mb-4">Explore</h4>
              <ul className="space-y-2 text-sm text-secondary-400">
                <li><a href="#features" className="hover:text-white transition-colors">Features</a></li>
                <li><a href="#how-it-works" className="hover:text-white transition-colors">How it works</a></li>
                <li><Link to="/help" className="hover:text-white transition-colors">Help centre</Link></li>
              </ul>
            </div>
            <div>
              <h4 className="font-semibold mb-4">Account</h4>
              <ul className="space-y-2 text-sm text-secondary-400">
                <li><Link to="/register" className="hover:text-white transition-colors">Create account</Link></li>
                <li><Link to="/login" className="hover:text-white transition-colors">Sign in</Link></li>
              </ul>
            </div>
          </div>
          <div className="pt-8 border-t border-secondary-800 flex flex-col md:flex-row items-center justify-between gap-4">
            <p className="text-secondary-400 text-sm">
              &copy; {new Date().getFullYear()} HealthSphere. All rights reserved.
            </p>

          </div>
        </div>
      </footer>
    </div>
  );
}
