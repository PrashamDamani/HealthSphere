import React, { useState, useEffect } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { HeartPulse, Eye, EyeOff, Loader2, CheckCircle, AlertCircle } from 'lucide-react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { api } from '../../services/api';
import { Button, Input, Label } from '../../components/ui';
import { toast } from 'react-hot-toast';
import { cn } from '../../utils';

const resetSchema = z.object({
  password: z.string()
    .min(12, 'Password must be at least 12 characters')
    .max(128, 'Password must be no more than 128 characters')
    .refine((value) => /[A-Z]/.test(value), 'Password must contain an uppercase letter')
    .refine((value) => /[a-z]/.test(value), 'Password must contain a lowercase letter')
    .refine((value) => /[0-9]/.test(value), 'Password must contain a number')
    .refine((value) => [...value].some((character) => '!@#$%^&*()_+-=[]{}|;:,.<>?'.includes(character)), 'Password must contain an allowed special character'),
  confirmPassword: z.string(),
}).refine((data) => data.password === data.confirmPassword, {
  message: 'Passwords do not match',
  path: ['confirmPassword'],
});

type ResetForm = z.infer<typeof resetSchema>;

export function ResetPassword() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const token = searchParams.get('token');
  const [showPassword, setShowPassword] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [step, setStep] = useState<'reset' | 'success' | 'error'>('reset');
  const [errorMessage, setErrorMessage] = useState('');

  const {
    register,
    handleSubmit,
    watch,
    formState: { errors },
  } = useForm<ResetForm>({
    resolver: zodResolver(resetSchema),
    defaultValues: { password: '', confirmPassword: '' },
  });

  const password = watch('password') ?? '';

  useEffect(() => {
    if (!token) {
      setStep('error');
      setErrorMessage('Invalid or missing reset token');
    }
  }, [token]);

  const getPasswordStrength = (pwd: string) => {
    let strength = 0;
    if (pwd.length >= 12) strength++;
    if (/[A-Z]/.test(pwd)) strength++;
    if (/[a-z]/.test(pwd)) strength++;
    if (/[0-9]/.test(pwd)) strength++;
    if ([...pwd].some((character) => '!@#$%^&*()_+-=[]{}|;:,.<>?'.includes(character))) strength++;
    return strength;
  };

  const strength = getPasswordStrength(password);
  const strengthLabels = ['Very Weak', 'Weak', 'Fair', 'Good', 'Strong'];
  const strengthColors = ['bg-danger-500', 'bg-danger-500', 'bg-yellow-500', 'bg-blue-500', 'bg-green-500'];

  const onSubmit = async (data: ResetForm) => {
    if (!token) return;
    setIsLoading(true);
    try {
      await api.resetPassword(token, data.password, data.confirmPassword);
      setStep('success');
      toast.success('Password has been reset successfully!');
    } catch (error: any) {
      const message = error.response?.data?.detail || 'Failed to reset password. The link may have expired.';
      setStep('error');
      setErrorMessage(message);
      toast.error(message);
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
          <h1 className="text-3xl font-bold text-secondary-900 mb-2">Password Reset Complete</h1>
          <p className="text-secondary-600 mb-8">
            Your password has been successfully updated. You can now sign in with your new password.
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
          <h1 className="text-3xl font-bold text-secondary-900 mb-2">Unable to Reset Password</h1>
          <p className="text-secondary-600 mb-8">{errorMessage || 'This reset link is invalid or has expired.'}</p>
        </div>
        <div className="space-y-4">
          <Button variant="outline" className="w-full" onClick={() => navigate('/forgot-password')}>
            Request New Link
          </Button>
          <Button className="w-full" onClick={() => navigate('/login')}>
            Back to Sign In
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
        <h1 className="text-3xl font-bold text-secondary-900 mb-2">Reset your password</h1>
        <p className="text-secondary-600">Enter your new password below</p>
      </div>

      <form onSubmit={handleSubmit(onSubmit)} className="space-y-5" noValidate>
        <div className="relative">
          <Label htmlFor="password">New Password</Label>
          <div className="relative">
            <input
              {...register('password')}
              type={showPassword ? 'text' : 'password'}
              id="password"
              className={cn(
                'w-full rounded-lg border bg-white px-4 py-2.5 text-sm text-secondary-900 placeholder:text-secondary-400 transition-colors duration-200 focus:outline-none focus:ring-2 pr-12',
                errors.password
                  ? 'border-danger-500 focus:border-danger-500 focus:ring-danger-500/20'
                  : 'border-secondary-300 focus:border-primary-500 focus:ring-primary-500/20',
                isLoading && 'bg-secondary-50 cursor-not-allowed'
              )}
              placeholder="Create a strong password"
              autoComplete="new-password"
              disabled={isLoading}
              aria-invalid={errors.password ? 'true' : 'false'}
            />
            <button
              type="button"
              className="absolute right-3 top-[38px] text-secondary-400 hover:text-secondary-600"
              onClick={() => setShowPassword(!showPassword)}
              aria-label={showPassword ? 'Hide password' : 'Show password'}
            >
              {showPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
            </button>
          </div>
          {errors.password && (
            <p className="mt-1.5 text-sm text-danger-600" role="alert">{errors.password.message}</p>
          )}

          {password && (
            <div className="mt-3">
              <div className="flex gap-1 mb-1">
                {[...Array(5)].map((_, i) => (
                  <div
                    key={i}
                    className={cn(
                      'h-1.5 flex-1 rounded transition-colors',
                      i < strength ? strengthColors[strength - 1] : 'bg-secondary-200'
                    )}
                  />
                ))}
              </div>
              <p className="text-xs text-secondary-500">Strength: {strengthLabels[strength - 1] || 'Very Weak'}</p>
            </div>
          )}
        </div>

        <Input
          {...register('confirmPassword')}
          type={showPassword ? 'text' : 'password'}
          label="Confirm New Password"
          placeholder="Confirm your new password"
          error={errors.confirmPassword?.message}
          leftIcon={<Lock className="w-5 h-5" />}
          autoComplete="new-password"
          disabled={isLoading}
        />

        <Button type="submit" className="w-full" size="lg" loading={isLoading}>
          {isLoading ? <Loader2 className="w-5 h-5 animate-spin" /> : 'Reset Password'}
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

// Need to import Lock
import { Lock } from 'lucide-react';