import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { HeartPulse, Eye, EyeOff, Loader2, User, Mail, Lock, Calendar, Phone } from 'lucide-react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useAuth } from '../../context/AuthContext';
import { Button, Input, Label } from '../../components/ui';
import { toast } from 'react-hot-toast';
import { cn } from '../../utils';

const registerSchema = z.object({
  name: z.string().min(2, 'Name must be at least 2 characters'),
  email: z.string().email('Please enter a valid email address'),
  password: z.string()
    .min(12, 'Password must be at least 12 characters')
    .max(128, 'Password must be no more than 128 characters')
    .refine((value) => /[A-Z]/.test(value), 'Password must contain an uppercase letter')
    .refine((value) => /[a-z]/.test(value), 'Password must contain a lowercase letter')
    .refine((value) => /[0-9]/.test(value), 'Password must contain a number')
    .refine((value) => [...value].some((character) => '!@#$%^&*()_+-=[]{}|;:,.<>?'.includes(character)), 'Password must contain an allowed special character'),
  confirmPassword: z.string(),
  dateOfBirth: z.string().optional(),
  gender: z.string().optional(),
  phone: z.string().optional(),
  termsAccepted: z.boolean().refine((accepted) => accepted, 'You must accept the Terms of Service and Privacy Policy.'),
}).refine((data) => data.password === data.confirmPassword, {
  message: 'Passwords do not match',
  path: ['confirmPassword'],
});

type RegisterForm = z.infer<typeof registerSchema>;

export function Register() {
  const navigate = useNavigate();
  const { register: registerUser } = useAuth();
  const [showPassword, setShowPassword] = useState(false);
  const [isLoading, setIsLoading] = useState(false);

  const {
    register,
    handleSubmit,
    watch,
    formState: { errors },
  } = useForm<RegisterForm>({
    resolver: zodResolver(registerSchema),
    defaultValues: {
      name: '',
      email: '',
      password: '',
      confirmPassword: '',
      dateOfBirth: '',
      gender: '',
      phone: '',
      termsAccepted: false,
    },
  });

  // React Hook Form may return undefined before a field is mounted; keep the
  // strength meter safe during the first render.
  const password = watch('password') ?? '';

  const onSubmit = async (data: RegisterForm) => {
    setIsLoading(true);
    try {
      const alreadyVerified = await registerUser({
        name: data.name,
        email: data.email,
        password: data.password,
        date_of_birth: data.dateOfBirth || undefined,
        gender: data.gender || undefined,
        phone: data.phone || undefined,
      });
      if (alreadyVerified) {
        toast.success('Your account is ready.');
        navigate('/dashboard');
      } else {
        toast.success('Account created. Check your email for the verification link.');
        navigate('/verify-email');
      }
    } catch (error: any) {
      const message = error.response?.data?.detail || 'Registration failed. Please try again.';
      toast.error(message);
    } finally {
      setIsLoading(false);
    }
  };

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

  return (
    <div className="w-full max-w-md mx-auto">
      <div className="text-center mb-8">
        <Link to="/" className="inline-flex items-center gap-2 mb-6">
          <div className="w-12 h-12 rounded-xl bg-primary-600 flex items-center justify-center">
            <HeartPulse className="w-7 h-7 text-white" />
          </div>
          <span className="text-2xl font-bold text-secondary-900">HealthSphere</span>
        </Link>
        <h1 className="text-3xl font-bold text-secondary-900 mb-2">Create your account</h1>
        <p className="text-secondary-600">Start managing your family's health today</p>
      </div>

      <form onSubmit={handleSubmit(onSubmit)} className="space-y-5" noValidate>
        <Input
          {...register('name')}
          label="Full Name"
          placeholder="John Doe"
          error={errors.name?.message}
          leftIcon={<User className="w-5 h-5" />}
          autoComplete="name"
          disabled={isLoading}
        />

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

        <div className="relative">
          <Label htmlFor="password">Password</Label>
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
          label="Confirm Password"
          placeholder="Confirm your password"
          error={errors.confirmPassword?.message}
          leftIcon={<Lock className="w-5 h-5" />}
          autoComplete="new-password"
          disabled={isLoading}
        />

        <div className="grid grid-cols-2 gap-4">
          <Input
            {...register('dateOfBirth')}
            type="date"
            label="Date of Birth (Optional)"
            error={errors.dateOfBirth?.message}
            leftIcon={<Calendar className="w-5 h-5" />}
            disabled={isLoading}
            max={new Date().toISOString().split('T')[0]}
          />

          <div>
            <Label htmlFor="gender">Gender (Optional)</Label>
            <select
              {...register('gender')}
              id="gender"
              className={cn(
                'w-full rounded-lg border bg-white px-4 py-2.5 text-sm text-secondary-900 transition-colors duration-200 focus:outline-none focus:ring-2',
                'border-secondary-300 focus:border-primary-500 focus:ring-primary-500/20',
                isLoading && 'bg-secondary-50 cursor-not-allowed'
              )}
              disabled={isLoading}
            >
              <option value="">Select gender</option>
              <option value="male">Male</option>
              <option value="female">Female</option>
              <option value="other">Other</option>
              <option value="prefer_not_to_say">Prefer not to say</option>
            </select>
          </div>
        </div>

        <Input
          {...register('phone')}
          type="tel"
          label="Phone Number (Optional)"
          placeholder="+1 (555) 123-4567"
          error={errors.phone?.message}
          leftIcon={<Phone className="w-5 h-5" />}
          autoComplete="tel"
          disabled={isLoading}
        />

        <div className="flex items-start gap-2">
          <input
            {...register('termsAccepted')}
            type="checkbox"
            id="terms"
            aria-invalid={errors.termsAccepted ? 'true' : 'false'}
            aria-describedby={errors.termsAccepted ? 'terms-error' : undefined}
            className="mt-1 w-4 h-4 rounded border-secondary-300 text-primary-600 focus:ring-primary-500"
            disabled={isLoading}
          />
          <label htmlFor="terms" className="text-sm text-secondary-600">
            I agree to the <Link to="/terms" className="text-primary-600 hover:underline">Terms of Service</Link> and <Link to="/privacy" className="text-primary-600 hover:underline">Privacy Policy</Link>
          </label>
        </div>
        {errors.termsAccepted && (
          <p id="terms-error" className="-mt-3 text-sm text-danger-600" role="alert">
            {errors.termsAccepted.message}
          </p>
        )}

        <Button type="submit" className="w-full" size="lg" loading={isLoading}>
          {isLoading ? <Loader2 className="w-5 h-5 animate-spin" /> : 'Create Account'}
        </Button>
      </form>

      <div className="mt-8 text-center">
        <p className="text-secondary-600">
          Already have an account?{' '}
          <Link to="/login" className="text-primary-600 hover:text-primary-700 font-medium underline-offset-2 hover:underline">
            Sign in
          </Link>
        </p>
      </div>
    </div>
  );
}