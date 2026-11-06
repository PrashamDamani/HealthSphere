import React, { useState, useEffect } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { HeartPulse, Loader2, CheckCircle, AlertCircle, Mail, RefreshCw } from 'lucide-react';
import { api } from '../../services/api';
import { Button, Input, Label } from '../../components/ui';
import { toast } from 'react-hot-toast';
import { cn } from '../../utils';

export function VerifyEmail() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const token = searchParams.get('token');
  const [step, setStep] = useState<'verify' | 'success' | 'error' | 'resend'>('verify');
  const [isLoading, setIsLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');
  const [email, setEmail] = useState('');

  useEffect(() => {
    if (token) {
      verifyToken(token);
    }
  }, [token]);

  const verifyToken = async (t: string) => {
    setIsLoading(true);
    try {
      await api.verifyEmail(t);
      setStep('success');
      toast.success('Email verified successfully!');
    } catch (error: any) {
      const message = error.response?.data?.detail || 'Verification failed. The link may have expired.';
      setStep('error');
      setErrorMessage(message);
      toast.error(message);
    } finally {
      setIsLoading(false);
    }
  };

  const handleResend = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email) return;
    setIsLoading(true);
    try {
      await api.resendVerification(email);
      toast.success('Verification email sent! Check your inbox.');
      setStep('verify');
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Failed to send verification email');
    } finally {
      setIsLoading(false);
    }
  };

  if (step === 'success') {
    return (
      <div className="w-full max-w-md mx-auto text-center">
        <div className="mb-8">
          <Link to="/" className="inline-flex items-center gap-2 mb-6">
            <div className="w-12 h-12 rounded-xl bg-primary-600 flex items-center justify-center">
              <HeartPulse className="w-7 h-7 text-white" />
            </div>
            <span className="text-2xl font-bold text-secondary-900">HealthSphere</span>
          </Link>
          <div className="w-16 h-16 rounded-full bg-green-100 flex items-center justify-center mx-auto mb-6">
            <CheckCircle className="w-8 h-8 text-green-600" />
          </div>
          <h1 className="text-3xl font-bold text-secondary-900 mb-2">Email Verified!</h1>
          <p className="text-secondary-600 mb-8">
            Your email address has been successfully verified. You can now access all HealthSphere features.
          </p>
        </div>
        <Button className="w-full" onClick={() => navigate('/login')}>
          Sign In
        </Button>
      </div>
    );
  }

  if (step === 'error') {
    return (
      <div className="w-full max-w-md mx-auto text-center">
        <div className="mb-8">
          <Link to="/" className="inline-flex items-center gap-2 mb-6">
            <div className="w-12 h-12 rounded-xl bg-primary-600 flex items-center justify-center">
              <HeartPulse className="w-7 h-7 text-white" />
            </div>
            <span className="text-2xl font-bold text-secondary-900">HealthSphere</span>
          </Link>
          <div className="w-16 h-16 rounded-full bg-danger-100 flex items-center justify-center mx-auto mb-6">
            <AlertCircle className="w-8 h-8 text-danger-600" />
          </div>
          <h1 className="text-3xl font-bold text-secondary-900 mb-2">Verification Failed</h1>
          <p className="text-secondary-600 mb-8">{errorMessage}</p>
        </div>
        <div className="space-y-4">
          <Button variant="outline" className="w-full" onClick={() => navigate('/register')}>
            Create New Account
          </Button>
          <Button className="w-full" onClick={() => setStep('resend')}>
            Resend Verification
          </Button>
        </div>
      </div>
    );
  }

  if (step === 'resend') {
    return (
      <div className="w-full max-w-md mx-auto">
        <div className="text-center mb-8">
          <Link to="/" className="inline-flex items-center gap-2 mb-6">
            <div className="w-12 h-12 rounded-xl bg-primary-600 flex items-center justify-center">
              <HeartPulse className="w-7 h-7 text-white" />
            </div>
            <span className="text-2xl font-bold text-secondary-900">HealthSphere</span>
          </Link>
          <h1 className="text-3xl font-bold text-secondary-900 mb-2">Resend Verification</h1>
          <p className="text-secondary-600">Enter your email to receive a new verification link</p>
        </div>

        <form onSubmit={handleResend} className="space-y-6">
          <Input
            type="email"
            label="Email Address"
            placeholder="you@example.com"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            leftIcon={<Mail className="w-5 h-5" />}
            autoComplete="email"
            required
            disabled={isLoading}
          />

          <Button type="submit" className="w-full" size="lg" loading={isLoading}>
            {isLoading ? <Loader2 className="w-5 h-5 animate-spin" /> : 'Send Verification Email'}
          </Button>
        </form>

        <div className="mt-8 text-center">
          <p className="text-secondary-600">
            <Link to="/login" className="text-primary-600 hover:text-primary-700 font-medium underline-offset-2 hover:underline">
              Back to Sign In
            </Link>
          </p>
        </div>
      </div>
    );
  }

  // Default verify state (waiting for token or showing initial screen)
  return (
    <div className="w-full max-w-md mx-auto text-center">
      <div className="mb-8">
        <Link to="/" className="inline-flex items-center gap-2 mb-6">
          <div className="w-12 h-12 rounded-xl bg-primary-600 flex items-center justify-center">
            <HeartPulse className="w-7 h-7 text-white" />
          </div>
          <span className="text-2xl font-bold text-secondary-900">HealthSphere</span>
        </Link>
        {token ? (
          <>
            <div className="w-16 h-16 rounded-full bg-primary-100 flex items-center justify-center mx-auto mb-6 animate-pulse">
              <Loader2 className="w-8 h-8 text-primary-600 animate-spin" />
            </div>
            <h1 className="text-3xl font-bold text-secondary-900 mb-2">Verifying Email...</h1>
            <p className="text-secondary-600">Please wait while we verify your email address</p>
          </>
        ) : (
          <>
            <div className="w-16 h-16 rounded-full bg-secondary-100 flex items-center justify-center mx-auto mb-6">
              <Mail className="w-8 h-8 text-secondary-600" />
            </div>
            <h1 className="text-3xl font-bold text-secondary-900 mb-2">Verify Your Email</h1>
            <p className="text-secondary-600 mb-8">
              Check your inbox for a verification link. If you didn't receive it, you can request a new one.
            </p>
          </>
        )}
      </div>

      {!token && (
        <div className="space-y-4">
          <Button className="w-full" onClick={() => setStep('resend')}>
            <RefreshCw className="w-5 h-5 mr-2" />
            Resend Verification Email
          </Button>
          <Button variant="outline" className="w-full" onClick={() => navigate('/login')}>
            Back to Sign In
          </Button>
        </div>
      )}
    </div>
  );
}