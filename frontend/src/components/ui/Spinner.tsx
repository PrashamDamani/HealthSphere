import React from 'react';
import { cn } from '../../utils';

interface SpinnerProps extends React.HTMLAttributes<HTMLDivElement> {
  size?: 'sm' | 'md' | 'lg';
}

export const Spinner = React.forwardRef<HTMLDivElement, SpinnerProps>(
  ({ className, size = 'md', ...props }, ref) => {
    const sizeClasses = {
      sm: 'w-4 h-4 border-1.5',
      md: 'w-8 h-8 border-2',
      lg: 'w-12 h-12 border-3',
    };

    return (
      <div
        ref={ref}
        className={cn('animate-spin rounded-full border-secondary-200 border-t-primary-600', sizeClasses[size], className)}
        role="status"
        aria-label="Loading"
        {...props}
      >
        <span className="sr-only">Loading...</span>
      </div>
    );
  }
);

Spinner.displayName = 'Spinner';

export function PageLoader() {
  return (
    <div className="flex items-center justify-center min-h-[400px]">
      <div className="text-center">
        <Spinner size="lg" className="mx-auto mb-4" />
        <p className="text-secondary-500">Loading...</p>
      </div>
    </div>
  );
}

export function InlineLoader(text = 'Loading...') {
  return (
    <div className="flex items-center gap-2 text-secondary-500">
      <Spinner size="sm" />
      <span className="text-sm">{text}</span>
    </div>
  );
}