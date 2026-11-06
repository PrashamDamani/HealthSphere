import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { HeartPulse, Mail, Loader2, CheckCircle } from 'lucide-react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { api } from '../../services/api';
import { Button, Input, Label } from '../../components/ui';
import { toast } from 'react-hot-toast';
import { cn } from '../../utils';

const forgotSchema = z.object({
  email: z.string().email('Please enter a valid email address'),
});

type ForgotForm = z.infer<typeof forgotSchema>;

export function ForgotPassword() {
  const navigate = useNavigate();
  const [step, setStep] = useState<'email' | 'sent'>('email');
  const [isLoading, setIsLoading] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<ForgotForm>({
    resolver: zodResolver(forgotSchema),
  });

  const onSubmit = async (data: ForgotForm) => {
    setIsLoading(true);
    try {
      await api.forgotPassword(data.email);
      setStep('sent');
      toast.success('Password reset email sent!');
    } catch (error: any) {
      // Don't reveal if email exists
      toast.success('If the email exists, a reset link has been sent.');
      setStep('sent');
    } finally {
      setIsLoading(false);
    }
  };

  if (step === 'sent') {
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
          <h1 className="text-3xl font-bold text-secondary-900 mb-2">Check your email</h1>
          <p className="text-secondary-600 mb-8">
            We've sent a password reset link to your email address. The link expires in 2 hours.
          </p>
        </div>
        <div className="space-y-4">
          <Button variant="outline" className="w-full" onClick={() => navigate('/login')}>
            Back to Sign In
          </Button>
          <Button variant="secondary" className="w-full" onClick={() => setStep('email')}>
            Resend Email
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div className="w-full max-w-md mx-auto">
      <div className="text-center mb-8">
        <Link to="/" className="inline-flex items-center gap-2 mb-6">
          <div className="w-12 h-12 rounded-xl bg-primary-600 flex items-center justify-center">
            <HeartPulse className="w-7 h-7 text-white" />
          </div>
          <span className="text-2xl font-bold text-secondary-900">HealthSphere</span>
        </Link>
        <h1 className="text-3xl font-bold text-secondary-900 mb-2">Forgot password?</h1>
        <p className="text-secondary-600">Enter your email and we'll send you a reset link</p>
      </div>

      <form onSubmit={handleSubmit(onSubmit)} className="space-y-6" noValidate>
        <Input
          {...register('email')}
          type="email"
          label="Email Address"
          placeholder="you@example.com"
          error={errors.email?.message}
          leftIcon={<Mail className="w-5 h-5" />}
          autoComplete="email"
          disabled={isLoading}
        />

        <Button type="submit" className="w-full" size="lg" loading={isLoading}>
          {isLoading ? <Loader2 className="w-5 h-5 animate-spin" /> : 'Send Reset Link'}
        </Button>
      </form>

      <div className="mt-8 text-center">
        <p className="text-secondary-600">
          Remember your password?{' '}
          <Link to="/login" className="text-primary-600 hover:text-primary-700 font-medium underline-offset-2 hover:underline">
            Sign in
          </Link>
        </p>
      </div>
    </div>
  );
}